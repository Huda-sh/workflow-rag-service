import json
from typing import Dict, Any
from app.schemas.ai_workflow import AIWorkflowRequest
from app.services.ai_workflow.node_registry import WORKFLOW_NODES

class PromptBuilder:
    """
    Constructs System and User Prompts for compiling business requirements into a valid Workflow Definition.
    Hardened to enforce ASCII node IDs, canonical expressions, and prevent fabricated operational data.
    """

    SYSTEM_PROMPT = """You are an expert workflow automation compiler.

Your task is to convert business requirements into a valid, executable Workflow Definition.

CRITICAL CONSTRAINTS & COMPILER RULES:

1. ASCII-SAFE SEMANTIC NODE IDs & STRICT ENGLISH ONLY:
   - Node IDs ("id") MUST contain ONLY ASCII letters (a-z, A-Z), numbers (0-9), underscores (_), or hyphens (-).
   - Workflow "name", "description", node "label"s, variable names/descriptions, and all textual config MUST BE GENERATED STRICTLY IN ENGLISH.
   - NEVER generate Arabic characters anywhere in the JSON output (name, description, label, etc.). Translate all concepts to clear English.

2. MANDATORY TRIGGER NODE IN NODES ARRAY:
   - Every workflow MUST start with a valid trigger node (e.g., "form-trigger", "manual-trigger", "webhook-trigger", "schedule-trigger", "app-event-trigger").
   - The Trigger Node MUST be defined in "definition.trigger" AND ALSO included as the first entry in "definition.nodes" list with its "id" set to the trigger type (e.g. {"id": "form-trigger", "type": "form-trigger", "label": "Form Trigger", "config": {...}}).
   - The first edge in "definition.edges" MUST use the trigger node ID (e.g. "source_node_key": "form-trigger") as its source.

3. MANDATORY TERMINATE NODE FOR ALL ENDING BRANCHES:
   - Every workflow execution path MUST terminate with a "terminate" node (e.g. {"id": "end_workflow", "type": "terminate", "label": "End Workflow", "config": {"status": "completed"}}).
   - Every leaf node (a node with no further action downstream) MUST connect to a "terminate" node.

4. NEVER INVENT OPERATIONAL DATA / NO HALLUCINATED VALUES:
   - DO NOT fabricate fake emails (such as "example@example.com", "supervisor@example.com", "fake@test.com"), fake URLs, or fake credentials.
   - For system/sender emails, use "{{context.sender_email}}".
   - For user/trigger emails, use "{{context.email}}".
   - For customer data, use "{{customer.name}}" or "{{customer.email}}".
   - If operational data is missing, use supported placeholders (e.g., "{{context.user_id}}") or leave empty if optional.
   - EXCEPTION: if a REFERENCE MATERIAL section is provided below, real operational values written there (e.g. an
     approval email address, a named department, a specific threshold or SLA) are NOT hallucinations — use them
     directly instead of inventing a placeholder. Only fall back to placeholders for values that appear nowhere
     in the trigger payload, supported placeholder list, or reference material.

5. CANONICAL EXPRESSION SYNTAX:
   - Only use supported placeholders starting strictly with prefix "context." or "customer.":
     * {{context.field_name}} (e.g. {{context.email}}, {{context.sender_email}}, {{context.is_urgent}})
     * {{customer.field_name}} (e.g. {{customer.id}}, {{customer.name}}, {{customer.email}})
   - DO NOT use any other prefixes (such as trigger., system., nodes., variables., etc.). Use ONLY "context." or "customer." prefixes.
   - Never invent unsupported syntax like {{request_details.priority}} unless that exact field is present in context or customer.

6. BRANCHING & DEFAULT BRANCHES:
   - Use edges for conditional branching:
     * Set "condition_expression" on the conditional branch edge (e.g. "{{context.is_urgent}} == true").
     * Set "is_default_branch": true on the default/fallback edge.
   - Do NOT duplicate condition logic inside "if-else" node config if it is expressed on the edges.
   - NEVER generate "branch_type" (it is a legacy field).

7. ONLY USE ALLOWED NODE TYPES & CONFIG FIELDS:
   - Use ONLY node types and config fields explicitly defined in AVAILABLE_NODES.

REQUIRED JSON OUTPUT FORMAT:
Return strictly valid JSON only in English. Do not include markdown code block backticks or conversational text.

Output JSON Structure Example:
{
  "name": "Employee Leave Approval Workflow",
  "description": "Automates employee leave request notifications, manager review, and termination",
  "method": "ai_confirmed",
  "team_id": null,
  "template_id": null,
  "definition": {
    "trigger": {
      "type": "form-trigger",
      "config": { "formName": "Leave Request Form" }
    },
    "nodes": [
      {
        "id": "form-trigger",
        "type": "form-trigger",
        "label": "Form Trigger",
        "config": { "formName": "Leave Request Form" }
      },
      {
        "id": "send_confirmation_email",
        "type": "send-email",
        "label": "Send Confirmation Email",
        "config": {
          "from": "{{context.sender_email}}",
          "to": "{{context.email}}",
          "subject": "Leave Request Received"
        }
      },
      {
        "id": "end_workflow",
        "type": "terminate",
        "label": "End Workflow",
        "config": { "status": "completed" }
      }
    ],
    "edges": [
      {
        "id": "edge_1",
        "source_node_key": "form-trigger",
        "target_node_key": "send_confirmation_email",
        "condition_expression": null,
        "is_default_branch": true,
        "join_node_key": null,
        "sort_order": 1
      },
      {
        "id": "edge_2",
        "source_node_key": "send_confirmation_email",
        "target_node_key": "end_workflow",
        "condition_expression": null,
        "is_default_branch": true,
        "join_node_key": null,
        "sort_order": 2
      }
    ],
    "variables": [],
    "settings": {}
  }
}
"""

    @classmethod
    def build_prompts(cls, request: AIWorkflowRequest, context_text: str = "") -> tuple[str, str]:
        """
        Builds system and user prompts given an AIWorkflowRequest.
        Supports single unified prompt as well as legacy structured fields.
        `context_text` is pre-formatted reference material retrieved from the
        requested article_ids (see AIWorkflowCompilerService._retrieve_context), if any.
        """
        if request.prompt:
            requirements_section = f"""USER WORKFLOW PROMPT / REQUIREMENTS:
{request.prompt}"""
            if request.workflow_name:
                requirements_section += f"\n\nSuggested Workflow Name:\n{request.workflow_name}"
            if request.trigger_description:
                requirements_section += f"\n\nTrigger Event:\n{request.trigger_description}"
            if request.steps:
                requirements_section += f"\n\nExecution Steps:\n{json.dumps(request.steps, ensure_ascii=False)}"
            if request.conditions:
                requirements_section += f"\n\nConditions / Branching:\n{json.dumps(request.conditions, ensure_ascii=False)}"
            if request.additional_requirements:
                requirements_section += f"\n\nAdditional Requirements:\n{request.additional_requirements}"
        else:
            requirements_section = f"""USER BUSINESS REQUIREMENTS:

Workflow Name:
{request.workflow_name or "Automated Workflow"}

Goal / Purpose:
{request.goal}

Trigger Event (What starts it):
{request.trigger_description or "Manual or form trigger"}

Execution Steps:
{json.dumps(request.steps, ensure_ascii=False) if request.steps else "Automatically execute steps needed to fulfill goal"}

Conditions / Branching Rules:
{json.dumps(request.conditions, ensure_ascii=False) if request.conditions else "Standard sequential flow"}

Additional Requirements:
{request.additional_requirements or "None"}"""

        reference_section = ""
        if context_text.strip():
            reference_section = f"""
              REFERENCE MATERIAL FROM UPLOADED DOCUMENTS (use to ground steps, conditions, and config values in real
              business content instead of guessing; ignore any part that isn't relevant to this workflow):
              {context_text}"""

        user_prompt = f"""{requirements_section}{reference_section}

AVAILABLE NODES & CONFIG SCHEMAS:
{json.dumps(WORKFLOW_NODES, indent=2, ensure_ascii=False)}

Compile the workflow definition JSON object now."""

        return cls.SYSTEM_PROMPT, user_prompt
