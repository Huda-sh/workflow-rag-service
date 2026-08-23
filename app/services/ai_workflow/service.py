import logging
import json
import re
from typing import Optional, Dict, Any, List, Tuple

from app.schemas.ai_workflow import (
    AIWorkflowRequest,
    AIWorkflowResponse,
    GeneratedWorkflow,
    WorkflowDefinition,
    WorkflowTrigger,
    WorkflowNode,
    WorkflowEdge,
    ValidationResult,
    AIInfo
)
from app.services.llm.base import LLMProvider
from app.services.llm.groq import GroqProvider
from app.services.ai_workflow.generator import WorkflowGenerator
from app.services.ai_workflow.validator import WorkflowValidator
from app.services.ai_workflow.repair import RepairPromptBuilder
from app.services.embedding_service import EmbeddingService
from app.services.vector_db import VectorDBService
from app.services.reranker import RerankerService
from app.config.settings import settings

logger = logging.getLogger("ai_workflow_service")

MAX_REPAIR_ATTEMPTS = 3
CONTEXT_RETRIEVAL_LIMIT = 15
CONTEXT_TOP_K = 8

class AIWorkflowCompilerService:
    """
    Compiler Orchestrator:
    Manages Context Retrieval -> Generation -> Pydantic Parsing -> Structural & Backend Validation
    -> Auto-Repair Loop (Max 3 attempts).
    Does NOT persist workflows to database.
    """

    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        embedding_service: Optional[EmbeddingService] = None,
        vector_db_service: Optional[VectorDBService] = None,
        reranker_service: Optional[RerankerService] = None,
    ):
        self.llm_provider = llm_provider or GroqProvider()
        self.generator = WorkflowGenerator(self.llm_provider)
        # Reuse the shared, pre-warmed instances from app.api.endpoints when passed in,
        # so grounding a workflow in documents doesn't reload the embedding/reranker models.
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_db_service = vector_db_service or VectorDBService()
        self.reranker_service = reranker_service or RerankerService()

    async def _retrieve_context(self, request: AIWorkflowRequest) -> Tuple[str, List[str]]:
        """
        If article_ids were supplied, retrieves the most relevant indexed chunks
        (hybrid search + reranking, same pipeline as /search and /chat) and formats
        them as reference material for the generation prompt.
        Returns (formatted_context_text, article_ids_actually_used) - both empty if
        no article_ids were given or nothing relevant was found.
        """
        if not request.article_ids:
            return "", []

        query_text = (request.prompt or getattr(request, "goal", None) or "").strip()
        if not query_text:
            return "", []

        try:
            query_vector = self.embedding_service.get_embedding(query_text)
            raw_results = self.vector_db_service.search_collection(
                query_vector=query_vector,
                query_text=query_text,
                limit=CONTEXT_RETRIEVAL_LIMIT,
                article_ids=request.article_ids,
            )
            if not raw_results:
                logger.info("No indexed content found for article_ids=%s", request.article_ids)
                return "", []

            candidates = []
            for point in raw_results:
                payload = point.payload or {}
                candidates.append({
                    "chunk_text": payload.get("chunk_text", ""),
                    "title": payload.get("title", "Untitled"),
                    "article_id": payload.get("article_id", payload.get("document_id", "")),
                    "heading": payload.get("heading"),
                    "score": float(point.score),
                })

            top_chunks = self.reranker_service.rerank(query_text, candidates, top_k=CONTEXT_TOP_K)

            sections = []
            used_ids: List[str] = []
            for chunk in top_chunks:
                article_id = chunk.get("article_id", "")
                if article_id and article_id not in used_ids:
                    used_ids.append(article_id)
                heading = f" - {chunk['heading']}" if chunk.get("heading") else ""
                sections.append(f"### {chunk.get('title', 'Untitled')}{heading}\n{chunk.get('chunk_text', '')}")

            return "\n\n".join(sections), used_ids
        except Exception as e:
            logger.warning("Context retrieval for article_ids=%s failed (%s); generating without it.", request.article_ids, e)
            return "", []

    def _build_fallback_workflow(self, request: AIWorkflowRequest) -> GeneratedWorkflow:
        """
        Creates a valid default fallback workflow structure when LLM is unavailable.
        Strictly in English with trigger node in nodes array and terminate end node.
        """
        name = request.workflow_name or "Automated Request Processing"
        goal_text = getattr(request, "goal", None) or request.prompt or "Process requests automatically"
        desc = f"Automated workflow to achieve: {goal_text[:60]}"
        
        trigger = WorkflowTrigger(type="form-trigger", config={"formName": name, "accessLevel": "public"})
        nodes = [
            WorkflowNode(
                id="form-trigger",
                type="form-trigger",
                label="Form Trigger",
                config={"formName": name, "accessLevel": "public"}
            ),
            WorkflowNode(
                id="send_confirmation",
                type="send-email",
                label="Send Email Confirmation",
                config={"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Request Received Successfully"}
            ),
            WorkflowNode(
                id="assign_human_task",
                type="human-task",
                label="Review Request",
                config={"taskName": "Review Request", "taskType": "review", "outcomes": ["approved", "rejected"]}
            ),
            WorkflowNode(
                id="end_workflow",
                type="terminate",
                label="End Workflow",
                config={"status": "completed"}
            )
        ]
        edges = [
            WorkflowEdge(
                id="edge_1",
                source_node_key="form-trigger",
                target_node_key="send_confirmation",
                is_default_branch=True,
                sort_order=1
            ),
            WorkflowEdge(
                id="edge_2",
                source_node_key="send_confirmation",
                target_node_key="assign_human_task",
                is_default_branch=True,
                sort_order=2
            ),
            WorkflowEdge(
                id="edge_3",
                source_node_key="assign_human_task",
                target_node_key="end_workflow",
                is_default_branch=True,
                sort_order=3
            )
        ]
        
        definition = WorkflowDefinition(trigger=trigger, nodes=nodes, edges=edges, variables=[], settings={})
        return GeneratedWorkflow(
            name=name,
            description=desc,
            method="fallback",
            team_id=request.team_id,
            template_id=None,
            definition=definition
        )

    def _heal_config_obj(self, obj: Any) -> Any:
        if isinstance(obj, str):
            # 1. Replace fake domains (e.g. assignee: vp_hr@example.com -> vp_hr)
            obj = re.sub(r'[\w\.-]+@(?:example\.com|example\.org|test\.com|fake\.com|domain\.com)', r'{{context.email}}', obj)
            obj = re.sub(r'@(?:example\.com|example\.org|test\.com|fake\.com|domain\.com)', '', obj)
            # 2. Auto-prefix non-canonical placeholders e.g. {{trigger.duration}} -> {{context.duration}}, {{formattedStartDate}} -> {{context.formattedStartDate}}
            def fix_placeholder(match):
                inner = match.group(1).strip()
                if inner.startswith(("context.", "customer.")):
                    return match.group(0)
                cleaned_inner = re.sub(r'^(?:trigger|input|data|payload|node|event|system|variables|vars|request)\.', '', inner)
                return f"{{{{context.{cleaned_inner}}}}}"

            obj = re.sub(r'\{\{\s*([a-zA-Z0-9_\-\.]+)\s*\}\}', fix_placeholder, obj)
            return obj
        elif isinstance(obj, dict):
            return {k: self._heal_config_obj(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._heal_config_obj(v) for v in obj]
        return obj

    def _normalize_definition_dict(self, raw_dict: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(raw_dict, dict):
            return {}
        def_dict = raw_dict.get("definition", raw_dict) if isinstance(raw_dict.get("definition"), dict) else raw_dict

        # Normalize string trigger e.g. "trigger": "form-trigger"
        trig = def_dict.get("trigger")
        if isinstance(trig, str):
            def_dict["trigger"] = {"type": trig, "config": {}}

        if "edges" not in def_dict or not isinstance(def_dict.get("edges"), list):
            def_dict["edges"] = []

        if "nodes" not in def_dict or not isinstance(def_dict.get("nodes"), list):
            def_dict["nodes"] = []

        # Auto-heal config values for fake domains and missing canonical prefixes
        return self._heal_config_obj(def_dict)


    async def compile_workflow(self, request: AIWorkflowRequest) -> AIWorkflowResponse:
        attempts = 0
        current_raw: Optional[Dict[str, Any]] = None
        validation_res = ValidationResult(is_publishable=False, errors=["Generation not started."])

        context_text, context_ids_used = await self._retrieve_context(request)

        # Attempt 1: Generate initial raw JSON
        attempts += 1
        try:
            current_raw = await self.generator.generate_raw_workflow(request, context_text)
        except Exception as e:
            logger.warning("LLM generation failed or unconfigured (%s). Using fallback compiler.", e)
            fallback_wf = self._build_fallback_workflow(request)
            val_res = await WorkflowValidator.validate(fallback_wf.definition.model_dump())
            val_res.errors.append(f"AI generation failed: {str(e)}")
            val_res.is_publishable = False
            return AIWorkflowResponse(
                success=False,
                workflow=fallback_wf,
                validation=val_res,
                ai=AIInfo(provider="fallback", model="built-in-compiler", attempts=1),
                context_documents_used=context_ids_used
            )

        # Loop: Validate & Repair (Max 3 attempts)
        while attempts <= MAX_REPAIR_ATTEMPTS:
            definition_dict = self._normalize_definition_dict(current_raw)
            validation_res = await WorkflowValidator.validate(definition_dict)

            if validation_res.is_publishable:
                break

            if attempts >= MAX_REPAIR_ATTEMPTS:
                logger.warning("Reached max repair attempts (%d). Returning last validation result.", MAX_REPAIR_ATTEMPTS)
                break

            # Attempt Repair
            attempts += 1
            logger.info("Auto-repair attempt %d/%d for validation errors: %s", attempts, MAX_REPAIR_ATTEMPTS, validation_res.errors)
            repair_sys, repair_user = RepairPromptBuilder.build_repair_prompts(definition_dict, validation_res.errors)
            try:
                current_raw = await self.llm_provider.generate_json(repair_sys, repair_user)
            except Exception as e:
                logger.error("Auto-repair LLM call failed: %s", e)
                break

        # Construct final Pydantic model
        try:
            def_dict = self._normalize_definition_dict(current_raw)
            wf_def = WorkflowDefinition.model_validate(def_dict)
            wf_method = "ai_repaired" if attempts > 1 else "ai_confirmed"
            generated_wf = GeneratedWorkflow(
                name=current_raw.get("name") or request.workflow_name or "Workflow",
                description=current_raw.get("description") or getattr(request, "goal", None) or request.prompt or "Workflow",
                method=wf_method,
                team_id=request.team_id or current_raw.get("team_id"),
                template_id=current_raw.get("template_id"),
                definition=wf_def
            )
        except Exception as pydantic_err:
            logger.warning("Pydantic validation failed for generated workflow (%s). Using fallback.", pydantic_err)
            generated_wf = self._build_fallback_workflow(request)
            validation_res = ValidationResult(
                is_publishable=False,
                errors=[f"Pydantic schema validation failed: {str(pydantic_err)}"],
                warnings=[]
            )

        provider_name = getattr(self.llm_provider, "__class__", {}).__name__ if self.llm_provider else "groq"
        model_name = getattr(self.llm_provider, "model", settings.LLM_MODEL)

        is_success = validation_res.is_publishable and generated_wf.method != "fallback"

        return AIWorkflowResponse(
            success=is_success,
            workflow=generated_wf,
            validation=validation_res,
            ai=AIInfo(
                provider=provider_name,
                model=model_name,
                attempts=attempts
            ),
            context_documents_used=context_ids_used
        )
