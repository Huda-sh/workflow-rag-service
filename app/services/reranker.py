from sentence_transformers import CrossEncoder
from typing import List, Dict, Any
import torch
import logging
import math

logger = logging.getLogger("reranker")

def _sigmoid(x: float) -> float:
    try:
        if x > 20:
            return 1.0
        if x < -20:
            return 0.0
        return 1.0 / (1.0 + math.exp(-x))
    except Exception:
        return 0.0

class RerankerService:
    """
    High-Speed Reranking Layer for RAG Retrieval.
    Uses lightweight CrossEncoder (BAAI/bge-reranker-base) to re-score and rank candidate 
    retrieved chunks based on deep cross-attention similarity with the query.
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-base"):
        self.model_name = model_name
        self.model = None

    def _load_model(self):
        if self.model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info("Pre-loading lightweight Reranker model '%s' on %s...", self.model_name, device)
            try:
                # 1. Try loading directly from local HuggingFace cache (0 seconds, offline mode)
                self.model = CrossEncoder(self.model_name, device=device, local_files_only=True)
                logger.info("Reranker model '%s' loaded instantly from local disk cache!", self.model_name)
            except Exception:
                try:
                    # 2. If not downloaded yet, download once and cache permanently on disk
                    self.model = CrossEncoder(self.model_name, device=device)
                    logger.info("Reranker model '%s' downloaded and saved to local cache!", self.model_name)
                except Exception as e:
                    logger.warning("Reranker model '%s' failed to load: %s. Continuing in fallback ranking mode.", self.model_name, e)
                    self.model = False

    def check_health(self) -> dict:
        """
        Checks reranker model status.
        """
        return {
            "status": "ready" if self.model is not False else "degraded",
            "model_name": self.model_name,
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Reranks candidate chunks using CrossEncoder scoring and returns top_k items.
        Applies Sigmoid normalization to convert raw logits to [0.0, 1.0] confidence scores.
        """
        if not candidates:
            return []

        self._load_model()

        if self.model and self.model is not False:
            try:
                pairs = [[query, item.get("chunk_text", "")] for item in candidates]
                scores = self.model.predict(pairs)
                for item, score in zip(candidates, scores):
                    item["score"] = round(_sigmoid(float(score)), 4)
                candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
            except Exception as e:
                logger.warning("Reranking failed: %s. Preserving vector similarity scores.", e)
                pass

        return candidates[:top_k]
