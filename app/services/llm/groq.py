import httpx
import json
import re
import logging
from typing import Dict, Any

from app.config.settings import settings
from app.services.llm.base import LLMProvider

logger = logging.getLogger("groq_provider")

class GroqProvider(LLMProvider):
    """
    Groq Cloud / OpenAI-compatible API LLM Provider implementation.
    """

    def __init__(self, api_key: str = None, model: str = None, base_url: str = None):
        self._api_key = api_key
        self._model = model
        self._base_url = base_url

    @property
    def api_key(self) -> str:
        return self._api_key or settings.LLM_API_KEY

    @property
    def model(self) -> str:
        return self._model or settings.LLM_MODEL

    @property
    def base_url(self) -> str:
        return (self._base_url or settings.LLM_BASE_URL).rstrip("/")

    async def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        if not self.api_key:
            raise ValueError("LLM_API_KEY is not configured.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1,
            "top_p": 0.2,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"}
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            if response.is_error:
                # raise_for_status() drops the body, which is where the provider says what
                # actually went wrong (a 404 here carries "model_not_found" for self.model).
                raise RuntimeError(
                    f"LLM request failed [{response.status_code}] model={self.model} "
                    f"url={self.base_url}/chat/completions: {response.text}"
                )
            data = response.json()
            raw_text = data["choices"][0]["message"]["content"].strip()

        # Clean markdown wrappers if present
        clean_json_str = raw_text
        if "```" in raw_text:
            match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_text)
            if match:
                clean_json_str = match.group(1).strip()

        try:
            return json.loads(clean_json_str)
        except json.JSONDecodeError as e:
            # Attempt string sanitization: remove trailing commas, escape unescaped control chars
            sanitized = re.sub(r'[\x00-\x1F\x7F]', lambda m: r'\n' if m.group(0) == '\n' else r'\t' if m.group(0) == '\t' else '', clean_json_str)
            sanitized = re.sub(r',\s*([}\]])', r'\1', sanitized)
            try:
                return json.loads(sanitized)
            except json.JSONDecodeError:
                logger.error("Failed to parse JSON from LLM response: %s", raw_text)
                raise ValueError(f"Invalid JSON returned by LLM: {str(e)}") from e

