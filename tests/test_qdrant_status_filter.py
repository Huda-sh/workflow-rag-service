import pytest
import io
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.config.settings import settings
from app.api.endpoints import embedding_service, reranker_service
from app.services.intent_classifier import IntentClassifier

client = TestClient(app)
if settings.RAG_SERVICE_API_KEY:
    client.headers.update({"X-API-Key": settings.RAG_SERVICE_API_KEY})

DUMMY_VECTOR = [0.1] * 768
DUMMY_VECTORS = [[0.1] * 768]

def dummy_rerank(query, candidates, top_k=3):
    return candidates[:top_k]

@pytest.fixture(autouse=True)
def mock_services():
    with patch.object(embedding_service, 'get_embedding', return_value=DUMMY_VECTOR), \
         patch.object(embedding_service, 'get_embeddings', return_value=DUMMY_VECTORS), \
         patch.object(reranker_service, 'rerank', side_effect=dummy_rerank):
        yield

def test_intent_classifier_prediction():
    cat_faq = IntentClassifier.predict_category("كيف أقوم بتغيير كلمة المرور؟")
    assert cat_faq == "FAQ"

    cat_policy = IntentClassifier.predict_category("ما هي سياسة الإجازات السنوية؟")
    assert cat_policy == "Policy"

    cat_error = IntentClassifier.predict_category("تطبيق النظام لا يعمل وظهر رمز الخطأ 500")
    assert cat_error == "Troubleshooting guide"

def test_toggle_status_and_active_filtering():
    # 1. Index document as active
    file_io = io.BytesIO(b"# Policy\nActive Policy Details")
    index_res = client.post(
        "/index-document",
        files={"file": ("policy.txt", file_io, "text/plain")},
        data={"title": "Company Policy", "article_id": "art-999", "category": "Policy", "status": "active"}
    )
    assert index_res.status_code == 201
    assert index_res.json()["status"] == "active"

    # 2. Verify search returns active article
    search_res1 = client.post("/search", json={"query": "Policy Details", "status_filter": "active"})
    assert search_res1.status_code == 200
    assert any(item["article_id"] == "art-999" for item in search_res1.json()["results"])

    # 3. Toggle status to inactive
    patch_res = client.patch(
        "/toggle-status",
        json={"article_id": "art-999", "status": "inactive"}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "inactive"

    # 4. Search for active items -> inactive article MUST NOT appear
    search_res2 = client.post("/search", json={"query": "Policy Details", "status_filter": "active"})
    assert search_res2.status_code == 200
    assert not any(item["article_id"] == "art-999" for item in search_res2.json()["results"])
