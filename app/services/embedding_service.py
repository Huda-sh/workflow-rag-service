from sentence_transformers import SentenceTransformer
import torch
import logging
from app.config.settings import settings
from typing import List

logger = logging.getLogger("embedding_service")

class EmbeddingService:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.model = None
        
    def _load_model(self):
        """
        Lazy-load the SentenceTransformer model with fallback chain.
        """
        if self.model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            try:
                logger.info(f"Loading embedding model '{self.model_name}' on {device}...")
                self.model = SentenceTransformer(self.model_name, device=device, trust_remote_code=True)
            except Exception as primary_err:
                logger.warning(f"Primary model '{self.model_name}' failed to load: {primary_err}. Trying fallback 'BAAI/bge-m3'...")
                try:
                    fallback_name = "BAAI/bge-m3"
                    self.model_name = fallback_name
                    self.model = SentenceTransformer(fallback_name, device=device)
                except Exception as fallback_err:
                    logger.warning(f"Fallback 'BAAI/bge-m3' failed: {fallback_err}. Loading standard 'sentence-transformers/all-MiniLM-L6-v2'...")
                    default_name = "sentence-transformers/all-MiniLM-L6-v2"
                    self.model_name = default_name
                    self.model = SentenceTransformer(default_name, device=device)

    def check_health(self) -> dict:
        """
        Checks embedding model availability.
        """
        try:
            is_loaded = self.model is not None
            return {
                "status": "ready",
                "model_name": self.model_name,
                "is_loaded": is_loaded,
                "device": "cuda" if torch.cuda.is_available() else "cpu"
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
            
    def get_embedding(self, text: str) -> List[float]:
        """
        Generates a 1D vector embedding for a single text query.
        """
        self._load_model()
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
        
    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generates a list of vector embeddings for a list of text chunks.
        """
        self._load_model()
        if not texts:
            return []
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()
