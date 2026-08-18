"""
Canonical Expression Rules & Placeholder Validator for AI Workflow Compiler.
Defines supported template syntax for runtime expressions and placeholders.
"""

import re
from typing import List, Tuple

# Supported expression prefixes:
# 1. context.field_name (e.g. {{context.email}}, {{context.sender_email}})
# 2. nodes.node_id.field_name (e.g. {{nodes.parse_json_1.data}})
# 3. variables.var_name (e.g. {{variables.customer_id}})
# 4. trigger.field_name (legacy alias)
# 5. system.property (legacy alias)
# 6. unresolved.property (e.g. {{unresolved.assignee_id}})

EXPRESSION_PATTERN = re.compile(r'\{\{\s*([a-zA-Z0-9_\-\.]+)\s*\}\}')

ALLOWED_PREFIXES = ("context.", "trigger.", "nodes.", "variables.", "system.", "unresolved.")

SYSTEM_PROPERTIES = {
    "system.sender_email",
    "system.user_id",
    "system.tenant_id",
    "system.now",
    "system.date"
}

def extract_expressions(text: str) -> List[str]:
    """Extracts all {{expression}} expressions from a string."""
    if not isinstance(text, str):
        return []
    return EXPRESSION_PATTERN.findall(text)

def is_canonical_expression(expr_str: str, valid_node_ids: set = None, valid_variable_names: set = None) -> Tuple[bool, str]:
    """
    Checks if a single inner expression string (e.g. 'trigger.email') is valid according to canonical rules.
    Optionally checks if referenced node IDs or variable names exist.
    Returns (is_valid, reason).
    """
    expr_clean = expr_str.strip()
    if not any(expr_clean.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False, f"Expression '{expr_clean}' must start with one of: {ALLOWED_PREFIXES}"

    parts = expr_clean.split(".")
    if len(parts) < 2:
        return False, f"Expression '{expr_clean}' must have a valid property path (e.g., trigger.email)."

    prefix = parts[0] + "."
    if prefix == "system." and expr_clean not in SYSTEM_PROPERTIES:
        return False, f"Unknown system property '{expr_clean}'. Supported: {sorted(list(SYSTEM_PROPERTIES))}"

    if prefix == "nodes.":
        if len(parts) < 3:
            return False, f"Node output expression '{expr_clean}' must specify node ID and field (e.g., nodes.node_id.output)."
        ref_node_id = parts[1]
        if valid_node_ids is not None and ref_node_id not in valid_node_ids:
            return False, f"Node output expression '{expr_clean}' references unknown node '{ref_node_id}'."

    if prefix == "variables.":
        ref_var_name = parts[1]
        if valid_variable_names is not None and ref_var_name not in valid_variable_names:
            return False, f"Variable expression '{expr_clean}' references undefined variable '{ref_var_name}'."

    return True, "Valid"

def validate_text_expressions(text: str, valid_node_ids: set = None, valid_variable_names: set = None) -> List[str]:
    """
    Scans a string for all {{...}} placeholders and returns a list of error messages for invalid ones.
    """
    errors = []
    exprs = extract_expressions(text)
    for expr in exprs:
        valid, reason = is_canonical_expression(expr, valid_node_ids=valid_node_ids, valid_variable_names=valid_variable_names)
        if not valid:
            errors.append(reason)
    return errors
