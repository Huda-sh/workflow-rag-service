from sentence_transformers import SentenceTransformer
from typing import List
from app.config.settings import settings
import torch
import logging

logger = logging.getLogger("embedding")

class EmbeddingService:
    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL
        self.model = None

    def _load_model(self):
        """
        Loads SentenceTransformer model from local HuggingFace cache if available,
        otherwise downloads it once and saves it to local disk cache.
        """
        if self.model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Loading embedding model '{self.model_name}' on {device}...")
            
            # 1. Try local cache first (0 seconds offline)
            try:
                self.model = SentenceTransformer(self.model_name, device=device, local_files_only=True)
                logger.info(f"Embedding model '{self.model_name}' loaded instantly from local disk cache!")
                return
            except Exception:
                pass

            # 2. Download once if not present in cache
            try:
                self.model = SentenceTransformer(self.model_name, device=device, trust_remote_code=True)
                logger.info(f"Embedding model '{self.model_name}' downloaded and saved to disk cache!")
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
        return {
            "status": "ready" if self.model is not None else "unloaded",
            "model_name": self.model_name,
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }

    def get_embedding(self, text: str) -> List[float]:
        self._load_model()
        vector = self.model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
        return vector.tolist()

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        self._load_model()
        vectors = self.model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        return vectors.tolist()
