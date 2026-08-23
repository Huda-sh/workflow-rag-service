from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Dict, Any, Literal

class AuditRecord(BaseModel):
    """
    Standardized audit record required for all AI Agent Nodes.
    Logs knowledge base documents used, total LLM tokens consumed, and confidence scores.
    """
    kb_docs_used: List[str] = Field(default_factory=list, description="List of knowledge base document IDs used")
    tokens_consumed: int = Field(0, description="Total tokens consumed during processing")
    confidence_scores: Dict[str, float] = Field(default_factory=dict, description="Confidence scores per classification dimension or generation task")

# ── CLASSIFIER SCHEMAS ───────────────────────────────────────────────────────

class ClassifierDimension(BaseModel):
    name: str = Field(..., description="Name of classification dimension e.g. 'priority' or 'department'")
    options: List[str] = Field(..., description="Allowed classification values e.g. ['high', 'medium', 'low']")

    @model_validator(mode='after')
    def validate_options(self):
        if not self.options:
            raise ValueError("Each dimension must have at least one valid option.")
        return self

class ClassifierConfig(BaseModel):
    dimensions: List[ClassifierDimension] = Field(..., description="One or more classification dimensions")
    kbDocs: Optional[List[str]] = Field(default_factory=list, description="Knowledge base document IDs")
    contextVars: Optional[List[str]] = Field(default_factory=list, description="Context variable mappings")

class ClassifierConfigureRequest(BaseModel):
    config: ClassifierConfig

class ClassifierConfigureResponse(BaseModel):
    valid: bool
    errors: List[str] = Field(default_factory=list)
    config: ClassifierConfig

class ClassifierExecuteRequest(BaseModel):
    input_text: str = Field(..., description="Input text data to classify")
    config: ClassifierConfig
    context_data: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ClassifierExecuteResponse(BaseModel):
    status: str = "success"
    classification_results: Dict[str, Dict[str, Any]] = Field(
        ...,
        description="Results mapping dimension name to selected option and confidence score"
    )
    audit_record: AuditRecord

# ── GENERATOR SCHEMAS ────────────────────────────────────────────────────────

class GeneratorConfig(BaseModel):
    contentType: Literal["email", "proposal", "report", "social"] = Field(..., description="Output content type")
    tone: Literal["professional", "friendly", "urgent"] = Field(..., description="Communication tone")
    template: str = Field(..., description="Rich text template with placeholder variables e.g. {{context.customer_name}}")
    output_variable_name: str = Field("generated_content", description="Variable name to store generated output")
    kbDocs: Optional[List[str]] = Field(default_factory=list, description="Knowledge base document IDs")
    contextVars: Optional[List[str]] = Field(default_factory=list, description="Context variable mappings")

class GeneratorConfigureRequest(BaseModel):
    config: GeneratorConfig

class GeneratorConfigureResponse(BaseModel):
    valid: bool
    errors: List[str] = Field(default_factory=list)
    config: GeneratorConfig

class GeneratorExecuteRequest(BaseModel):
    context_data: Dict[str, Any] = Field(default_factory=dict, description="Workflow context variables for template substitution")
    config: GeneratorConfig

class GeneratorExecuteResponse(BaseModel):
    status: str = "success"
    output_variable_name: str
    output_content: str
    audit_record: AuditRecord
