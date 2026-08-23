import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.ai_agent_nodes import (
    ClassifierConfig,
    ClassifierDimension,
    ClassifierExecuteRequest,
    GeneratorConfig,
    GeneratorExecuteRequest,
)
from app.services.ai_agent_nodes_service import AIAgentNodesService

client = TestClient(app)

# Dummy test LLM Provider for unit testing
class DummyLLMProvider:
    async def generate_json(self, system_prompt: str, user_prompt: str):
        if "Classifier" in system_prompt:
            return {
                "results": {
                    "urgency": {"selected_option": "high", "confidence": 0.96},
                    "category": {"selected_option": "technical", "confidence": 0.91}
                }
            }
        else:
            return {
                "generated_content": "Dear Customer, Thank you for contacting us regarding your request.",
                "confidence": 0.98
            }

@pytest.mark.asyncio
async def test_classifier_service_configure_and_execute():
    service = AIAgentNodesService(llm_provider=DummyLLMProvider())

    config = ClassifierConfig(
        dimensions=[
            ClassifierDimension(name="urgency", options=["low", "medium", "high"]),
            ClassifierDimension(name="category", options=["general", "technical", "billing"])
        ],
        kbDocs=["doc_101", "doc_102"],
        contextVars=["input_text"]
    )

    conf_res = service.configure_classifier(config)
    assert conf_res.valid is True
    assert len(conf_res.errors) == 0

    exec_req = ClassifierExecuteRequest(
        input_text="My server crashed and production is down!",
        config=config
    )

    exec_res = await service.execute_classifier(exec_req)
    assert exec_res.status == "success"
    assert exec_res.classification_results["urgency"]["selected_option"] == "high"
    assert exec_res.classification_results["urgency"]["confidence"] == 0.96
    assert exec_res.audit_record.kb_docs_used == ["doc_101", "doc_102"]
    assert exec_res.audit_record.tokens_consumed > 0
    assert "urgency" in exec_res.audit_record.confidence_scores

@pytest.mark.asyncio
async def test_generator_service_configure_and_execute():
    service = AIAgentNodesService(llm_provider=DummyLLMProvider())

    config = GeneratorConfig(
        contentType="email",
        tone="professional",
        template="Hello {{customer_name}}, your ticket #{{ticket_id}} is received.",
        output_variable_name="reply_email",
        kbDocs=["doc_201"]
    )

    conf_res = service.configure_generator(config)
    assert conf_res.valid is True

    exec_req = GeneratorExecuteRequest(
        context_data={"customer_name": "Alice", "ticket_id": "9942"},
        config=config
    )

    exec_res = await service.execute_generator(exec_req)
    assert exec_res.status == "success"
    assert exec_res.output_variable_name == "reply_email"
    assert exec_res.audit_record.kb_docs_used == ["doc_201"]
    assert exec_res.audit_record.tokens_consumed > 0
    assert "generation_quality" in exec_res.audit_record.confidence_scores

def test_api_endpoints_classifier():
    # Test classifier configure endpoint
    conf_payload = {
        "config": {
            "dimensions": [
                {"name": "department", "options": ["sales", "support"]}
            ],
            "kbDocs": ["kb_1"]
        }
    }
    headers = {"X-API-Key": "test_key"} # Or valid headers if configured
    response = client.post("/api/v1/nodes/ai-classifier/configure", json=conf_payload, headers=headers)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["valid"] is True

def test_api_endpoints_generator():
    # Test generator configure endpoint
    conf_payload = {
        "config": {
            "contentType": "proposal",
            "tone": "friendly",
            "template": "Proposal for {{client_name}}"
        }
    }
    headers = {"X-API-Key": "test_key"}
    response = client.post("/api/v1/nodes/ai-generator/configure", json=conf_payload, headers=headers)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["valid"] is True
