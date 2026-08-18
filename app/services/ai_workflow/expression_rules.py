"""
Canonical Expression Rules & Placeholder Validator for AI Workflow Compiler.
Defines supported template syntax for runtime expressions and placeholders.
"""

import re
from typing import List, Tuple

# Supported expression prefixes: ONLY context. and customer.
# 1. context.field_name (e.g. {{context.email}}, {{context.sender_email}})
# 2. customer.field_name (e.g. {{customer.id}}, {{customer.name}}, {{customer.email}})

EXPRESSION_PATTERN = re.compile(r'\{\{\s*([a-zA-Z0-9_\-\.]+)\s*\}\}')

ALLOWED_PREFIXES = ("context.", "customer.")

def extract_expressions(text: str) -> List[str]:
    """Extracts all {{expression}} expressions from a string."""
    if not isinstance(text, str):
        return []
    return EXPRESSION_PATTERN.findall(text)

def is_canonical_expression(expr_str: str, valid_node_ids: set = None, valid_variable_names: set = None) -> Tuple[bool, str]:
    """
    Checks if a single inner expression string (e.g. 'context.email', 'customer.id') is valid according to canonical rules.
    Returns (is_valid, reason).
    """
    expr_clean = expr_str.strip()
    if not any(expr_clean.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False, f"Expression '{expr_clean}' must start with one of: {ALLOWED_PREFIXES}"

    parts = expr_clean.split(".")
    if len(parts) < 2 or not parts[1]:
        return False, f"Expression '{expr_clean}' must have a valid property path (e.g., context.email or customer.id)."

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
