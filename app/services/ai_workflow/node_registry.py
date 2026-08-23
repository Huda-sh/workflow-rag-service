"""
Canonical Node Registry for AI Workflow Compiler.
Defines supported trigger and node types, their categories, descriptions, runtime capabilities, and allowed config fields.
"""

import json
from typing import Dict, Any

WORKFLOW_NODES: Dict[str, Dict[str, Any]] = {
    # ── TRIGGERS ─────────────────────────────────────────────────────────────
    "manual-trigger": {
        "category": "trigger",
        "description": "Start workflow manually",
        "supports_branching": False,
        "config": {
            "variables": {"type": "json", "required": False, "description": "Test variables JSON string or object"}
        }
    },
    "webhook-trigger": {
        "category": "trigger",
        "description": "Receive HTTP POST requests",
        "supports_branching": False,
        "config": {
            "webhookUrl": {"type": "text", "required": False, "description": "Auto-generated webhook URL"},
            "payloadFields": {"type": "tags", "required": False, "description": "List of required payload fields"},
            "rateLimit": {"type": "number", "required": False, "default": 60, "description": "Requests per minute limit"}
        }
    },
    "form-trigger": {
        "category": "trigger",
        "description": "Start workflow from a form submission",
        "supports_branching": False,
        "config": {
            "formName": {"type": "text", "required": True, "description": "Form identifier or title"},
            "description": {"type": "textarea", "required": False, "description": "Form description"},
            "accessLevel": {"type": "select", "required": False, "options": ["public", "tenant", "token"], "default": "public"},
            "captcha": {"type": "boolean", "required": False, "default": False}
        }
    },
    "schedule-trigger": {
        "category": "trigger",
        "description": "Run workflow on a schedule",
        "supports_branching": False,
        "config": {
            "scheduleType": {"type": "select", "required": True, "options": ["interval", "cron"]},
            "interval": {"type": "text", "required": True, "description": "Interval or cron string (e.g., */5 * * * *)"},
            "timezone": {"type": "text", "required": False, "default": "UTC"}
        }
    },
    "app-event-trigger": {
        "category": "trigger",
        "description": "Trigger from external app event",
        "supports_branching": False,
        "config": {
            "application": {"type": "select", "required": True, "options": ["gmail", "hubspot", "clickup"]},
            "eventType": {"type": "text", "required": True, "description": "Event type name (e.g., New Email)"},
            "filters": {"type": "json", "required": False}
        }
    },

    # ── ACTIONS ──────────────────────────────────────────────────────────────
    "http-request": {
        "category": "action",
        "description": "Make an HTTP request",
        "supports_branching": False,
        "config": {
            "method": {"type": "select", "required": True, "options": ["GET", "POST", "PUT", "PATCH", "DELETE"]},
            "url": {"type": "text", "required": True, "description": "Request URL endpoint"},
            "headers": {"type": "json", "required": False},
            "body": {"type": "json", "required": False},
            "auth": {"type": "select", "required": False, "options": ["none", "apikey", "basic", "bearer"], "default": "none"},
            "timeout": {"type": "number", "required": False, "default": 30000}
        }
    },
    "send-email": {
        "category": "action",
        "description": "Send an email notification",
        "supports_branching": False,
        "config": {
            "from": {"type": "email", "required": True, "description": "Sender email address"},
            "to": {"type": "email", "required": True, "description": "Recipient email address"},
            "cc": {"type": "email", "required": False},
            "subject": {"type": "text", "required": True, "description": "Email subject line"},
            "body": {"type": "textarea", "required": False, "description": "Email body content"},
            "isHtml": {"type": "boolean", "required": False, "default": False}
        }
    },
    "external-service": {
        "category": "action",
        "description": "Call an external service integration",
        "supports_branching": False,
        "config": {
            "service": {"type": "select", "required": True, "options": ["hubspot", "clickup", "custom"]},
            "action": {"type": "text", "required": True, "description": "Action name"},
            "config": {"type": "json", "required": False}
        }
    },

    # ── CONTROL FLOW ─────────────────────────────────────────────────────────
    "if-else": {
        "category": "control",
        "description": "Conditional branching based on logic expression",
        "supports_branching": True,
        "config": {
            "conditions": {"type": "json", "required": False, "description": "JSON list of condition rules (optional if expressed via edges)"}
        }
    },
    "switch": {
        "category": "control",
        "description": "Multi-path router based on expression cases",
        "supports_branching": True,
        "config": {
            "expression": {"type": "text", "required": True},
            "cases": {"type": "json", "required": False},
            "hasDefault": {"type": "boolean", "required": False, "default": True}
        }
    },
    "parallel-split": {
        "category": "control",
        "description": "Execute multiple downstream branches in parallel",
        "supports_branching": True,
        "config": {
            "branches": {"type": "number", "required": False, "default": 2},
            "timeout": {"type": "number", "required": False, "default": 300}
        }
    },
    "parallel-join": {
        "category": "control",
        "description": "Wait for all parallel branches to complete",
        "supports_branching": False,
        "config": {
            "timeout": {"type": "number", "required": False, "default": 300},
            "allMustSucceed": {"type": "boolean", "required": False, "default": False}
        }
    },
    "wait": {
        "category": "control",
        "description": "Pause execution for a duration or until a specified time",
        "supports_branching": False,
        "config": {
            "waitType": {"type": "select", "required": True, "options": ["duration", "datetime", "cron"]},
            "value": {"type": "text", "required": True, "description": "e.g. 30s or ISO datetime"}
        }
    },
    "loop": {
        "category": "control",
        "description": "Iterate over an array or fixed count",
        "supports_branching": False,
        "config": {
            "loopType": {"type": "select", "required": True, "options": ["foreach", "count", "while"]},
            "source": {"type": "text", "required": True},
            "accumulator": {"type": "text", "required": False}
        }
    },
    "terminate": {
        "category": "control",
        "description": "End workflow execution",
        "supports_branching": False,
        "config": {
            "status": {"type": "select", "required": False, "options": ["completed", "failed", "cancelled"], "default": "completed"},
            "reason": {"type": "text", "required": False, "description": "Termination message or reason"}
        }
    },

    # ── DATA ─────────────────────────────────────────────────────────────────
    "set-variables": {
        "category": "data",
        "description": "Set workflow variables",
        "supports_branching": False,
        "config": {
            "assignments": {"type": "json", "required": True, "description": "JSON object mapping var names to values"}
        }
    },
    "parse-json": {
        "category": "data",
        "description": "Parse JSON string",
        "supports_branching": False,
        "config": {
            "source": {"type": "text", "required": True},
            "output": {"type": "text", "required": True},
            "paths": {"type": "json", "required": False}
        }
    },
    "format-date": {
        "category": "data",
        "description": "Format and convert dates",
        "supports_branching": False,
        "config": {
            "source": {"type": "text", "required": True},
            "format": {"type": "select", "required": True, "options": ["iso", "human", "unix", "custom"]},
            "timezone": {"type": "text", "required": False, "default": "UTC"},
            "output": {"type": "text", "required": True}
        }
    },
    "filter": {
        "category": "data",
        "description": "Filter array data",
        "supports_branching": False,
        "config": {
            "inputArray": {"type": "text", "required": True},
            "condition": {"type": "text", "required": True},
            "output": {"type": "text", "required": True}
        }
    },

    # ── INTEGRATIONS ─────────────────────────────────────────────────────────
    "gmail-send": {
        "category": "integration",
        "description": "Send email via Gmail integration",
        "supports_branching": False,
        "config": {
            "to": {"type": "email", "required": True},
            "cc": {"type": "email", "required": False},
            "subject": {"type": "text", "required": True},
            "body": {"type": "textarea", "required": False}
        }
    },
    "hubspot-contact": {
        "category": "integration",
        "description": "Create or update HubSpot contact",
        "supports_branching": False,
        "config": {
            "email": {"type": "email", "required": True},
            "firstname": {"type": "text", "required": False},
            "lastname": {"type": "text", "required": False},
            "company": {"type": "text", "required": False}
        }
    },
    "hubspot-deal": {
        "category": "integration",
        "description": "Create or update HubSpot deal",
        "supports_branching": False,
        "config": {
            "dealName": {"type": "text", "required": True},
            "dealStage": {"type": "text", "required": False},
            "amount": {"type": "number", "required": False},
            "contactId": {"type": "text", "required": False}
        }
    },
    "clickup-task": {
        "category": "integration",
        "description": "Create ClickUp task",
        "supports_branching": False,
        "config": {
            "name": {"type": "text", "required": True},
            "description": {"type": "textarea", "required": False},
            "priority": {"type": "select", "required": False, "options": ["low", "normal", "high", "urgent"]},
            "assignees": {"type": "tags", "required": False}
        }
    },
    "google-drive": {
        "category": "integration",
        "description": "Create or update Drive files",
        "supports_branching": False,
        "config": {
            "operation": {"type": "select", "required": True, "options": ["doc", "sheet", "upload"]},
            "folderId": {"type": "text", "required": False},
            "fileName": {"type": "text", "required": False}
        }
    },
    "google-sheets": {
        "category": "integration",
        "description": "Read or write Google Sheets",
        "supports_branching": False,
        "config": {
            "spreadsheetId": {"type": "text", "required": True},
            "range": {"type": "text", "required": True},
            "operation": {"type": "select", "required": True, "options": ["read", "append", "update", "clear"]}
        }
    },

    # ── AI AGENTS ────────────────────────────────────────────────────────────
    "ai-router": {
        "category": "ai",
        "description": "AI-powered dynamic routing",
        "supports_branching": True,
        "config": {
            "routes": {"type": "json", "required": True},
            "kbDocs": {"type": "tags", "required": False},
            "contextVars": {"type": "tags", "required": False}
        }
    },
    "ai-classifier": {
        "category": "ai",
        "description": "Classify data using AI model across defined classification dimensions",
        "supports_branching": False,
        "config": {
            "dimensions": {"type": "json", "required": True, "description": "List of classification dimensions with name and options"},
            "kbDocs": {"type": "tags", "required": False, "description": "Knowledge base document IDs"},
            "contextVars": {"type": "tags", "required": False, "description": "Context variable mapping"}
        }
    },
    "ai-summarizer": {
        "category": "ai",
        "description": "Summarize text or document content",
        "supports_branching": False,
        "config": {
            "format": {"type": "select", "required": False, "options": ["brief", "detailed", "bullets", "executive"]},
            "focusArea": {"type": "text", "required": False},
            "wordLimit": {"type": "number", "required": False}
        }
    },
    "ai-custom": {
        "category": "ai",
        "description": "Custom AI agent with system prompt and output schema",
        "supports_branching": False,
        "config": {
            "systemPrompt": {"type": "textarea", "required": True},
            "outputSchema": {"type": "json", "required": False},
            "kbDocs": {"type": "tags", "required": False}
        }
    },
    "ai-extractor": {
        "category": "ai",
        "description": "Extract structured data using AI",
        "supports_branching": False,
        "config": {
            "extractionSchema": {"type": "json", "required": True},
            "kbDocs": {"type": "tags", "required": False}
        }
    },
    "ai-sentiment": {
        "category": "ai",
        "description": "Analyze text sentiment",
        "supports_branching": False,
        "config": {
            "sourceText": {"type": "text", "required": True},
            "kbDocs": {"type": "tags", "required": False}
        }
    },
    "ai-generator": {
        "category": "ai",
        "description": "Generate content with AI using content type, tone, and placeholder template",
        "supports_branching": False,
        "config": {
            "contentType": {"type": "select", "required": True, "options": ["email", "proposal", "report", "social"]},
            "tone": {"type": "select", "required": True, "options": ["professional", "friendly", "urgent"]},
            "template": {"type": "textarea", "required": True, "description": "Rich text template with placeholders"},
            "kbDocs": {"type": "tags", "required": False, "description": "Knowledge base document IDs"},
            "contextVars": {"type": "tags", "required": False, "description": "Context variable mapping"}
        }
    },

    # ── HUMAN TASKS ──────────────────────────────────────────────────────────
    "human-task": {
        "category": "human",
        "description": "Assign task to a human for review or approval",
        "supports_branching": False,
        "config": {
            "taskName": {"type": "text", "required": True},
            "taskType": {"type": "select", "required": False, "options": ["review", "approval", "data"]},
            "description": {"type": "textarea", "required": False},
            "outcomes": {"type": "tags", "required": True, "description": "List of possible task outcome strings"},
            "assignee": {"type": "text", "required": False},
            "slaDuration": {"type": "number", "required": False, "description": "SLA duration in hours"},
            "enableReminders": {"type": "boolean", "required": False, "default": True}
        }
    },

    # ── DYNAMIC FLOW ─────────────────────────────────────────────────────────
    "dynamic-flow": {
        "category": "dynamic",
        "description": "Runtime dynamic sub-flow creation",
        "supports_branching": False,
        "config": {
            "message": {"type": "textarea", "required": False, "default": "Manager must design a custom sub-flow"},
            "aiSuggestion": {"type": "boolean", "required": False, "default": True}
        }
    }
}

def get_allowed_node_types() -> set:
    """Returns set of all valid trigger and node type strings."""
    return set(WORKFLOW_NODES.keys())

def get_node_config_schema(node_type: str) -> Dict[str, Any]:
    """Returns config fields dict for a given node type."""
    node_info = WORKFLOW_NODES.get(node_type)
    return node_info.get("config", {}) if node_info else {}

def is_branching_node(node_type: str) -> bool:
    """Returns True if node type originates conditional branches."""
    node_info = WORKFLOW_NODES.get(node_type)
    return node_info.get("supports_branching", False) if node_info else False

def get_compact_node_registry_json() -> str:
    """Returns compact JSON string of workflow nodes to optimize LLM prompt payload size."""
    compact = {}
    for n_type, n_info in WORKFLOW_NODES.items():
        compact[n_type] = {
            "category": n_info.get("category"),
            "description": n_info.get("description"),
            "config": {k: v.get("type") for k, v in n_info.get("config", {}).items()}
        }
    return json.dumps(compact, separators=(',', ':'), ensure_ascii=False)

