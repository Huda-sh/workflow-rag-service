import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
import io
from docx import Document as DocxDocument

# Set environment variables for testing before importing settings
import os
os.environ["QDRANT_URL"] = ":memory:"
os.environ["QDRANT_COLLECTION"] = "test_knowledge_base"
os.environ["EMBEDDING_MODEL"] = "mock-model"

from app.main import app
from app.services.document_processor import DocumentProcessor
from app.api.endpoints import embedding_service, vector_db_service

client = TestClient(app)

# Dummy embeddings for tests (size 1024 to match BAEI/bge-m3 output format)
DUMMY_VECTOR = [0.1] * 1024
DUMMY_VECTORS = [[0.1] * 1024]

@pytest.fixture(autouse=True)
def mock_services():
    """
    Mock embedding service methods to prevent downloading large models
    during testing.
    """
    with patch.object(embedding_service, 'get_embedding', return_value=DUMMY_VECTOR), \
         patch.object(embedding_service, 'get_embeddings', return_value=DUMMY_VECTORS):
        yield

def test_document_processor_split_text():
    """
    Tests text chunking with 500 characters and 50 characters overlap.
    """
    # Create text with 1000 characters
    text = " ".join([f"word_{i:04d}" for i in range(100)]) # roughly 900+ chars
    
    chunks = DocumentProcessor.split_text(text, chunk_size=500, overlap=50)
    
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk) <= 500
        
    # Check that it splits correctly
    assert DocumentProcessor.split_text("", 500, 50) == []
    
    with pytest.raises(ValueError):
        DocumentProcessor.split_text(text, 0, 50)
        
    with pytest.raises(ValueError):
        DocumentProcessor.split_text(text, 500, 500)

def test_health_check():
    """
    Verify health check returns correct system statuses.
    """
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["qdrant_url"] == ":memory:"

def test_index_document_txt():
    """
    Test uploading and indexing a TXT document.
    """
    file_content = b"This is a test document about artificial intelligence. RAG stands for Retrieval-Augmented Generation."
    file_io = io.BytesIO(file_content)
    
    # Mock tags and title
    response = client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "RAG Overview", "tags": "rag,ai,test", "document_id": "doc-123"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["document_id"] == "doc-123"
    assert data["title"] == "RAG Overview"
    assert data["chunks_count"] > 0
    assert data["status"] == "indexed"

def test_index_document_unsupported_format():
    """
    Test that uploading an unsupported format returns a 400 error.
    """
    file_content = b"Some binary data"
    file_io = io.BytesIO(file_content)
    
    response = client.post(
        "/index-document",
        files={"file": ("test.bin", file_io, "application/octet-stream")}
    )
    
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]

def test_delete_document():
    """
    Test deleting a document by its document_id.
    """
    # Index a document
    file_io = io.BytesIO(b"Temporary document content.")
    client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "Temp Doc", "tags": "temp", "document_id": "doc-to-delete"}
    )
    
    # Delete the document
    response = client.post(
        "/delete-document",
        json={"document_id": "doc-to-delete"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["document_id"] == "doc-to-delete"
    assert data["status"] == "deleted"

def test_search_document():
    """
    Test performing a similarity search on indexed document.
    """
    # 1. Index a document first
    file_io = io.BytesIO(b"Search query target text. Artificial intelligence is awesome.")
    client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "Search Target", "tags": "search_tag", "document_id": "doc-to-search"}
    )
    
    # 2. Search for similar content
    response = client.post(
        "/search",
        json={"query": "artificial intelligence", "limit": 2, "tags": ["search_tag"]}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "artificial intelligence"
    assert len(data["results"]) > 0
    assert data["results"][0]["document_id"] == "doc-to-search"
    assert data["results"][0]["title"] == "Search Target"
    assert "Search query target text" in data["results"][0]["chunk_text"]
    assert "score" in data["results"][0]

