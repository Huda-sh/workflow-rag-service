import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
import io
import os

# Set environment variables for testing before importing settings
os.environ["QDRANT_URL"] = ":memory:"
os.environ["QDRANT_COLLECTION"] = "test_knowledge_base"
os.environ["EMBEDDING_MODEL"] = "mock-model"

from app.main import app
from app.config.settings import settings
from app.services.document_processor import DocumentProcessor
from app.api.endpoints import embedding_service, vector_db_service, reranker_service

client = TestClient(app)
if settings.RAG_SERVICE_API_KEY:
    client.headers.update({"X-API-Key": settings.RAG_SERVICE_API_KEY})

DUMMY_VECTOR = [0.1] * 768
DUMMY_VECTORS = [[0.1] * 768]

def dummy_rerank(query, candidates, top_k=3):
    return candidates[:top_k]

@pytest.fixture(autouse=True)
def mock_services():
    """
    Mock embedding and reranker service methods to prevent downloading large models during testing.
    """
    with patch.object(embedding_service, 'get_embedding', return_value=DUMMY_VECTOR), \
         patch.object(embedding_service, 'get_embeddings', return_value=DUMMY_VECTORS), \
         patch.object(reranker_service, 'rerank', side_effect=dummy_rerank):
        yield

def test_document_processor_split_text():
    """
    Tests text chunking with 500 characters and 50 characters overlap.
    """
    text = " ".join([f"word_{i:04d}" for i in range(100)])
    chunks = DocumentProcessor.split_text(text, chunk_size=500, overlap=50)
    
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk) <= 500
        
    assert DocumentProcessor.split_text("", 500, 50) == []
    
    with pytest.raises(ValueError):
        DocumentProcessor.split_text(text, 0, 50)
        
    with pytest.raises(ValueError):
        DocumentProcessor.split_text(text, 500, 500)

def test_health_check():
    """
    Verify health check returns correct system statuses for Qdrant, Embedding model, and LLM provider.
    """
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert "qdrant" in data
    assert "embedding_model" in data
    assert "llm_provider" in data

def test_index_document_txt():
    """
    Test uploading and indexing a TXT document with tenant_id.
    """
    file_content = b"This is a test document about artificial intelligence. RAG stands for Retrieval-Augmented Generation."
    file_io = io.BytesIO(file_content)
    
    response = client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "RAG Overview", "tenant_id": "tenant-1", "tags": "rag,ai,test", "document_id": "doc-123"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["document_id"] == "doc-123"
    assert data["title"] == "RAG Overview"
    assert data["tenant_id"] == "tenant-1"
    assert data["chunks_count"] > 0
    assert data["status"] in ["active", "indexed"]

def test_reindex_document():
    """
    Test re-indexing an existing document.
    """
    file_io1 = io.BytesIO(b"Original document content.")
    client.post(
        "/index-document",
        files={"file": ("test.txt", file_io1, "text/plain")},
        data={"title": "Original Title", "tenant_id": "tenant-1", "document_id": "doc-reindex"}
    )

    file_io2 = io.BytesIO(b"Updated document content with new details.")
    response = client.post(
        "/reindex-document",
        files={"file": ("test.txt", file_io2, "text/plain")},
        data={"title": "Updated Title", "tenant_id": "tenant-1", "document_id": "doc-reindex"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["document_id"] == "doc-reindex"
    assert data["title"] == "Updated Title"
    assert data["status"] in ["active", "reindexed"]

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
    file_io = io.BytesIO(b"Temporary document content.")
    client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "Temp Doc", "tags": "temp", "document_id": "doc-to-delete"}
    )
    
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
    file_io = io.BytesIO(b"Search query target text. Artificial intelligence is awesome.")
    client.post(
        "/index-document",
        files={"file": ("test.txt", file_io, "text/plain")},
        data={"title": "Search Target", "tenant_id": "tenant-1", "tags": "search_tag", "document_id": "doc-to-search"}
    )
    
    response = client.post(
        "/search",
        json={"query": "artificial intelligence", "tenant_id": "tenant-1", "limit": 2, "tags": ["search_tag"]}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "artificial intelligence"
    assert len(data["results"]) > 0
    assert data["results"][0]["document_id"] == "doc-to-search"
    assert data["results"][0]["title"] == "Search Target"
    assert "score" in data["results"][0]

def test_chat_endpoint():
    """
    Test POST /chat endpoint.
    """
    file_io = io.BytesIO(b"# Artificial Intelligence\nAI is transforming modern business workflows.")
    client.post(
        "/index-document",
        files={"file": ("ai_guide.txt", file_io, "text/plain")},
        data={"title": "AI Guide", "tenant_id": "tenant-1", "document_id": "doc-ai"}
    )

    response = client.post(
        "/chat",
        json={"question": "What is transforming business workflows?", "tenant_id": "tenant-1"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["question"] == "What is transforming business workflows?"
    assert "answer" in data
    assert len(data["sources"]) > 0

def test_search_and_chat_with_article_ids_filter():
    """
    Test that searching and chatting with specific article_ids restricts results to selected files.
    """
    file_io1 = io.BytesIO(b"Python language is great for data science and AI development.")
    client.post(
        "/index-document",
        files={"file": ("python.txt", file_io1, "text/plain")},
        data={"title": "Python Overview", "tenant_id": "tenant-filter", "document_id": "doc-python-101"}
    )

    file_io2 = io.BytesIO(b"Java language is popular for enterprise microservices.")
    client.post(
        "/index-document",
        files={"file": ("java.txt", file_io2, "text/plain")},
        data={"title": "Java Overview", "tenant_id": "tenant-filter", "document_id": "doc-java-202"}
    )

    # 1. Search restricting to Python doc only
    search_res = client.post(
        "/search",
        json={
            "query": "language",
            "tenant_id": "tenant-filter",
            "article_ids": ["doc-python-101"]
        }
    )
    assert search_res.status_code == 200
    search_data = search_res.json()
    assert len(search_data["results"]) > 0
    assert all(item["article_id"] == "doc-python-101" for item in search_data["results"])

    # 2. Chat restricting to Java doc only
    chat_res = client.post(
        "/chat",
        json={
            "question": "What language is used for enterprise?",
            "tenant_id": "tenant-filter",
            "article_ids": ["doc-java-202"]
        }
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert len(chat_data["sources"]) > 0
    assert all(src["article_id"] == "doc-java-202" for src in chat_data["sources"])

def test_typo_correction_in_arabic_normalizer():
    """
    Test ArabicNormalizer.correct_typos for repeated characters and common typos.
    """
    from app.services.arabic_normalizer import ArabicNormalizer
    assert ArabicNormalizer.correct_typos("سسسؤال") == "سؤال"
    assert ArabicNormalizer.correct_typos("استفسااار") == "استفسار"
    assert ArabicNormalizer.correct_typos("سياسسةة") == "سياسة"

def test_search_with_misspelled_query():
    """
    Test that search with misspelled words still returns relevant results due to typo correction.
    """
    file_io = io.BytesIO(b"Annual leave entitlement policy details.")
    client.post(
        "/index-document",
        files={"file": ("leave.txt", file_io, "text/plain")},
        data={"title": "Leave Policy", "tenant_id": "tenant-typo", "document_id": "doc-typo-test"}
    )

    response = client.post(
        "/search",
        json={"query": "Annual leavee", "tenant_id": "tenant-typo"}
    )
    assert response.status_code == 200
    assert len(response.json()["results"]) > 0


