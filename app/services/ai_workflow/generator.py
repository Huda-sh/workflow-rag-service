import logging
from typing import Dict, Any, Optional
from app.schemas.ai_workflow import AIWorkflowRequest
from app.services.llm.base import LLMProvider
from app.services.llm.groq import GroqProvider
from app.services.ai_workflow.prompt_builder import PromptBuilder

logger = logging.getLogger("ai_workflow_generator")

class WorkflowGenerator:
    """
    Handles prompt construction and LLM code generation for workflows.
    Does NOT save workflows, access Qdrant, or call persistence endpoints.
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm_provider = llm_provider or GroqProvider()

    async def generate_raw_workflow(self, request: AIWorkflowRequest, context_text: str = "") -> Dict[str, Any]:
        """
        Builds prompts and requests raw workflow JSON from the LLM.
        """
        system_prompt, user_prompt = PromptBuilder.build_prompts(request, context_text)
        logger.info("Generating workflow JSON via LLM provider...")
        return await self.llm_provider.generate_json(system_prompt, user_prompt)
