from abc import ABC, abstractmethod
from typing import Dict, Any

class LLMProvider(ABC):
    """
    Abstract LLM Provider interface for structured JSON output generation.
    """

    @abstractmethod
    async def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """
        Sends system and user prompts to the LLM and parses the returned JSON object.
        """
        pass
