from pydantic import BaseModel, Field, model_validator
from typing import List, Optional

# ── RAG SERVICE API — AI GENERATOR & AI CLASSIFICATION NODE SCHEMAS ──────────

class AIGenerateRequest(BaseModel):
    prompt: str = Field(..., description="Prompt text to generate content from")
    tenant_id: str = Field(..., description="Tenant ID (server-set by Laravel)")
    tone: Optional[str] = Field(None, description="Free-text communication tone e.g. 'friendly'")
    article_ids: Optional[List[str]] = Field(default_factory=list, description="Optional document IDs for grounding")
    output_variable: Optional[str] = Field(None, description="Optional variable name to store generated output")

    @model_validator(mode='after')
    def validate_fields(self):
        if not self.prompt or not str(self.prompt).strip():
            raise ValueError("prompt is required")
        if not self.tenant_id or not str(self.tenant_id).strip():
            raise ValueError("tenant_id is required")
        return self

class AIGenerateResponse(BaseModel):
    success: bool
    content: str = Field("", description="The generated text")
    provider: str = Field("groq", description="Which LLM provider produced content, or 'fallback'")
    documents_used: List[str] = Field(default_factory=list, description="IDs of documents used for grounding")
    output_variable: Optional[str] = Field(None, description="Variable name where content is stored")
    error: Optional[str] = Field(None, description="Error message if soft failure")

class AIClassifyRequest(BaseModel):
    text: str = Field(..., description="Text to classify")
    categories: List[str] = Field(..., description="List of allowed categories (at least 2 required)")
    tenant_id: Optional[str] = Field(None, description="Tenant ID")
    output_variable: Optional[str] = Field(None, description="Optional variable name to store classification result")

    @model_validator(mode='after')
    def validate_categories(self):
        if not self.text or not str(self.text).strip():
            raise ValueError("text is required")
        if not self.categories or len(self.categories) < 2:
            raise ValueError("categories must contain at least 2 values")
        return self

class AIClassifyResponse(BaseModel):
    success: bool
    classification: Optional[str] = Field(None, description="Selected category from request")
    confidence: float = Field(0.0, description="Confidence score between 0 and 1")
    output_variable: Optional[str] = Field(None, description="Variable name where classification is stored")
    error: Optional[str] = Field(None, description="Error message if soft failure")
