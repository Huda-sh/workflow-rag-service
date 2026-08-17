from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import os

class Settings(BaseSettings):
    # Qdrant Database Configuration
    QDRANT_MODE: str = "local"  # "local", "memory", or "cloud"
    QDRANT_PATH: str = "./qdrant_storage"
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION: str = "knowledge_base"

    # Persistent Storage Configuration
    STORAGE_DIR: str = "./storage"

    # Embedding & Reranker Configuration (Jina AI hosted API - see app/services/embedding_service.py)
    EMBEDDING_MODEL: str = "jina-embeddings-v3"
    RERANKER_MODEL: str = "jina-reranker-v2-base-multilingual"
    JINA_API_KEY: Optional[str] = None

    # LLM Provider Configuration
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    LLM_BASE_URL: str = "https://api.groq.com/openai/v1"

    # Inbound Service Authentication (clients must send this as the X-API-Key header)
    RAG_SERVICE_API_KEY: Optional[str] = None

    # Multi-Category & Chunking Thresholds
    PDF_MIN_TEXT_DENSITY_THRESHOLD: float = 0.05
    MAX_SECTION_TOKENS: int = 500
    CHUNK_OVERLAP_PERCENT: float = 0.15
    RERANKER_CONFIDENCE_THRESHOLD: float = 0.35

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
