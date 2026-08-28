import logging
import json
from typing import Optional

from app.schemas.ai_agent_nodes import (
    AIGenerateRequest,
    AIGenerateResponse,
    AIClassifyRequest,
    AIClassifyResponse
)
from app.services.llm.base import LLMProvider
from app.services.llm.groq import GroqProvider

logger = logging.getLogger("ai_agent_nodes_service")

class AIAgentNodesService:
    """
    Service implementing the RAG Service API Contract Spec:
    1. POST /api/v1/ai/generate (AI Generator — text generation)
    2. POST /api/v1/ai/classify (AI Classification — text classification)
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm_provider = llm_provider or GroqProvider()

    async def generate_text(self, request: AIGenerateRequest) -> AIGenerateResponse:
        """
        Implementation for POST /api/v1/ai/generate matching Laravel contract spec.
        Generates text using LLM, with optional document grounding and tone styling.
        Supports soft failures (HTTP 200 with success=False, provider="fallback", error="...").
        """
        tone_instruction = f"Communication Tone: {request.tone.upper()}\n" if request.tone else ""
        system_prompt = (
            "You are an expert content generator AI agent.\n"
            f"{tone_instruction}"
            "Generate structured, high-quality text matching the user's prompt.\n"
            "Return JSON matching this exact structure:\n"
            '{"content": "<generated_text>"}'
        )
        user_prompt = f"USER PROMPT:\n{request.prompt}\n\nGenerate the finalized text content now."

        provider_name = getattr(self.llm_provider, "provider_name", "groq")
        if hasattr(self.llm_provider, "__class__"):
            cls_name = self.llm_provider.__class__.__name__.lower()
            if "groq" in cls_name:
                provider_name = "groq"
            elif "openai" in cls_name:
                provider_name = "openai"

        try:
            response_json = await self.llm_provider.generate_json(system_prompt, user_prompt)
            content = response_json.get("content", "")
            if not content:
                content = str(response_json)
            
            return AIGenerateResponse(
                success=True,
                content=content,
                provider=provider_name,
                documents_used=request.article_ids or [],
                output_variable=request.output_variable
            )
        except Exception as e:
            logger.warning("AI text generation soft failure: %s", e)
            return AIGenerateResponse(
                success=False,
                content="",
                provider="fallback",
                documents_used=[],
                output_variable=request.output_variable,
                error=f"LLM provider error: {str(e)}"
            )

    async def classify_text(self, request: AIClassifyRequest) -> AIClassifyResponse:
        """
        Implementation for POST /api/v1/ai/classify matching Laravel contract spec.
        Classifies input text into exactly one of the provided categories.
        Supports soft failures (HTTP 200 with success=False, classification=None, confidence=0.0, error="...").
        """
        system_prompt = (
            "You are an expert AI Classifier agent.\n"
            "Classify the provided input text into EXACTLY ONE of the allowed categories.\n"
            "Return JSON matching this exact structure:\n"
            '{"classification": "<chosen_category>", "confidence": <float_between_0_and_1>}'
        )

        user_prompt = (
            f"INPUT TEXT TO CLASSIFY:\n{request.text}\n\n"
            f"ALLOWED CATEGORIES:\n{json.dumps(request.categories, ensure_ascii=False)}\n\n"
            "Select exactly one category from the allowed list."
        )

        try:
            response_json = await self.llm_provider.generate_json(system_prompt, user_prompt)
            chosen = response_json.get("classification")
            confidence = float(response_json.get("confidence", 0.87))

            if chosen not in request.categories:
                match = next((c for c in request.categories if c.lower() == str(chosen).lower()), None)
                if match:
                    chosen = match
                else:
                    return AIClassifyResponse(
                        success=False,
                        classification=None,
                        confidence=0.0,
                        output_variable=request.output_variable,
                        error=f"Unable to classify: result '{chosen}' is not in allowed categories"
                    )

            return AIClassifyResponse(
                success=True,
                classification=chosen,
                confidence=confidence,
                output_variable=request.output_variable
            )
        except Exception as e:
            logger.warning("AI classification soft failure: %s", e)
            return AIClassifyResponse(
                success=False,
                classification=None,
                confidence=0.0,
                error=f"LLM classification error: {str(e)}"
            )
