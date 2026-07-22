from pydantic import BaseModel, Field
from typing import List, Optional

class IndexDocumentResponse(BaseModel):
    document_id: str
    title: str
    chunks_count: int
    status: str

class DeleteDocumentRequest(BaseModel):
    document_id: str

class DeleteDocumentResponse(BaseModel):
    document_id: str
    status: str

class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = Field(5, description="Number of results to return")
    tags: Optional[List[str]] = Field(None, description="Filter by tags")

class SearchResultItem(BaseModel):
    chunk_text: str
    title: str
    document_id: str
    tags: List[str]
    score: float

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]

