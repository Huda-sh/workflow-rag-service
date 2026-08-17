import httpx
from typing import List, Optional
from app.config.settings import settings
import logging

logger = logging.getLogger("embedding")

JINA_API_BASE = "https://api.jina.ai/v1"


class EmbeddingService:
    """
    Embedding layer backed by Jina AI's hosted embeddings API (jina-embeddings-v3) instead of a
    locally-loaded SentenceTransformer. Avoids baking/downloading multi-GB model weights into the
    deploy image or container - see Dockerfile history for why that was a problem.
    """

    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL
        self.api_key = settings.JINA_API_KEY
        self._client: Optional[httpx.Client] = None

    def _load_model(self):
        if self._client is None:
            if not self.api_key:
                logger.warning("JINA_API_KEY is not set - embedding requests will fail.")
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

    def _embed(self, texts: List[str], task: str) -> List[List[float]]:
        self._load_model()
        response = self._client.post(
            "/embeddings",
            json={"model": self.model_name, "task": task, "input": texts},
        )
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in data]

    def get_embedding(self, text: str) -> List[float]:
        return self._embed([text], task="retrieval.query")[0]

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        return self._embed(texts, task="retrieval.passage")
