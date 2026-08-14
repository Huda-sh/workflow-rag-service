import logging
from typing import Optional, Dict, Any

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
from app.config.settings import settings

logger = logging.getLogger("ai_workflow_service")

MAX_REPAIR_ATTEMPTS = 3

class AIWorkflowCompilerService:
    """
    Compiler Orchestrator:
    Manages Generation -> Pydantic Parsing -> Structural & Backend Validation -> Auto-Repair Loop (Max 3 attempts).
    Does NOT persist workflows to database.
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm_provider = llm_provider or GroqProvider()
        self.generator = WorkflowGenerator(self.llm_provider)

    def _build_fallback_workflow(self, request: AIWorkflowRequest) -> GeneratedWorkflow:
        """
        Creates a valid default fallback workflow structure when LLM is unavailable.
        """
        name = request.workflow_name or "المعالجة الآلية للطلبات"
        goal_text = request.goal or request.prompt or "معالجة الطلبات تلقائياً"
        desc = f"وورك فلو تلقائي لتحقيق الهدف: {goal_text[:60]}"
        
        trigger = WorkflowTrigger(type="form-trigger", config={"formName": name, "accessLevel": "public"})
        nodes = [
            WorkflowNode(
                id="send_confirmation",
                type="send-email",
                label="إرسال تأكيد عبر البريد",
                config={"from": "{{system.sender_email}}", "to": "{{trigger.email}}", "subject": "تم استلام طلبك بنجاح"}
            ),
            WorkflowNode(
                id="assign_human_task",
                type="human-task",
                label="مراجعة الطلب بواسطة الموظف",
                config={"taskName": "معالجة طلب العميل", "taskType": "review", "outcomes": ["approved", "rejected"]}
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

    async def compile_workflow(self, request: AIWorkflowRequest) -> AIWorkflowResponse:
        attempts = 0
        current_raw: Optional[Dict[str, Any]] = None
        validation_res = ValidationResult(is_publishable=False, errors=["Generation not started."])

        # Attempt 1: Generate initial raw JSON
        attempts += 1
        try:
            current_raw = await self.generator.generate_raw_workflow(request)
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
                ai=AIInfo(provider="fallback", model="built-in-compiler", attempts=1)
            )

        # Loop: Validate & Repair (Max 3 attempts)
        while attempts <= MAX_REPAIR_ATTEMPTS:
            definition_dict = current_raw.get("definition", current_raw) if isinstance(current_raw, dict) else {}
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
            def_dict = current_raw.get("definition", current_raw) if isinstance(current_raw, dict) else {}
            wf_def = WorkflowDefinition.model_validate(def_dict)
            wf_method = "ai_repaired" if attempts > 1 else "ai_confirmed"
            generated_wf = GeneratedWorkflow(
                name=current_raw.get("name") or request.workflow_name or "Workflow",
                description=current_raw.get("description") or request.goal or request.prompt or "Workflow",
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
            )
        )
