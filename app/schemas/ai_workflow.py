from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Dict, Any, Literal

class AIWorkflowRequest(BaseModel):
    prompt: str = Field(..., description="Single prompt text describing the complete workflow requirement")
    workflow_name: Optional[str] = Field(None, description="Suggested name for the workflow")
    tenant_id: Optional[str] = Field(
        None,
        description="Tenant to scope document retrieval to. When set, only that tenant's indexed "
                     "documents (via /index-document) are used as grounding context - retrieved via "
                     "the same hybrid search + reranking pipeline used by /search and /chat."
    )

    @model_validator(mode='after')
<<<<<<< HEAD
    def check_prompt_or_goal(self):
        p_val = (getattr(self, "prompt", None) or "").strip()
        g_val = (getattr(self, "goal", None) or "").strip()
        if len(p_val) < 5 and len(g_val) < 5:
            raise ValueError("Either 'prompt' or 'goal' must be provided with at least 5 characters.")
=======
    def check_prompt(self):
        if len((self.prompt or "").strip()) < 5:
            raise ValueError("'prompt' must be at least 5 characters.")
>>>>>>> 1968af1c7da655c140984a4493392bfbb3a34aa4
        return self

class WorkflowTrigger(BaseModel):
    type: str
    config: Dict[str, Any] = Field(default_factory=dict)

class WorkflowNode(BaseModel):
    id: str
    type: str
    label: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)

class WorkflowEdge(BaseModel):
    id: Optional[str] = None
    source_node_key: str
    target_node_key: str
    condition_expression: Optional[str] = None
    is_default_branch: bool = False
    join_node_key: Optional[str] = None
    sort_order: int = 0

class WorkflowVariable(BaseModel):
    name: str
    type: str = "string"
    default: Optional[Any] = None
    value: Optional[Any] = None

class WorkflowDefinition(BaseModel):
    trigger: WorkflowTrigger
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
    variables: List[WorkflowVariable] = Field(default_factory=list)
    settings: Dict[str, Any] = Field(default_factory=dict)

class GeneratedWorkflow(BaseModel):
    name: str
    description: str
    method: Literal["ai_confirmed", "ai_repaired", "fallback"] = "ai_confirmed"
    template_id: Optional[int] = None
    definition: WorkflowDefinition

class ValidationResult(BaseModel):
    is_publishable: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

class AIInfo(BaseModel):
    provider: str
    model: str
    attempts: int

class AIWorkflowResponse(BaseModel):
    success: bool
    workflow: GeneratedWorkflow
    validation: ValidationResult
    ai: AIInfo
    context_documents_used: List[str] = Field(
        default_factory=list,
        description="article_ids whose content was actually retrieved and used as grounding context. "
                     "May be a subset of the requested article_ids (or empty) if some had no indexed/active content."
    )
