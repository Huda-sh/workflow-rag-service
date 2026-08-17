import httpx
from typing import List, Dict, Any, Optional
from app.config.settings import settings
import logging

logger = logging.getLogger("reranker")

JINA_API_BASE = "https://api.jina.ai/v1"


class RerankerService:
    """
    High-Speed Reranking Layer for RAG Retrieval.
    Uses Jina AI's hosted rerank API (jina-reranker-v2-base-multilingual) to re-score and rank
    candidate retrieved chunks, instead of a locally-loaded CrossEncoder - see Dockerfile history
    for why baking/downloading model weights into the deploy image was a problem.
    """

    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.RERANKER_MODEL
        self.api_key = settings.JINA_API_KEY
        self._client: Optional[httpx.Client] = None

    def _load_model(self):
        if self._client is None:
            if not self.api_key:
                logger.warning("JINA_API_KEY is not set - rerank requests will fail.")
            self._client = httpx.Client(
                base_url=JINA_API_BASE,
                headers={
                    "Authorization": f"Bearer {self.api_key or ''}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=30.0,
            )

    def check_health(self) -> dict:
        return {
            "status": "ready" if self.api_key else "degraded (JINA_API_KEY not set)",
            "model_name": self.model_name,
            "provider": "jina",
        }

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Reranks candidate chunks via Jina's rerank API and returns top_k items.
        relevance_score is already normalized to [0.0, 1.0] by the API (no sigmoid needed).
        """
        if not candidates:
            return []

        self._load_model()

        try:
            documents = [item.get("chunk_text", "") for item in candidates]
            response = self._client.post(
                "/rerank",
                json={
                    "model": self.model_name,
                    "query": query,
                    "documents": documents,
                    "top_n": len(documents),
                },
            )
            response.raise_for_status()
            for result in response.json()["results"]:
                candidates[result["index"]]["score"] = round(float(result["relevance_score"]), 4)
            candidates = sorted(candidates, key=lambda x: x.get("score", 0.0), reverse=True)
        except Exception as e:
            logger.warning("Reranking failed: %s. Preserving vector similarity scores.", e)

        return candidates[:top_k]
