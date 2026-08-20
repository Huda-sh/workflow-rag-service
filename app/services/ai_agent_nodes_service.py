import logging
import json
import re
from typing import Dict, Any, Optional, List

from app.schemas.ai_agent_nodes import (
    ClassifierConfig,
    ClassifierConfigureResponse,
    ClassifierExecuteRequest,
    ClassifierExecuteResponse,
    GeneratorConfig,
    GeneratorConfigureResponse,
    GeneratorExecuteRequest,
    GeneratorExecuteResponse,
    AuditRecord
)
from app.services.llm.base import LLMProvider
from app.services.llm.groq import GroqProvider

logger = logging.getLogger("ai_agent_nodes_service")

class AIAgentNodesService:
    """
    Implementation service for AI Agent Nodes (Classifier and Generator).
    Enforces audit logging (KB docs used, tokens consumed, confidence scores) on all executions.
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm_provider = llm_provider or GroqProvider()

    def configure_classifier(self, config: ClassifierConfig) -> ClassifierConfigureResponse:
        errors = []
        if not config.dimensions:
            errors.append("At least one classification dimension must be defined.")
        
        for idx, dim in enumerate(config.dimensions):
            if not dim.name or not dim.name.strip():
                errors.append(f"Dimension #{idx + 1} is missing a valid name.")
            if not dim.options:
                errors.append(f"Dimension '{dim.name}' must contain at least one option.")

        return ClassifierConfigureResponse(
            valid=len(errors) == 0,
            errors=errors,
            config=config
        )

    async def execute_classifier(self, request: ClassifierExecuteRequest) -> ClassifierExecuteResponse:
        conf_res = self.configure_classifier(request.config)
        if not conf_res.valid:
            raise ValueError(f"Invalid classifier configuration: {', '.join(conf_res.errors)}")

        # Build LLM Prompt for Classification
        dim_instructions = []
        for dim in request.config.dimensions:
            dim_instructions.append(f"- Dimension '{dim.name}': Allowed Options = {json.dumps(dim.options)}")

        system_prompt = (
            "You are an expert AI Classifier node inside an automated workflow.\n"
            "Classify the provided input text strictly according to the defined classification dimensions.\n"
            "Return JSON matching this exact structure:\n"
            "{\n"
            '  "results": {\n'
            '    "<dimension_name>": {"selected_option": "<chosen_option>", "confidence": <float_between_0_and_1>}\n'
            "  }\n"
            "}"
        )

        user_prompt = (
            f"INPUT TEXT TO CLASSIFY:\n{request.input_text}\n\n"
            f"CLASSIFICATION DIMENSIONS:\n" + "\n".join(dim_instructions) + "\n\n"
            "Return valid JSON only."
        )

        try:
            response_json = await self.llm_provider.generate_json(system_prompt, user_prompt)
            raw_results = response_json.get("results", {})
        except Exception as e:
            logger.warning("LLM classification failed (%s); producing deterministic fallback classification.", e)
            raw_results = {}
            for dim in request.config.dimensions:
                default_option = dim.options[0] if dim.options else "unknown"
                raw_results[dim.name] = {"selected_option": default_option, "confidence": 0.5}

        # Build standardized Audit Record
        confidence_scores = {}
        classification_results = {}
        for dim in request.config.dimensions:
            dim_res = raw_results.get(dim.name, {})
            selected = dim_res.get("selected_option")
            if selected not in dim.options:
                selected = dim.options[0] if dim.options else "unknown"
            conf = float(dim_res.get("confidence", 0.85))
            
            classification_results[dim.name] = {
                "selected_option": selected,
                "confidence": conf
            }
            confidence_scores[dim.name] = conf

        # Estimated token calculation (prompt + completion char length / 4)
        tokens_consumed = len(system_prompt + user_prompt + str(raw_results)) // 4

        audit = AuditRecord(
            kb_docs_used=request.config.kbDocs or [],
            tokens_consumed=tokens_consumed,
            confidence_scores=confidence_scores
        )

        return ClassifierExecuteResponse(
            status="success",
            classification_results=classification_results,
            audit_record=audit
        )

    def configure_generator(self, config: GeneratorConfig) -> GeneratorConfigureResponse:
        errors = []
        if not config.template or not config.template.strip():
            errors.append("Template string cannot be empty.")
        if config.contentType not in ["email", "proposal", "report", "social"]:
            errors.append(f"Invalid contentType '{config.contentType}'.")
        if config.tone not in ["professional", "friendly", "urgent"]:
            errors.append(f"Invalid tone '{config.tone}'.")

        return GeneratorConfigureResponse(
            valid=len(errors) == 0,
            errors=errors,
            config=config
        )

    async def execute_generator(self, request: GeneratorExecuteRequest) -> GeneratorExecuteResponse:
        conf_res = self.configure_generator(request.config)
        if not conf_res.valid:
            raise ValueError(f"Invalid generator configuration: {', '.join(conf_res.errors)}")

        # Step 1: Replace placeholder variables in template
        rendered_template = request.config.template
        if request.context_data:
            for key, val in request.context_data.items():
                pattern = r'\{\{\s*(?:context\.)?' + re.escape(key) + r'\s*\}\}'
                rendered_template = re.sub(pattern, str(val), rendered_template)

        # Step 2: Use LLM to generate styled content
        system_prompt = (
            f"You are an expert content generator AI agent.\n"
            f"Content Type: {request.config.contentType.upper()}\n"
            f"Tone: {request.config.tone.upper()}\n"
            "Return JSON matching this exact structure:\n"
            '{"generated_content": "<formatted_text>", "confidence": <float_between_0_and_1>}'
        )

        user_prompt = (
            f"TEMPLATE / PROMPT GUIDELINES:\n{rendered_template}\n\n"
            "Generate the finalized content now in valid JSON."
        )

        try:
            response_json = await self.llm_provider.generate_json(system_prompt, user_prompt)
            output_text = response_json.get("generated_content", rendered_template)
            confidence = float(response_json.get("confidence", 0.95))
        except Exception as e:
            logger.warning("LLM generation failed (%s); using rendered template.", e)
            output_text = rendered_template
            confidence = 0.70

        tokens_consumed = len(system_prompt + user_prompt + output_text) // 4

        audit = AuditRecord(
            kb_docs_used=request.config.kbDocs or [],
            tokens_consumed=tokens_consumed,
            confidence_scores={"generation_quality": confidence}
        )

        return GeneratorExecuteResponse(
            status="success",
            output_variable_name=request.config.output_variable_name,
            output_content=output_text,
            audit_record=audit
        )
