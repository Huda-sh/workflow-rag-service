from pydantic import BaseModel, Field
from typing import List, Optional, Any

class IndexDocumentResponse(BaseModel):
    document_id: str
    article_id: str
    title: str
    category: str
    tenant_id: str
    chunks_count: int
    status: str

class ReindexDocumentResponse(BaseModel):
    document_id: str
    article_id: str
    title: str
    category: str
    tenant_id: str
    chunks_count: int
    status: str

class ToggleStatusRequest(BaseModel):
    article_id: str
    status: str = Field(..., description="Target status: 'active' or 'inactive'")
    tenant_id: Optional[str] = None

class ToggleStatusResponse(BaseModel):
    article_id: str
    status: str
    message: str

class DeleteDocumentRequest(BaseModel):
    document_id: str
    tenant_id: Optional[str] = None

class DeleteDocumentResponse(BaseModel):
    document_id: str
    status: str

class SearchRequest(BaseModel):
    query: str
    category: Optional[str] = Field(None, description="Optional category query filter or boost target")
    tenant_id: Optional[str] = Field(None, description="Tenant ID filter")
    limit: Optional[int] = Field(10, description="Number of results to return (default 10)")
    tags: Optional[List[str]] = Field(None, description="Filter by tags")
    status_filter: Optional[str] = Field("active", description="Status filter (default: active)")
    article_ids: Optional[List[str]] = Field(None, description="Optional list of article/document IDs to restrict search to")

class SearchResultItem(BaseModel):
    chunk_text: str
    title: str
    document_id: str
    article_id: Optional[str] = None
    category: Optional[str] = "general"
    status: Optional[str] = "active"
    tenant_id: Optional[str] = None
    heading: Optional[str] = None
    heading_path: Optional[str] = None
    source_format: Optional[str] = None
    tags: List[str]
    score: float

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]

class ChatRequest(BaseModel):
    question: str
    category: Optional[str] = Field(None, description="Optional category hint")
    tenant_id: Optional[str] = Field(None, description="Tenant ID filter")
    limit: Optional[int] = Field(10, description="Number of context chunks to retrieve (default 10)")
    tags: Optional[List[str]] = Field(None, description="Filter by tags")
    article_ids: Optional[List[str]] = Field(None, description="Optional list of article/document IDs to restrict context retrieval to")

class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: List[SearchResultItem]

class HealthResponse(BaseModel):
    status: str
    qdrant: dict
    embedding_model: dict
    llm_provider: dict
