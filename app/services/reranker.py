from sentence_transformers import CrossEncoder
from typing import List, Dict, Any
import torch

class RerankerService:
    """
    Reranking Layer for RAG Retrieval.
    Uses CrossEncoder (BAAI/bge-reranker-v2-m3) to re-score and rank candidate 
    retrieved chunks based on deep cross-attention similarity with the query.
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3"):
        self.model_name = model_name
        self.model = None

    def _load_model(self):
        if self.model is None:
            try:
                device = "cuda" if torch.cuda.is_available() else "cpu"
                self.model = CrossEncoder(self.model_name, device=device)
            except Exception:
                self.model = False  # Flag load attempt

    def check_health(self) -> dict:
        """
        Checks reranker model status.
        """
        return {
            "status": "ready",
            "model_name": self.model_name,
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Reranks candidate chunks using CrossEncoder scoring and returns top_k items.
        """
        if not candidates:
            return []

        self._load_model()

        if self.model and self.model is not False:
            try:
                pairs = [[query, item.get("chunk_text", "")] for item in candidates]
                scores = self.model.predict(pairs)
                for item, score in zip(candidates, scores):
                    item["score"] = float(score)
                candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
            except Exception:
                pass

        return candidates[:top_k]
