import sqlite3
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.config.settings import settings

logger = logging.getLogger("metadata_db")

class MetadataDB:
    """
    SQLite Metadata Database Layer for $O(1)$ fast document management queries.
    Stores metadata for indexed documents in 'storage/documents.db'.
    """

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            storage_dir = settings.STORAGE_DIR
            os.makedirs(storage_dir, exist_ok=True)
            db_path = os.path.join(storage_dir, "documents.db")
        
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        """
        Creates 'documents' table if it does not exist.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    article_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    document_type TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    content_path TEXT NOT NULL,
                    metadata_path TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def upsert_document(self, doc_data: Dict[str, Any]):
        """
        Inserts or updates document record in SQLite metadata table.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        article_id = doc_data["article_id"]
        title = doc_data.get("title", "Untitled")
        category = doc_data.get("category", "general")
        tenant_id = doc_data.get("tenant_id", "default")
        document_type = doc_data.get("document_type", "txt")
        file_path = doc_data.get("file_path", "")
        content_path = doc_data.get("content_path", "")
        metadata_path = doc_data.get("metadata_path", "")
        chunk_count = doc_data.get("chunk_count", 0)
        status = doc_data.get("status", "active")
        created_at = doc_data.get("created_at", now_iso)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO documents (
                    article_id, title, category, tenant_id, document_type, 
                    file_path, content_path, metadata_path, chunk_count, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(article_id) DO UPDATE SET
                    title=excluded.title,
                    category=excluded.category,
                    tenant_id=excluded.tenant_id,
                    document_type=excluded.document_type,
                    file_path=excluded.file_path,
                    content_path=excluded.content_path,
                    metadata_path=excluded.metadata_path,
                    chunk_count=excluded.chunk_count,
                    status=excluded.status,
                    updated_at=excluded.updated_at
            """, (
                article_id, title, category, tenant_id, document_type,
                file_path, content_path, metadata_path, chunk_count, status, created_at, now_iso
            ))
            conn.commit()

    def get_document(self, article_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves a single document metadata record by article_id.
        """
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE article_id = ?", (article_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

    def list_documents(self, tenant_id: Optional[str] = None, category: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Lists all document metadata records matching optional filters.
        """
        query = "SELECT * FROM documents WHERE 1=1"
        params = []

        if tenant_id:
            query += " AND tenant_id = ?"
            params.append(tenant_id)
        if category:
            query += " AND category = ?"
            params.append(category)
        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY created_at DESC"

        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def update_status(self, article_id: str, status: str):
        """
        Updates status of an article in SQLite metadata table.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE documents SET status = ?, updated_at = ? WHERE article_id = ?", (status, now_iso, article_id))
            conn.commit()

    def delete_document(self, article_id: str):
        """
        Deletes document metadata record from SQLite.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM documents WHERE article_id = ?", (article_id,))
            conn.commit()

# Global Singleton Metadata DB Instance
metadata_db = MetadataDB()
