from qdrant_client import QdrantClient
from qdrant_client.http import models
from app.config.settings import settings
from app.services.arabic_normalizer import ArabicNormalizer
from app.services.intent_classifier import IntentClassifier
from typing import List, Optional, Union, Any, Dict
from datetime import datetime, timezone
import uuid
import re
import os

class VectorDBService:
    def __init__(self):
        url = getattr(settings, "QDRANT_URL", "")
        if url == ":memory:" or os.environ.get("QDRANT_URL") == ":memory:":
            self.client = QdrantClient(location=":memory:")
            return

        mode = getattr(settings, "QDRANT_MODE", "local").lower()
        if mode == "local":
            path = getattr(settings, "QDRANT_PATH", "./qdrant_storage")
            os.makedirs(path, exist_ok=True)
            self.client = QdrantClient(path=path)
        elif mode == "memory":
            self.client = QdrantClient(location=":memory:")
        else:
            api_key = getattr(settings, "QDRANT_API_KEY", None)
            self.client = QdrantClient(url=url, api_key=api_key)
            
    def ensure_collection(self, vector_size: int, force_recreate: bool = False):
        """
        Ensures Qdrant collection exists and creates payload indexes for status, category, tenant_id, tags, and chunk_text.
        If an existing collection has a vector_size mismatch, it recreates the collection with the new vector_size.
        """
        collection_name = settings.QDRANT_COLLECTION
        should_create = force_recreate

        if not should_create:
            try:
                info = self.client.get_collection(collection_name)
                existing_size = None
                if hasattr(info, "config") and hasattr(info.config, "params"):
                    vectors_cfg = getattr(info.config.params, "vectors", None)
                    if hasattr(vectors_cfg, "size"):
                        existing_size = vectors_cfg.size
                    elif isinstance(vectors_cfg, dict):
                        first_val = next(iter(vectors_cfg.values()), None)
                        if hasattr(first_val, "size"):
                            existing_size = first_val.size

                if existing_size is not None and existing_size != vector_size:
                    should_create = True

                if not should_create:
                    try:
                        points, _ = self.client.scroll(collection_name=collection_name, limit=1, with_vectors=True)
                        if points and points[0].vector:
                            pt_vec = points[0].vector
                            if isinstance(pt_vec, list) and len(pt_vec) != vector_size:
                                should_create = True
                    except Exception:
                        pass
            except Exception:
                should_create = True

        if should_create:
            import logging
            logger = logging.getLogger("vector_db")
            logger.warning(
                f"Recreating Qdrant collection '{collection_name}' for vector size={vector_size}."
            )
            try:
                self.client.delete_collection(collection_name=collection_name)
            except Exception:
                pass

            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                ),
                hnsw_config=models.HnswConfigDiff(
                    m=16,
                    ef_construct=100
                )
            )

        # Create payload indexes for filterable fields (suppress local mode UserWarning)
        indexed_fields = [
            ("status", models.PayloadSchemaType.KEYWORD),
            ("category", models.PayloadSchemaType.KEYWORD),
            ("tenant_id", models.PayloadSchemaType.KEYWORD),
            ("tags", models.PayloadSchemaType.KEYWORD),
            ("article_id", models.PayloadSchemaType.KEYWORD),
        ]

        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for field_name, schema_type in indexed_fields:
                try:
                    self.client.create_payload_index(
                        collection_name=collection_name,
                        field_name=field_name,
                        field_schema=schema_type
                    )
                except Exception:
                    pass

            try:
                self.client.create_payload_index(
                    collection_name=collection_name,
                    field_name="chunk_text",
                    field_schema=models.TextIndexParams(
                        type=models.TextIndexType.TEXT,
                        tokenizer=models.TokenizerType.MULTILINGUAL,
                        lowercase=True
                    )
                )
            except Exception:
                pass

    def check_health(self) -> dict:
        try:
            collections = self.client.get_collections()
            return {
                "status": "connected",
                "collections_count": len(collections.collections) if collections else 0
            }
        except Exception as e:
            return {
                "status": "unreachable",
                "error": str(e)
            }

    def upsert_chunks(
        self, 
        document_id: str, 
        title: str, 
        tenant_id: str,
        tags: List[str], 
        doc_type: str, 
        chunks: List[Any], 
        embeddings: List[List[float]],
        source_format: str = "markdown",
        category: str = "general",
        status: str = "active",
        article_id: Optional[str] = None
    ):
        """
        Upserts vector chunks and complete metadata payload into Qdrant collection.
        """
        collection_name = settings.QDRANT_COLLECTION
        points = []
        now_iso = datetime.now(timezone.utc).isoformat()
        target_article_id = article_id or document_id
        total_chunks = len(chunks)

        for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())

            if hasattr(chunk, "chunk_text"):
                chunk_text = chunk.chunk_text
                heading = getattr(chunk, "heading", "")
                heading_path = getattr(chunk, "heading_path", category)
                chunk_cat = getattr(chunk, "category", category)
            elif isinstance(chunk, dict):
                chunk_text = chunk.get("chunk_text", "")
                heading = chunk.get("heading", "")
                heading_path = chunk.get("heading_path", category)
                chunk_cat = chunk.get("category", category)
            else:
                chunk_text = str(chunk)
                heading = ""
                heading_path = category
                chunk_cat = category

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "chunk_id": point_id,
                        "article_id": target_article_id,
                        "document_id": target_article_id,
                        "title": title,
                        "category": chunk_cat,
                        "tags": tags,
                        "status": status,
                        "tenant_id": tenant_id or "default",
                        "heading_path": heading_path,
                        "heading": heading,
                        "chunk_index": i,
                        "total_chunks_in_article": total_chunks,
                        "document_type": doc_type,
                        "source_format": source_format,
                        "chunk_text": chunk_text,
                        "created_at": now_iso,
                        "updated_at": now_iso
                    }
                )
            )

        try:
            self.client.upsert(
                collection_name=collection_name,
                points=points
            )
        except Exception as e:
            if "broadcast" in str(e).lower() or "shape" in str(e).lower() or "dimension" in str(e).lower():
                import logging
                logger = logging.getLogger("vector_db")
                logger.warning(f"Vector shape mismatch during upsert: {e}. Recreating collection and retrying...")
                vec_dim = len(embeddings[0]) if embeddings else 1024
                self.ensure_collection(vec_dim, force_recreate=True)
                self.client.upsert(
                    collection_name=collection_name,
                    points=points
                )
            else:
                raise

    def update_article_status(self, article_id: str, status: str, tenant_id: Optional[str] = None) -> int:
        """
        Updates only the status field across all chunks of an article_id via client.set_payload without reindexing.
        """
        collection_name = settings.QDRANT_COLLECTION
        now_iso = datetime.now(timezone.utc).isoformat()

        must_conditions = [
            models.FieldCondition(
                key="article_id",
                match=models.MatchValue(value=article_id)
            )
        ]
        if tenant_id:
            must_conditions.append(
                models.FieldCondition(
                    key="tenant_id",
                    match=models.MatchValue(value=tenant_id)
                )
            )

        self.client.set_payload(
            collection_name=collection_name,
            payload={
                "status": status,
                "updated_at": now_iso
            },
            points=models.Filter(must=must_conditions)
        )
        return 1

    def delete_document(self, document_id: str, tenant_id: Optional[str] = None):
        """
        Deletes vector points by article_id/document_id and optional tenant_id.
        """
        collection_name = settings.QDRANT_COLLECTION
        should_conditions = [
            models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)),
            models.FieldCondition(key="article_id", match=models.MatchValue(value=document_id))
        ]
        must_filter = [models.Filter(should=should_conditions)]
        
        if tenant_id:
            must_filter.append(
                models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))
            )

        self.client.delete(
            collection_name=collection_name,
            points_selector=models.Filter(must=must_filter)
        )

    def search_collection(
        self, 
        query_vector: List[float], 
        query_text: str = "",
        limit: int = 10, 
        tenant_id: Optional[str] = None,
        filter_tags: Optional[List[str]] = None,
        status_filter: str = "active",
        target_category: Optional[str] = None,
        article_ids: Optional[List[str]] = None
    ) -> List[models.ScoredPoint]:
        """
        Performs Hybrid Search with mandatory server-side status filter (status == "active")
        and Query Intent Category Score Boosting.
        Optionally filters by specific article_ids/document_ids.
        """
        collection_name = settings.QDRANT_COLLECTION

        base_must = []
        if status_filter:
            base_must.append(
                models.FieldCondition(
                    key="status",
                    match=models.MatchValue(value=status_filter)
                )
            )
        if tenant_id:
            base_must.append(
                models.FieldCondition(
                    key="tenant_id",
                    match=models.MatchValue(value=tenant_id)
                )
            )
        if filter_tags:
            base_must.append(
                models.FieldCondition(
                    key="tags",
                    match=models.MatchAny(any=filter_tags)
                )
            )
        if article_ids and len(article_ids) > 0:
            base_must.append(
                models.FieldCondition(
                    key="article_id",
                    match=models.MatchAny(any=article_ids)
                )
            )

        query_filter = models.Filter(must=base_must) if base_must else None

        # 1. Vector similarity search
        vector_results = self.client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit * 2,
            query_filter=query_filter
        ).points

        # 2. Text keyword matching
        normalized_query = ArabicNormalizer.normalize(query_text)
        raw_words = [w for w in re.split(r'[\s,._\-]+', query_text) if len(w) >= 2]
        norm_words = [w for w in re.split(r'[\s,._\-]+', normalized_query) if len(w) >= 2]
        all_keywords = list(set(raw_words + norm_words))

        exact_text_points: List[models.Record] = []
        for kw in all_keywords:
            kw_filter_conditions = list(base_must)
            kw_filter_conditions.append(
                models.FieldCondition(
                    key="chunk_text",
                    match=models.MatchText(text=kw)
                )
            )
            try:
                records, _ = self.client.scroll(
                    collection_name=collection_name,
                    scroll_filter=models.Filter(must=kw_filter_conditions),
                    limit=limit,
                    with_payload=True
                )
                exact_text_points.extend(records)
            except Exception:
                pass

        # 3. Predict query intent category for score boosting
        predicted_category = target_category or IntentClassifier.predict_category(query_text)

        # 4. Fusion and Category Intent Boosting
        scored_map: Dict[Union[int, str], models.ScoredPoint] = {}

        for point in vector_results:
            scored_map[point.id] = point

        for record in exact_text_points:
            if record.id in scored_map:
                existing = scored_map[record.id]
                existing.score = min(1.0, existing.score + 0.35)
            else:
                scored_map[record.id] = models.ScoredPoint(
                    id=record.id,
                    version=0,
                    score=0.95,
                    payload=record.payload
                )

        # Apply intent category score boosting (+0.15) if category matches predicted intent
        if predicted_category:
            target_cat_norm = predicted_category.strip().lower()
            for point in scored_map.values():
                payload = point.payload or {}
                chunk_cat = (payload.get("category") or "").strip().lower()
                if chunk_cat == target_cat_norm:
                    point.score = min(1.0, point.score + 0.15)

        sorted_results = sorted(scored_map.values(), key=lambda p: p.score, reverse=True)
        return sorted_results[:limit]
