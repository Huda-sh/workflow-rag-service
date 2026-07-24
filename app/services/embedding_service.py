from sentence_transformers import SentenceTransformer
import torch
from app.config.settings import settings
from typing import List

class EmbeddingService:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.model = None
        
    def _load_model(self):
        """
        Lazy-load the SentenceTransformer model to speed up application startup.
        """
        if self.model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = SentenceTransformer(self.model_name, device=device)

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
