import json
from typing import Dict, Any
from app.schemas.ai_workflow import AIWorkflowRequest
from app.services.ai_workflow.node_registry import WORKFLOW_NODES, get_compact_node_registry_json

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
   - The Trigger Node MUST be defined in "definition.trigger" AND ALSO included as the first entry in "definition.nodes" list with its "id" set to the trigger type.

3. MANDATORY TERMINATE NODE FOR ALL ENDING BRANCHES:
   - Every workflow execution path MUST terminate with a "terminate" node.

4. SUPPORTED AI AGENT NODES:
   - You can use "ai-classifier" (for multi-dimensional classification with "dimensions" array) and "ai-generator" (for styled content generation with "contentType", "tone", "template").

5. NEVER INVENT OPERATIONAL DATA / NO HALLUCINATED VALUES:
   - NEVER generate fake domains like "example.com", "test.com", "fake.com" in any email or assignee field. Use role titles like "vp_hr", "support_manager", or placeholders like {{context.sender_email}}, {{context.email}}.

6. CANONICAL EXPRESSION SYNTAX:
   - EVERY variable inside double curly braces MUST start strictly with "context." or "customer." prefix (e.g. {{context.formattedStartDate}}, NOT {{formattedStartDate}}).
   - NEVER generate "branch_type" in edges (use condition_expression and is_default_branch).

7. ONLY USE ALLOWED NODE TYPES:
   - Use ONLY node types present in AVAILABLE_NODES.

REQUIRED JSON OUTPUT FORMAT:
Return strictly valid JSON only in English. Do not include markdown code block backticks or conversational text.

Output JSON Structure Example:
{
  "name": "Employee Onboarding Workflow",
  "description": "Automates employee onboarding and access provisioning",
  "method": "ai_confirmed",
  "template_id": null,
  "definition": {
    "trigger": {
      "type": "form-trigger",
      "config": { "formName": "New Employee Form" }
    },
    "nodes": [
      {
        "id": "form-trigger",
        "type": "form-trigger",
        "label": "Form Trigger",
        "config": { "formName": "New Employee Form" }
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
        "target_node_key": "end_workflow",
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
        `context_text` is pre-formatted reference material retrieved for request.tenant_id
        (see AIWorkflowCompilerService._retrieve_context), if any.
        """
        requirements_section = f"""USER WORKFLOW PROMPT / REQUIREMENTS:
{request.prompt}"""
<<<<<<< HEAD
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
{getattr(request, "goal", None) or request.prompt or "Automated Workflow"}

Trigger Event (What starts it):
{request.trigger_description or "Manual or form trigger"}

Execution Steps:
{json.dumps(request.steps, ensure_ascii=False) if request.steps else "Automatically execute steps needed to fulfill goal"}

Conditions / Branching Rules:
{json.dumps(request.conditions, ensure_ascii=False) if request.conditions else "Standard sequential flow"}

Additional Requirements:
{request.additional_requirements or "None"}"""
=======
        if request.workflow_name:
            requirements_section += f"\n\nSuggested Workflow Name:\n{request.workflow_name}"
>>>>>>> 1968af1c7da655c140984a4493392bfbb3a34aa4

        reference_section = ""
        if context_text.strip():
            reference_section = f"""
              REFERENCE MATERIAL FROM UPLOADED DOCUMENTS (use to ground steps, conditions, and config values in real
              business content instead of guessing; ignore any part that isn't relevant to this workflow):
              {context_text}"""

        user_prompt = f"""{requirements_section}{reference_section}

AVAILABLE NODES & CONFIG SCHEMAS:
{get_compact_node_registry_json()}

Compile the workflow definition JSON object now."""

        return cls.SYSTEM_PROMPT, user_prompt

