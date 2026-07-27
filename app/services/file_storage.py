import os
import json
import shutil
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from app.config.settings import settings

logger = logging.getLogger("file_storage")

class FileStorageService:
    """
    Persistent File Storage Service managing disk hierarchy:
    storage/documents/<article_id>/original.<ext>
    storage/documents/<article_id>/content.md
    storage/documents/<article_id>/metadata.json
    """

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = base_dir or settings.STORAGE_DIR
        self.documents_dir = os.path.join(self.base_dir, "documents")
        os.makedirs(self.documents_dir, exist_ok=True)

    def get_article_dir(self, article_id: str) -> str:
        art_dir = os.path.join(self.documents_dir, article_id)
        os.makedirs(art_dir, exist_ok=True)
        return art_dir

    def save_document(
        self,
        article_id: str,
        filename: str,
        file_bytes: bytes,
        markdown_content: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Saves original file, extracted markdown content, and metadata JSON into article directory.
        """
        art_dir = self.get_article_dir(article_id)
        ext = filename.split(".")[-1].lower() if "." in filename else "bin"
        
        # 1. Save original file
        orig_path = os.path.join(art_dir, f"original.{ext}")
        with open(orig_path, "wb") as f:
            f.write(file_bytes)

        # 2. Save extracted Markdown content
        content_path = os.path.join(art_dir, "content.md")
        with open(content_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        # 3. Save Metadata JSON
        meta_path = os.path.join(art_dir, "metadata.json")
        now_iso = datetime.now(timezone.utc).isoformat()
        full_metadata = {
            "article_id": article_id,
            "document_id": article_id,
            "filename": filename,
            "title": metadata.get("title", filename),
            "category": metadata.get("category", "general"),
            "tenant_id": metadata.get("tenant_id", "default"),
            "tags": metadata.get("tags", []),
            "status": metadata.get("status", "active"),
            "document_type": ext,
            "chunks_count": metadata.get("chunks_count", 0),
            "original_file_path": orig_path,
            "content_file_path": content_path,
            "created_at": metadata.get("created_at", now_iso),
            "updated_at": now_iso
        }

        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(full_metadata, f, ensure_ascii=False, indent=2)

        return {
            "file_path": orig_path,
            "content_path": content_path,
            "metadata_path": meta_path
        }

    def delete_document_files(self, article_id: str) -> bool:
        """
        Deletes entire article directory storage/documents/<article_id> from disk.
        """
        art_dir = os.path.join(self.documents_dir, article_id)
        if os.path.exists(art_dir):
            try:
                shutil.rmtree(art_dir)
                logger.info("Successfully deleted disk directory for article '%s'", article_id)
                return True
            except Exception as e:
                logger.error("Error deleting directory '%s': %s", art_dir, e)
                return False
        return False

    def read_document_content(self, article_id: str) -> Optional[str]:
        """
        Reads stored content.md for a given article_id.
        """
        art_dir = os.path.join(self.documents_dir, article_id)
        content_path = os.path.join(art_dir, "content.md")
        if os.path.exists(content_path):
            with open(content_path, "r", encoding="utf-8") as f:
                return f.read()
        return None

# Global Singleton File Storage Service Instance
file_storage_service = FileStorageService()
