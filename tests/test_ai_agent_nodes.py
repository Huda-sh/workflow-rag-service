import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config.settings import settings
from app.schemas.ai_agent_nodes import (
    AIGenerateRequest,
    AIGenerateResponse,
    AIClassifyRequest,
    AIClassifyResponse,
)
from app.services.ai_agent_nodes_service import AIAgentNodesService

client = TestClient(app)

# Dummy test LLM Provider for unit testing
class DummyLLMProvider:
    async def generate_json(self, system_prompt: str, user_prompt: str):
        if "Classifier" in system_prompt:
            return {
                "classification": "shipping",
                "confidence": 0.87
            }
        else:
            return {
                "content": "Hi there, following up on your request.",
                "confidence": 0.98
            }

@pytest.mark.asyncio
async def test_generate_text_service():
    service = AIAgentNodesService(llm_provider=DummyLLMProvider())
    req = AIGenerateRequest(
        prompt="Write a friendly follow-up email about the order",
        tenant_id="42",
        tone="friendly",
        output_variable="generated_email"
    )
    res = await service.generate_text(req)
    assert res.success is True
    assert res.content != ""
    assert res.provider is not None
    assert res.output_variable == "generated_email"

@pytest.mark.asyncio
async def test_classify_text_service():
    service = AIAgentNodesService(llm_provider=DummyLLMProvider())
    req = AIClassifyRequest(
        text="I'd like a refund for my last order, it arrived damaged.",
        categories=["billing", "shipping", "product_defect", "general_inquiry"],
        tenant_id="42",
        output_variable="category_result"
    )
    res = await service.classify_text(req)
    assert res.success is True
    assert res.classification == "shipping"
    assert res.confidence == 0.87
    assert res.output_variable == "category_result"

def test_api_key_authentication_enforcement():
    # Test missing/garbage API key returns 401 using real verify_api_key logic
    from app.api.deps import verify_api_key
    app.dependency_overrides.pop(verify_api_key, None)
    try:
        bad_headers = {"X-API-Key": "invalid_garbage_key"}
        resp = client.post("/api/v1/ai/generate", json={"prompt": "test", "tenant_id": "1"}, headers=bad_headers)
        if settings.RAG_SERVICE_API_KEY:
            assert resp.status_code == 401
    finally:
        app.dependency_overrides[verify_api_key] = lambda: None

def test_laravel_ai_generate_endpoint_success_and_validation():
    from app.api.endpoints import ai_agent_nodes_service
    orig_provider = ai_agent_nodes_service.llm_provider
    ai_agent_nodes_service.llm_provider = DummyLLMProvider()
    try:
        # Test valid generate request
        payload = {
            "prompt": "Write a friendly follow-up email about the order",
            "tenant_id": "42",
            "tone": "friendly"
        }
        headers = {"X-API-Key": settings.RAG_SERVICE_API_KEY or "test_key"}
        response = client.post("/api/v1/ai/generate", json=payload, headers=headers)
        assert response.status_code == 200
        res_data = response.json()
        assert res_data["success"] is True
        assert "content" in res_data
        assert "provider" in res_data

        # Test invalid request missing tenant_id (hard failure 422/400 with detail)
        invalid_payload = {
            "prompt": "Write email",
            "tenant_id": ""
        }
        response_err = client.post("/api/v1/ai/generate", json=invalid_payload, headers=headers)
        assert response_err.status_code in [400, 422]
        assert "detail" in response_err.json()
    finally:
        ai_agent_nodes_service.llm_provider = orig_provider

def test_laravel_ai_classify_endpoint_success_and_validation():
    from app.api.endpoints import ai_agent_nodes_service
    orig_provider = ai_agent_nodes_service.llm_provider
    ai_agent_nodes_service.llm_provider = DummyLLMProvider()
    try:
        # Test valid classify request
        payload = {
            "text": "I'd like a refund for my last order, it arrived damaged.",
            "categories": ["billing", "shipping", "product_defect", "general_inquiry"],
            "tenant_id": "42"
        }
        headers = {"X-API-Key": settings.RAG_SERVICE_API_KEY or "test_key"}
        response = client.post("/api/v1/ai/classify", json=payload, headers=headers)
        assert response.status_code == 200
        res_data = response.json()
        assert res_data["success"] is True
        assert res_data["classification"] in payload["categories"]
        assert "confidence" in res_data

        # Test invalid request with fewer than 2 categories (hard failure 422/400 with detail)
        invalid_payload = {
            "text": "Help me",
            "categories": ["single_category"]
        }
        response_err = client.post("/api/v1/ai/classify", json=invalid_payload, headers=headers)
        assert response_err.status_code in [400, 422]
        assert "detail" in response_err.json()
    finally:
        ai_agent_nodes_service.llm_provider = orig_provider
