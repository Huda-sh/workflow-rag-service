import sys
import os
import logging
from typing import Dict, Any

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vector_db import VectorDBService
from app.services.chunking_strategies.strategy_registry import strategy_registry
from app.services.embedding_service import EmbeddingService
from app.config.settings import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("migration")

def run_migration():
    """
    Migration script that:
    1. Scrolls all currently indexed points in Qdrant collection.
    2. Groups points by article_id.
    3. Re-chunks each document content using the strategy dispatcher.
    4. Re-indexes new chunks into Qdrant replacing old points.
    5. Logs before/after chunk count report.
    """
    logger.info("Starting Knowledge Base Chunk Migration...")
    vector_db = VectorDBService()
    embedding_svc = EmbeddingService()
    collection_name = settings.QDRANT_COLLECTION

    try:
        # Scroll points from Qdrant
        records, _ = vector_db.client.scroll(
            collection_name=collection_name,
            limit=10000,
            with_payload=True,
            with_vectors=False
        )
    except Exception as e:
        logger.error("Failed to fetch points from Qdrant: %s", e)
        return

    if not records:
        logger.info("No existing records found in Qdrant collection '%s'. Migration complete.", collection_name)
        return

    # Group by article_id
    articles_map: Dict[str, Dict[str, Any]] = {}
    for r in records:
        payload = r.payload or {}
        article_id = payload.get("article_id") or payload.get("document_id") or "unknown"
        if article_id not in articles_map:
            articles_map[article_id] = {
                "title": payload.get("title", "Untitled"),
                "tenant_id": payload.get("tenant_id", "default"),
                "category": payload.get("category", "general"),
                "status": payload.get("status", "active"),
                "tags": payload.get("tags", []),
                "doc_type": payload.get("document_type", "txt"),
                "old_chunks": [],
                "combined_text_parts": []
            }
        articles_map[article_id]["old_chunks"].append(payload.get("chunk_text", ""))

    logger.info("Found %d distinct articles to migrate.", len(articles_map))
    report_rows = []

    for article_id, data in articles_map.items():
        old_count = len(data["old_chunks"])
        combined_markdown = "\n\n".join(data["old_chunks"])

        # Re-chunk using Strategy Dispatcher
        new_chunks = strategy_registry.chunk_document(
            markdown_text=combined_markdown,
            category=data["category"],
            metadata={"title": data["title"]}
        )
        new_count = len(new_chunks)

        chunk_texts = [c.chunk_text for c in new_chunks]
        embeddings = embedding_svc.get_embeddings(chunk_texts)

        # Delete old chunks and upsert re-chunked vector points
        vector_db.delete_document(document_id=article_id, tenant_id=data["tenant_id"])
        vector_db.upsert_chunks(
            document_id=article_id,
            article_id=article_id,
            title=data["title"],
            tenant_id=data["tenant_id"],
            tags=data["tags"],
            doc_type=data["doc_type"],
            chunks=new_chunks,
            embeddings=embeddings,
            source_format="markdown",
            category=data["category"],
            status=data["status"]
        )

        report_rows.append(f"Article '{data['title']}' ({article_id}): Before={old_count} chunks -> After={new_count} chunks")

    logger.info("================ MIGRATION REPORT ================")
    for row in report_rows:
        logger.info(row)
    logger.info("==================================================")
    logger.info("Migration completed successfully!")

if __name__ == "__main__":
    run_migration()
