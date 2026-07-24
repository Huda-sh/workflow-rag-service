from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "knowledge_base"
    EMBEDDING_MODEL: str = "Alibaba-NLP/gte-multilingual-base"
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3"
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4o"
    LLM_BASE_URL: str = "https://api.openai.com/v1"

    # Multi-Category & Chunking Configs
    PDF_MIN_TEXT_DENSITY_THRESHOLD: float = 0.05
    MAX_SECTION_TOKENS: int = 500
    CHUNK_OVERLAP_PERCENT: float = 0.15
    RERANKER_CONFIDENCE_THRESHOLD: float = 0.35

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
