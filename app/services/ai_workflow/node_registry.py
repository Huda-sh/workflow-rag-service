"""
Canonical Node Registry for AI Workflow Compiler.
Defines supported trigger and node types, their categories, descriptions, runtime capabilities, and allowed config fields.
Supports frontend node types and backend aliases with form-trigger as the sole workflow trigger.
"""

import json
from typing import Dict, Any

WORKFLOW_NODES: Dict[str, Dict[str, Any]] = {
    # ── TRIGGERS ─────────────────────────────────────────────────────────────
    "form-trigger": {
        "category": "trigger",
        "description": "Start from form submission",
        "supports_branching": False,
        "config": {
            "formName": {"type": "text", "required": False, "description": "Form Name"},
            "description": {"type": "textarea", "required": False, "description": "Description"},
            "publicUrl": {"type": "readonly", "required": False, "description": "Public URL"},
            "formFields": {"type": "json", "required": False, "description": "Form Fields JSON"},
            "accessLevel": {"type": "select", "required": False, "description": "Access Level"},
            "customerContextEnabled": {"type": "toggle", "required": False, "description": "Link to Customer"},
            "customerContextField": {"type": "field_reference", "required": False, "description": "Customer Linking Field"}
        }
    },
    "dynamic-entry": {
        "category": "trigger",
        "description": "Sub-flow entry point — receives parent context",
        "supports_branching": False,
        "config": {}
    },

    # ── LOGIC / CONTROL ──────────────────────────────────────────────────────
    "if-node": {
        "category": "logic",
        "description": "Conditional branching",
        "supports_branching": True,
        "config": {
            "conditionExpression": {"type": "text", "required": False, "description": "Condition Expression"}
        }
    },
    "if-else": {
        "category": "logic",
        "description": "Conditional branching based on logic expression",
        "supports_branching": True,
        "config": {
            "conditions": {"type": "json", "required": False, "description": "JSON list of condition rules"}
        }
    },
    "and-node": {
        "category": "logic",
        "description": "Split execution into multiple parallel branches",
        "supports_branching": True,
        "config": {
            "branches": {"type": "branches", "required": False, "description": "Branches count or configuration"}
        }
    },
    "parallel-split": {
        "category": "logic",
        "description": "Execute multiple downstream branches in parallel",
        "supports_branching": True,
        "config": {
            "branches": {"type": "number", "required": False, "default": 2}
        }
    },
    "merge": {
        "category": "logic",
        "description": "Synchronize incoming branches (parallel or conditional)",
        "supports_branching": False,
        "config": {
            "mergeMode": {"type": "select", "required": False, "description": "Merge Mode"},
            "branchCount": {"type": "number", "required": False, "description": "Number of Incoming Branches"},
            "outputVariables": {"type": "tags", "required": False, "description": "Output Variables"}
        }
    },
    "parallel-join": {
        "category": "logic",
        "description": "Wait for all parallel branches to complete",
        "supports_branching": False,
        "config": {}
    },
    "switch": {
        "category": "logic",
        "description": "Multi-path routing based on a value",
        "supports_branching": True,
        "config": {
            "variable": {"type": "text", "required": False, "description": "Variable"},
            "options": {"type": "tags", "required": False, "description": "Options"}
        }
    },
    "parse-json": {
        "category": "logic",
        "description": "Parse a stringified JSON context variable into an object",
        "supports_branching": False,
        "config": {
            "inputVariable": {"type": "text", "required": False, "description": "Input Variable"},
            "outputVariable": {"type": "text", "required": False, "description": "Output Variable Name"}
        }
    },
    "termination-node": {
        "category": "logic",
        "description": "Marks the end of a workflow branch. All branches must terminate for the workflow instance to complete.",
        "supports_branching": False,
        "config": {
            "status": {"type": "select", "required": False, "description": "Termination status"}
        }
    },
    "terminate": {
        "category": "logic",
        "description": "End workflow execution",
        "supports_branching": False,
        "config": {
            "status": {"type": "select", "required": False, "description": "Termination status"}
        }
    },

    # ── AI AGENTS ────────────────────────────────────────────────────────────
    "ai-generator": {
        "category": "ai",
        "description": "Generate content with AI",
        "supports_branching": False,
        "config": {
            "tone": {"type": "text", "required": False, "description": "Tone"},
            "prompt": {"type": "textarea", "required": False, "description": "Prompt"},
            "outputVariable": {"type": "text", "required": False, "description": "Output Variable Name"}
        }
    },
    "ai-classifier": {
        "category": "ai",
        "description": "Classify text into one of several categories with AI",
        "supports_branching": False,
        "config": {
            "dimensions": {"type": "json", "required": False, "description": "Classification dimensions"},
            "kbDocs": {"type": "tags", "required": False, "description": "Knowledge base documents"},
            "contextVars": {"type": "tags", "required": False, "description": "Context variables"},
            "outputVariable": {"type": "text", "required": False, "description": "Output Variable Name"}
        }
    },
    "ai-custom": {
        "category": "ai",
        "description": "Custom AI agent",
        "supports_branching": False,
        "config": {
            "systemPrompt": {"type": "textarea", "required": False}
        }
    },

    # ── FLOWS ────────────────────────────────────────────────────────────────
    "sub-workflow": {
        "category": "flows",
        "description": "Execute another workflow as a step",
        "supports_branching": False,
        "config": {
            "workflowId": {"type": "text", "required": False, "description": "Workflow ID"},
            "inputMapping": {"type": "json", "required": False, "description": "Input Mapping (JSON)"},
            "outputVariable": {"type": "text", "required": False, "description": "Output Variable"}
        }
    },
    "dynamic-flow": {
        "category": "flows",
        "description": "Runtime sub-flow creation",
        "supports_branching": False,
        "config": {
            "message": {"type": "textarea", "required": False, "description": "Manager Message"},
            "aiSuggestion": {"type": "toggle", "required": False, "description": "Enable AI Suggestion"},
            "outputVariable": {"type": "text", "required": False, "description": "Output Variable"}
        }
    },

    # ── ACTIONS & INTEGRATIONS ───────────────────────────────────────────────
    "send-email": {
        "category": "action",
        "description": "Send an email via the connected Gmail workspace",
        "supports_branching": False,
        "config": {
            "from": {"type": "text", "required": False, "description": "From"},
            "to": {"type": "text", "required": False, "description": "To"},
            "cc": {"type": "text", "required": False, "description": "CC"},
            "bcc": {"type": "text", "required": False, "description": "BCC"},
            "subject": {"type": "text", "required": False, "description": "Subject"},
            "bodyType": {"type": "select", "required": False, "description": "Body Type"},
            "body": {"type": "textarea", "required": False, "description": "Body"}
        }
    },
    "http-request": {
        "category": "action",
        "description": "Make an HTTP request",
        "supports_branching": False,
        "config": {
            "url": {"type": "text", "required": False},
            "method": {"type": "select", "required": False}
        }
    },
    "hubspot-create-contact": {
        "category": "action",
        "description": "Create a contact in the connected HubSpot account",
        "supports_branching": False,
        "config": {
            "firstName": {"type": "text", "required": False, "description": "First Name"},
            "lastName": {"type": "text", "required": False, "description": "Last Name"},
            "email": {"type": "text", "required": False, "description": "Email"},
            "phone": {"type": "text", "required": False, "description": "Phone"}
        }
    },
    "hubspot-contact": {
        "category": "action",
        "description": "Create or update HubSpot contact",
        "supports_branching": False,
        "config": {
            "email": {"type": "email", "required": False}
        }
    },
    "hubspot-create-deal": {
        "category": "action",
        "description": "Create a deal in the connected HubSpot account",
        "supports_branching": False,
        "config": {
            "dealName": {"type": "text", "required": False, "description": "Deal Name"},
            "dealStage": {"type": "text", "required": False, "description": "Deal Stage ID"},
            "pipeline": {"type": "text", "required": False, "description": "Pipeline ID"},
            "amount": {"type": "text", "required": False, "description": "Amount"},
            "closeDate": {"type": "text", "required": False, "description": "Close Date"},
            "ownerId": {"type": "text", "required": False, "description": "Owner ID"},
            "contactId": {"type": "text", "required": False, "description": "Associate Contact ID"}
        }
    },
    "hubspot-deal": {
        "category": "action",
        "description": "Create or update HubSpot deal",
        "supports_branching": False,
        "config": {}
    },
    "clickup-create-task": {
        "category": "action",
        "description": "Create a task in a ClickUp list",
        "supports_branching": False,
        "config": {
            "workspaceId": {"type": "text", "required": False, "description": "ClickUp Workspace"},
            "listId": {"type": "text", "required": False, "description": "ClickUp List"},
            "name": {"type": "text", "required": False, "description": "Task Name"},
            "markdownContent": {"type": "textarea", "required": False, "description": "Content (Markdown)"}
        }
    },
    "clickup-task": {
        "category": "action",
        "description": "Create ClickUp task",
        "supports_branching": False,
        "config": {}
    },
    "task-node": {
        "category": "action",
        "description": "Assign a task to a team member for review or approval",
        "supports_branching": False,
        "config": {
            "title": {"type": "text", "required": False, "description": "Title"},
            "description": {"type": "textarea", "required": False, "description": "Description"},
            "assignTo": {"type": "text", "required": False, "description": "Assign To"},
            "inputFields": {"type": "json", "required": False, "description": "Input Fields"},
            "dueWithin": {"type": "number", "required": False, "description": "Due Within (hours)"}
        }
    },
    "human-task": {
        "category": "action",
        "description": "Assign task to a human for review or approval",
        "supports_branching": False,
        "config": {
            "taskName": {"type": "text", "required": False, "description": "Task Name"}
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
