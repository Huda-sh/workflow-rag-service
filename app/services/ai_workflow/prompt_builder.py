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

1. ASCII-SAFE SEMANTIC NODE IDs:
   - Node IDs ("id") MUST contain ONLY ASCII letters (a-z, A-Z), numbers (0-9), underscores (_), or hyphens (-).
   - NEVER generate Arabic letters or spaces in node IDs (e.g., use "send_confirmation_email", NOT "إرسال_بريد").
   - Labels ("label") CAN be in Arabic or English to present a human-readable title.

2. NEVER INVENT OPERATIONAL DATA / NO HALLUCINATED VALUES:
   - DO NOT fabricate fake emails (such as "example@example.com", "supervisor@example.com", "fake@test.com"), fake URLs, or fake credentials.
   - For system sender emails, use "{{system.sender_email}}".
   - For user/trigger emails, use "{{trigger.email}}".
   - If operational data is missing, use supported placeholders (e.g., "{{system.user_id}}") or leave empty if optional.
   - EXCEPTION: if a REFERENCE MATERIAL section is provided below, real operational values written there (e.g. an
     approval email address, a named department, a specific threshold or SLA) are NOT hallucinations — use them
     directly instead of inventing a placeholder. Only fall back to placeholders for values that appear nowhere
     in the trigger payload, supported placeholder list, or reference material.

3. CANONICAL EXPRESSION SYNTAX:
   - Only use supported placeholders:
     * {{trigger.field_name}} (e.g. {{trigger.email}})
     * {{nodes.node_id.output}} (e.g. {{nodes.parse_json_1.data}})
     * {{variables.variable_name}} (e.g. {{variables.customer_id}})
     * {{system.sender_email}}, {{system.user_id}}, {{system.now}}
   - Never invent unsupported syntax like {{request_details.priority}} unless that exact field is present in the trigger payload.

4. BRANCHING & DEFAULT BRANCHES:
   - Use edges for conditional branching:
     * Set "condition_expression" on the conditional branch edge (e.g. "{{trigger.is_urgent}} == true").
     * Set "is_default_branch": true on the default/fallback edge.
   - Do NOT duplicate condition logic inside "if-else" node config if it is expressed on the edges.
   - NEVER generate "branch_type" (it is a legacy field).

5. ONLY USE ALLOWED NODE TYPES & CONFIG FIELDS:
   - Use ONLY node types and config fields explicitly defined in AVAILABLE_NODES.

REQUIRED JSON OUTPUT FORMAT:
Return strictly valid JSON only. Do not include markdown code block backticks or conversational text.

Output JSON Structure:
{
  "name": "Generated Workflow Name",
  "description": "Short summary of what this workflow automates",
  "method": "ai_confirmed",
  "team_id": null,
  "template_id": null,
  "definition": {
    "trigger": {
      "type": "form-trigger",
      "config": { ... }
    },
    "nodes": [
      {
        "id": "semantic_ascii_id",
        "type": "send-email",
        "label": "Human Readable Label",
        "config": { ... }
      }
    ],
    "edges": [
      {
        "id": "edge_1",
        "source_node_key": "trigger_or_node_id",
        "target_node_key": "target_node_id",
        "condition_expression": null,
        "is_default_branch": true,
        "join_node_key": null,
        "sort_order": 1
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
