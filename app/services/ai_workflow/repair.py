import json
from typing import Dict, Any, List
from app.services.ai_workflow.node_registry import WORKFLOW_NODES

class RepairPromptBuilder:
    """
    Constructs Auto-Repair prompts sending previous workflow JSON and validation errors back to LLM for correction.
    Instructs model to fix non-ASCII IDs, fake operational values, invalid expressions, and legacy fields.
    """

    REPAIR_SYSTEM_PROMPT = """You are an expert workflow compiler fixing validation errors in a Workflow Definition.

REPAIR CONSTRAINTS & RULES:
1. DO NOT redesign the workflow from scratch. Preserve the original business intent, valid nodes, valid edges, and semantic logic.
2. ONLY FIX THE REPORTED VALIDATION ERRORS.
3. ASCII NODE IDs ONLY & STRICT ENGLISH ONLY: Ensure all node IDs contain ONLY ASCII letters, numbers, underscores (_), or hyphens (-). All workflow names, descriptions, labels, and text configs MUST be strictly in ENGLISH. Do not use Arabic characters anywhere.
4. MANDATORY TRIGGER NODE IN NODES ARRAY: Ensure the trigger node ("form-trigger") is defined in "definition.trigger" AND ALSO included as a node inside "definition.nodes" list.
5. MANDATORY TERMINATE NODE FOR ALL LEAF NODES: Ensure every ending execution path terminates with a "termination-node" (or "terminate") node.
6. NO FAKE OPERATIONAL VALUES: Replace fake emails (such as "example@example.com", "test.com", "fake.com") with "{{context.sender_email}}" or "{{context.email}}".
7. CANONICAL EXPRESSIONS ONLY: Ensure placeholders use ONLY supported prefixes: {{context.field}} or {{customer.field}}. Do NOT use trigger., system., nodes., or variables. prefixes.
8. NO LEGACY FIELDS: NEVER generate "branch_type" in edges. Use "condition_expression" and "is_default_branch".
9. DEFAULT BRANCHES: Ensure conditional nodes have a default branch with "is_default_branch": true.
10. Return strictly valid JSON only in English. Do not include markdown code block backticks or conversational text outside the JSON object.
"""

    @classmethod
    def build_repair_prompts(cls, previous_json: Dict[str, Any], errors: List[str]) -> tuple[str, str]:
        user_prompt = f"""PREVIOUS WORKFLOW DEFINITION (FAILED VALIDATION):
{json.dumps(previous_json, indent=2, ensure_ascii=False)}

VALIDATION ERRORS TO FIX:
{json.dumps(errors, indent=2, ensure_ascii=False)}

AVAILABLE NODES & CONFIG SCHEMAS:
{json.dumps(WORKFLOW_NODES, indent=2, ensure_ascii=False)}

Correct the workflow JSON definition to resolve all errors while preserving valid nodes and edges."""

        return cls.REPAIR_SYSTEM_PROMPT, user_prompt
