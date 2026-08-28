import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.config.settings import settings
from app.schemas.ai_workflow import AIWorkflowRequest, AIWorkflowResponse
from app.services.ai_workflow.node_registry import WORKFLOW_NODES, get_allowed_node_types
from app.services.ai_workflow.prompt_builder import PromptBuilder
from app.services.ai_workflow.validator import WorkflowValidator
from app.services.ai_workflow.repair import RepairPromptBuilder
from app.services.ai_workflow.service import AIWorkflowCompilerService
from app.services.llm.base import LLMProvider

client = TestClient(app)
if settings.RAG_SERVICE_API_KEY:
    client.headers.update({"X-API-Key": settings.RAG_SERVICE_API_KEY})

# ── 1. Node Registry Tests ──────────────────────────────────────────────────

def test_node_registry_contains_supported_nodes():
    nodes = get_allowed_node_types()
    assert "form-trigger" in nodes
    assert "send-email" in nodes
    assert "human-task" in nodes
    assert "if-else" in nodes
    assert "http-request" in nodes
    assert "ai-custom" in nodes
    assert "terminate" in nodes

def test_node_registry_config_schemas():
    assert "formName" in WORKFLOW_NODES["form-trigger"]["config"]
    assert "to" in WORKFLOW_NODES["send-email"]["config"]
    assert "taskName" in WORKFLOW_NODES["human-task"]["config"]
    assert "status" in WORKFLOW_NODES["terminate"]["config"]

# ── 2. Prompt Builder Tests ──────────────────────────────────────────────────

def test_prompt_builder_rules():
    req = AIWorkflowRequest(
        workflow_name="Leave Request Workflow",
        goal="Process leave request, send confirmation email, and assign manager task",
        trigger_description="When employee submits form",
        steps=["Receive request", "Send email", "Create task for manager"],
        conditions=["If duration > 5 days require GM approval"]
    )
    sys_prompt, user_prompt = PromptBuilder.build_prompts(req)

    assert "ONLY USE ALLOWED NODE TYPES" in sys_prompt
    assert "NEVER generate \"branch_type\"" in sys_prompt
    assert "ASCII-SAFE SEMANTIC NODE IDs & STRICT ENGLISH ONLY" in sys_prompt
    assert "MANDATORY TRIGGER NODE IN NODES ARRAY" in sys_prompt
    assert "MANDATORY TERMINATE NODE FOR ALL ENDING BRANCHES" in sys_prompt
    assert "Leave Request Workflow" in user_prompt
    assert "AVAILABLE NODES" in user_prompt

def test_prompt_builder_single_prompt():
    req = AIWorkflowRequest(
        prompt="When a leave form is received, send confirmation email and assign a review task then terminate."
    )
    sys_prompt, user_prompt = PromptBuilder.build_prompts(req)

    assert "ONLY USE ALLOWED NODE TYPES" in sys_prompt
    assert "USER WORKFLOW PROMPT / REQUIREMENTS" in user_prompt
    assert "leave form" in user_prompt

# ── 3. Local Validator Tests ────────────────────────────────────────────────

def test_validator_valid_workflow():
    valid_def = {
        "name": "Leave Request Process",
        "description": "Automated leave request workflow",
        "trigger": {"type": "form-trigger", "config": {"formName": "Leave Form"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Leave Form"}},
            {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "hr@co.com", "to": "mgr@co.com", "subject": "New Leave Request"}},
            {"id": "task_1", "type": "human-task", "label": "Review Leave", "config": {"taskName": "Review", "outcomes": ["approved", "rejected"]}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow", "config": {"status": "completed"}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "send_email_1", "target_node_key": "task_1", "is_default_branch": True},
            {"id": "e3", "source_node_key": "task_1", "target_node_key": "end_1", "is_default_branch": True}
        ],
        "variables": [],
        "settings": {}
    }
    res = WorkflowValidator.validate_local(valid_def)
    assert res.is_publishable is True
    assert len(res.errors) == 0

def test_validator_rejects_missing_trigger():
    invalid_def = {
        "nodes": [
            {"id": "n1", "type": "send-email", "config": {"from": "a@a.com", "to": "b@b.com", "subject": "hi"}},
            {"id": "end_1", "type": "terminate", "config": {"status": "completed"}}
        ],
        "edges": []
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("trigger" in err.lower() for err in res.errors)

def test_validator_rejects_missing_trigger_in_nodes():
    invalid_def = {
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Hi"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow", "config": {}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "send_email_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("Trigger node 'form-trigger' must be present inside the 'nodes' array" in err for err in res.errors)

def test_validator_rejects_missing_terminate_node():
    invalid_def = {
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {}},
            {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Hi"}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("terminate" in err.lower() for err in res.errors)

def test_validator_rejects_arabic_text():
    arabic_def = {
        "name": "وورك فلو طلب إجازة",
        "description": "وصف بالعربي",
        "trigger": {"type": "form-trigger", "config": {"formName": "Form"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "نموذج الطلب", "config": {}},
            {"id": "end_1", "type": "terminate", "label": "إنهاء", "config": {}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(arabic_def)
    assert res.is_publishable is False
    assert any("Arabic characters" in err for err in res.errors)

def test_validator_rejects_branch_type():
    invalid_def = {
        "trigger": {"type": "form-trigger", "config": {}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {}},
            {"id": "n1", "type": "send-email", "label": "Send Email", "config": {"from": "a@a.com", "to": "b@b.com", "subject": "hi"}},
            {"id": "end_1", "type": "termination-node", "label": "End Workflow", "config": {}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "n1", "branch_type": "true"},
            {"id": "e2", "source_node_key": "n1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("branch_type" in err for err in res.errors)

def test_validator_rejects_invalid_edge_references():
    invalid_def = {
        "trigger": {"type": "form-trigger", "config": {}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {}},
            {"id": "n1", "type": "send-email", "label": "Send Email", "config": {"from": "a@a.com", "to": "b@b.com", "subject": "hi"}},
            {"id": "end_1", "type": "termination-node", "label": "End Workflow", "config": {}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "non_existent_node", "target_node_key": "n1"}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("non_existent_node" in err for err in res.errors)

# ── 4. Repair Prompt Tests ──────────────────────────────────────────────────

def test_repair_prompt_builder():
    prev_json = {
        "trigger": {"type": "form-trigger"},
        "nodes": [{"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}}],
        "edges": [{"source_node_key": "a", "target_node_key": "b", "branch_type": "legacy"}]
    }
    errors = ["Edge at index 0 contains prohibited legacy field 'branch_type'."]
    
    sys_p, user_p = RepairPromptBuilder.build_repair_prompts(prev_json, errors)
    assert "DO NOT redesign the workflow from scratch" in sys_p
    assert "NEVER generate \"branch_type\"" in sys_p
    assert "MANDATORY TRIGGER NODE IN NODES ARRAY" in sys_p
    assert "MANDATORY TERMINATE NODE FOR ALL LEAF NODES" in sys_p
    assert "branch_type" in user_p

# ── 5. End-to-End Compiler Endpoint Tests (Mocking LLM) ──────────────────────

def test_generate_ai_workflow_endpoint_success():
    mock_llm_json = {
        "name": "Customer Request Processing",
        "description": "Workflow to process customer incoming contact requests",
        "method": "ai_confirmed",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Customer Contact Form"}},
            "nodes": [
                {
                    "id": "form-trigger",
                    "type": "form-trigger",
                    "label": "Form Trigger",
                    "config": {"formName": "Customer Contact Form"}
                },
                {
                    "id": "send_confirmation_email",
                    "type": "send-email",
                    "label": "Send Email Confirmation",
                    "config": {"from": "info@co.com", "to": "{{context.email}}", "subject": "Request Received"}
                },
                {
                    "id": "create_customer_task",
                    "type": "human-task",
                    "label": "Review Request",
                    "config": {"taskName": "Review Request", "outcomes": ["approved", "rejected"]}
                },
                {
                    "id": "end_workflow",
                    "type": "terminate",
                    "label": "End Workflow",
                    "config": {"status": "completed"}
                }
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source_node_key": "form-trigger",
                    "target_node_key": "send_confirmation_email",
                    "is_default_branch": True,
                    "sort_order": 1
                },
                {
                    "id": "edge_2",
                    "source_node_key": "send_confirmation_email",
                    "target_node_key": "create_customer_task",
                    "is_default_branch": True,
                    "sort_order": 2
                },
                {
                    "id": "edge_3",
                    "source_node_key": "create_customer_task",
                    "target_node_key": "end_workflow",
                    "is_default_branch": True,
                    "sort_order": 3
                }
            ],
            "variables": [],
            "settings": {}
        }
    }

    class MockProvider(LLMProvider):
        async def generate_json(self, system_prompt: str, user_prompt: str):
            return mock_llm_json

    service = AIWorkflowCompilerService(llm_provider=MockProvider())
    
    with patch("app.api.endpoints.ai_workflow_compiler_service", service):
        response = client.post(
            "/api/v1/ai/workflows/generate",
            json={
                "workflow_name": "Customer Request Processing",
                "team_id": 12,
                "goal": "Process customer requests, send confirmation and create review task",
                "trigger_description": "When customer submits contact form",
                "steps": ["Receive customer data", "Send email confirmation", "Create task for employee"],
                "conditions": ["If urgent set high priority"],
                "additional_requirements": "Automated execution"
            }
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["workflow"]["method"] == "ai_confirmed"
    assert data["workflow"]["name"] == "Customer Request Processing"
    assert data["workflow"]["definition"]["trigger"]["type"] == "form-trigger"
    assert len(data["workflow"]["definition"]["nodes"]) == 4
    assert data["workflow"]["definition"]["nodes"][0]["id"] == "form-trigger"
    assert data["validation"]["is_publishable"] is True
    assert data["ai"]["attempts"] == 1

def test_generate_ai_workflow_single_prompt_endpoint():
    mock_llm_json = {
        "name": "Employee Leave Workflow",
        "description": "Process employee leave request",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Leave Request"}},
            "nodes": [
                {
                    "id": "form-trigger",
                    "type": "form-trigger",
                    "label": "Form Trigger",
                    "config": {"formName": "Leave Request"}
                },
                {
                    "id": "send_confirmation_email",
                    "type": "send-email",
                    "label": "Send Confirmation Email",
                    "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Request Confirmed"}
                },
                {
                    "id": "end_workflow",
                    "type": "terminate",
                    "label": "End Workflow",
                    "config": {"status": "completed"}
                }
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source_node_key": "form-trigger",
                    "target_node_key": "send_confirmation_email",
                    "is_default_branch": True,
                    "sort_order": 1
                },
                {
                    "id": "edge_2",
                    "source_node_key": "send_confirmation_email",
                    "target_node_key": "end_workflow",
                    "is_default_branch": True,
                    "sort_order": 2
                }
            ],
            "variables": [],
            "settings": {}
        }
    }

    class MockProvider(LLMProvider):
        async def generate_json(self, system_prompt: str, user_prompt: str):
            return mock_llm_json

    service = AIWorkflowCompilerService(llm_provider=MockProvider())
    
    with patch("app.api.endpoints.ai_workflow_compiler_service", service):
        response = client.post(
            "/api/v1/ai/workflows/generate",
            json={
                "prompt": "Create a workflow to process employee leave requests and send instant email confirmation."
            }
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["workflow"]["name"] == "Employee Leave Workflow"
    assert data["validation"]["is_publishable"] is True

def test_generate_ai_workflow_auto_repair_loop():
    invalid_json = {
        "name": "Workflow with legacy field",
        "description": "Test repair",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
            "nodes": [
                {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
                {"id": "node_1", "type": "send-email", "config": {"from": "a@a.com", "to": "b@b.com", "subject": "Hi"}},
                {"id": "end_1", "type": "terminate", "label": "End Workflow", "config": {}}
            ],
            "edges": [
                {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "branch_type": "true"},
                {"id": "e2", "source_node_key": "node_1", "target_node_key": "end_1", "is_default_branch": True}
            ]
        }
    }

    repaired_json = {
        "name": "Workflow Repaired",
        "description": "Test repair",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
            "nodes": [
                {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
                {"id": "node_1", "type": "send-email", "config": {"from": "a@a.com", "to": "b@b.com", "subject": "Hi"}},
                {"id": "end_1", "type": "terminate", "label": "End Workflow", "config": {}}
            ],
            "edges": [
                {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "is_default_branch": True},
                {"id": "e2", "source_node_key": "node_1", "target_node_key": "end_1", "is_default_branch": True}
            ]
        }
    }

    call_count = 0
    class MockRepairProvider(LLMProvider):
        async def generate_json(self, system_prompt: str, user_prompt: str):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return invalid_json
            return repaired_json

    service = AIWorkflowCompilerService(llm_provider=MockRepairProvider())
    
    with patch("app.api.endpoints.ai_workflow_compiler_service", service):
        response = client.post(
            "/api/v1/ai/workflows/generate",
            json={"prompt": "Test workflow auto repair loop execution"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["ai"]["attempts"] == 2
    assert data["validation"]["is_publishable"] is True
    assert "branch_type" not in str(data["workflow"]["definition"])

def test_generate_ai_workflow_fallback_on_unconfigured_llm():
    class FailingProvider(LLMProvider):
        async def generate_json(self, system_prompt: str, user_prompt: str):
            raise ValueError("Groq API key not set")

    service = AIWorkflowCompilerService(llm_provider=FailingProvider())
    
    with patch("app.api.endpoints.ai_workflow_compiler_service", service):
        response = client.post(
            "/api/v1/ai/workflows/generate",
            json={"prompt": "Test fallback compiler when LLM fails"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["workflow"]["method"] == "fallback"
    assert data["ai"]["provider"] == "fallback"
    assert len(data["workflow"]["definition"]["nodes"]) == 4

# ── 6. Hardening & Semantic Validation Tests ─────────────────────────

def test_validator_rejects_non_ascii_node_id():
    arabic_id_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "إرسال_بريد_تأكيدي", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Hi"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "إرسال_بريد_تأكيدي", "is_default_branch": True},
            {"id": "e2", "source_node_key": "إرسال_بريد_تأكيدي", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(arabic_id_def)
    assert res.is_publishable is False
    assert any("not ASCII-safe" in err for err in res.errors)

def test_validator_rejects_fake_emails():
    fake_email_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "example@example.com", "to": "supervisor@example.com", "subject": "Hi"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "send_email_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(fake_email_def)
    assert res.is_publishable is False
    assert any("example.com" in err for err in res.errors)

def test_validator_rejects_unsupported_expressions():
    invalid_expr_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{invalid_prefix.email}}", "subject": "Hi"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "send_email_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_expr_def)
    assert res.is_publishable is False
    assert any("must start with one of" in err for err in res.errors)

def test_auto_repair_fixes_non_ascii_id_and_fake_emails():
    invalid_json = {
        "name": "Non ASCII ID and Fake Emails",
        "description": "Test repair",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
            "nodes": [
                {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
                {"id": "إرسال_إيميل", "type": "send-email", "label": "Send Email", "config": {"from": "example@example.com", "to": "test@test.com", "subject": "Hi"}},
                {"id": "end_1", "type": "terminate", "label": "End Workflow"}
            ],
            "edges": [
                {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "إرسال_إيميل", "is_default_branch": True},
                {"id": "e2", "source_node_key": "إرسال_إيميل", "target_node_key": "end_1", "is_default_branch": True}
            ]
        }
    }

    repaired_json = {
        "name": "Repaired Workflow",
        "description": "Test repair",
        "definition": {
            "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
            "nodes": [
                {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
                {"id": "send_email_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "Hi"}},
                {"id": "end_1", "type": "terminate", "label": "End Workflow"}
            ],
            "edges": [
                {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "send_email_1", "is_default_branch": True},
                {"id": "e2", "source_node_key": "send_email_1", "target_node_key": "end_1", "is_default_branch": True}
            ]
        }
    }

    call_count = 0
    class MockRepairProvider(LLMProvider):
        async def generate_json(self, system_prompt: str, user_prompt: str):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return invalid_json
            return repaired_json

    service = AIWorkflowCompilerService(llm_provider=MockRepairProvider())
    
    with patch("app.api.endpoints.ai_workflow_compiler_service", service):
        response = client.post(
            "/api/v1/ai/workflows/generate",
            json={"prompt": "Test repair of non-ASCII IDs and fake emails"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["ai"]["attempts"] == 2
    assert data["validation"]["is_publishable"] is True
    assert data["workflow"]["definition"]["nodes"][1]["id"] == "send_email_1"
    assert "example.com" not in str(data["workflow"]["definition"])

def test_validator_rejects_orphan_nodes():
    orphan_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "node_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "hi"}},
            {"id": "orphan_node", "type": "human-task", "label": "Review", "config": {"taskName": "Review"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "node_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(orphan_def)
    assert res.is_publishable is False
    assert any("Orphan / Unreachable node" in err for err in res.errors)

def test_validator_rejects_cycles():
    cycle_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "node_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "hi"}},
            {"id": "node_2", "type": "human-task", "label": "Review", "config": {"taskName": "Review"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "node_1", "target_node_key": "node_2", "is_default_branch": True},
            {"id": "e3", "source_node_key": "node_2", "target_node_key": "node_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(cycle_def)
    assert res.is_publishable is False
    assert any("Cycle detected" in err for err in res.errors)

def test_validator_rejects_self_loops():
    loop_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger"},
            {"id": "node_1", "type": "send-email", "label": "Send Email", "config": {"from": "{{context.sender_email}}", "to": "{{context.email}}", "subject": "hi"}},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "node_1", "target_node_key": "node_1", "is_default_branch": True},
            {"id": "e3", "source_node_key": "node_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(loop_def)
    assert res.is_publishable is False
    assert any("Self-loop" in err for err in res.errors)

def test_validator_rejects_disallowed_prefixes():
    disallowed_def = {
        "name": "Workflow Name",
        "description": "Description",
        "trigger": {"type": "form-trigger", "config": {"formName": "Contact"}},
        "nodes": [
            {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {"formName": "Contact Form"}},
            {"id": "node_1", "type": "send-email", "label": "Send Email", "config": {
                "from": "{{context.sender_email}}",
                "to": "{{trigger.email}}",
                "subject": "{{variables.unknown_var}}"
            }},
            {"id": "end_1", "type": "terminate", "label": "End Workflow"}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "form-trigger", "target_node_key": "node_1", "is_default_branch": True},
            {"id": "e2", "source_node_key": "node_1", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(disallowed_def)
    assert res.is_publishable is False
    assert any("must start with one of" in err for err in res.errors)

def test_request_validation_empty_or_short_prompt():
    with pytest.raises(Exception):
        AIWorkflowRequest(prompt="123")
    with pytest.raises(Exception):
        AIWorkflowRequest(prompt="   ")
    req = AIWorkflowRequest(prompt="Valid prompt describing workflow")
    assert req.prompt == "Valid prompt describing workflow"

def test_validator_rejects_non_form_triggers():
    invalid_def = {
        "trigger": {"type": "manual-trigger", "config": {}},
        "nodes": [
            {"id": "manual-trigger", "type": "manual-trigger", "label": "Manual Trigger", "config": {}},
            {"id": "end_1", "type": "termination-node", "label": "End Workflow", "config": {}}
        ],
        "edges": [
            {"id": "e1", "source_node_key": "manual-trigger", "target_node_key": "end_1", "is_default_branch": True}
        ]
    }
    res = WorkflowValidator.validate_local(invalid_def)
    assert res.is_publishable is False
    assert any("Only 'form-trigger' is allowed" in err for err in res.errors)
