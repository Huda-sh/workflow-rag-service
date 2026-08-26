import re
import httpx
import logging
from typing import Dict, Any, List
from app.schemas.ai_workflow import ValidationResult
from app.services.ai_workflow.node_registry import WORKFLOW_NODES, get_node_config_schema, is_branching_node
from app.services.ai_workflow.expression_rules import validate_text_expressions

logger = logging.getLogger("workflow_validator")

# Regex for ASCII-only node IDs
ASCII_NODE_ID_PATTERN = re.compile(r'^[a-zA-Z0-9_\-]+$')
# Regex for detecting Arabic script to enforce English-only generation
ARABIC_CHAR_PATTERN = re.compile(r'[\u0600-\u06FF]')

# Domains prohibited as fake operational values
PROHIBITED_EMAIL_DOMAINS = {"example.com", "example.org", "test.com", "fake.com", "domain.com"}

class WorkflowValidator:
    """
    Two-Stage Workflow Validation with Structural & Semantic Checks:
    Stage 1: Local structural & semantic validation (ASCII Node IDs, English-only text, trigger in nodes array, terminate end nodes, no fake emails, canonical expressions, edge graph integrity, default branches).
    Stage 2: Backend workflow validation (/api/v1/workflows/validate).
    """

    EXTERNAL_VALIDATE_URL = "http://workflow-api.hudashakir.serv00.net/api/v1/workflows/validate"

    @classmethod
    def validate_local(cls, definition: Dict[str, Any]) -> ValidationResult:
        errors: List[str] = []
        warnings: List[str] = []

        if not isinstance(definition, dict):
            return ValidationResult(is_publishable=False, errors=["Definition must be a JSON object."])

        # English-only check for workflow name and description
        wf_name = definition.get("name", "")
        wf_desc = definition.get("description", "")
        if ARABIC_CHAR_PATTERN.search(str(wf_name)):
            errors.append(f"Workflow name '{wf_name}' contains Arabic characters. All workflow metadata must be strictly in English.")
        if ARABIC_CHAR_PATTERN.search(str(wf_desc)):
            errors.append("Workflow description contains Arabic characters. All workflow metadata must be strictly in English.")

        # 0. Variables validation
        variables = definition.get("variables", [])
        variable_names = set()
        if isinstance(variables, list):
            for i, var in enumerate(variables):
                if isinstance(var, dict):
                    v_name = var.get("name")
                    if v_name:
                        if v_name in variable_names:
                            errors.append(f"Duplicate variable name '{v_name}'.")
                        else:
                            variable_names.add(str(v_name))

        # 1. Trigger validation
        trigger = definition.get("trigger")
        trigger_type = None
        if not trigger or not isinstance(trigger, dict):
            errors.append("Workflow definition must contain a 'trigger' object.")
        else:
            trigger_type = trigger.get("type")
            if not trigger_type:
                errors.append("Trigger must have a 'type' field.")
            elif trigger_type != "form-trigger":
                errors.append(f"Invalid trigger type '{trigger_type}'. Only 'form-trigger' is allowed as workflow trigger.")

        # 2. Nodes validation
        nodes = definition.get("nodes", [])
        if not isinstance(nodes, list):
            errors.append("'nodes' must be a list.")
            nodes = []

        # Check trigger node is present inside nodes list
        if trigger_type:
            has_trigger_in_nodes = any(
                isinstance(n, dict) and (n.get("id") == trigger_type or n.get("type") == trigger_type or n.get("id") == "trigger")
                for n in nodes
            )
            if not has_trigger_in_nodes:
                errors.append(f"Trigger node '{trigger_type}' must be present inside the 'nodes' array to ensure valid data flow execution.")

        # Check at least one terminate node is present in nodes list
        has_terminate_node = any(
            isinstance(n, dict) and n.get("type") in ("terminate", "termination-node")
            for n in nodes
        )
        if not has_terminate_node:
            errors.append("Workflow definition must contain at least one 'terminate' or 'termination-node' node to mark the end of execution.")

        node_ids = set()
        trigger_keys = set()
        if trigger_type:
            trigger_keys.add(str(trigger_type))
            trigger_keys.add("trigger")

        for i, node in enumerate(nodes):
            if not isinstance(node, dict):
                errors.append(f"Node at index {i} must be a JSON object.")
                continue

            node_id = node.get("id")
            node_type = node.get("type")
            node_label = node.get("label", "")

            if not node_id:
                errors.append(f"Node at index {i} is missing an 'id'.")
            elif not ASCII_NODE_ID_PATTERN.match(str(node_id)):
                errors.append(f"Node ID '{node_id}' is not ASCII-safe. Node IDs must contain only letters, numbers, '_', or '-'.")
            elif node_id in node_ids:
                errors.append(f"Duplicate node ID '{node_id}'. Node IDs must be unique.")
            else:
                node_ids.add(str(node_id))

            if ARABIC_CHAR_PATTERN.search(str(node_label)):
                errors.append(f"Node '{node_id or i}' label '{node_label}' contains Arabic characters. Node labels must be strictly in English.")

            if not node_type:
                errors.append(f"Node '{node_id or i}' is missing a 'type'.")
            elif node_type not in WORKFLOW_NODES:
                errors.append(f"Unknown node type '{node_type}' for node '{node_id}'.")

        if trigger_type:
            node_ids.add(str(trigger_type))
            node_ids.add("trigger")

        # 2b. Node config validation (with complete node_ids knowledge)
        for i, node in enumerate(nodes):
            if not isinstance(node, dict):
                continue
            node_id = node.get("id")
            node_type = node.get("type")
            if not node_type or node_type not in WORKFLOW_NODES:
                continue

            config_schema = get_node_config_schema(node_type)
            node_config = node.get("config", {})
            if not isinstance(node_config, dict):
                errors.append(f"Node '{node_id}' config must be an object.")
                continue

            for f_name, f_val in node_config.items():
                if config_schema and f_name not in config_schema:
                    warnings.append(f"Node '{node_id}' uses unknown config field '{f_name}' for type '{node_type}'.")

                val_str = str(f_val)
                # Check fake emails
                for domain in PROHIBITED_EMAIL_DOMAINS:
                    if domain in val_str.lower():
                        errors.append(f"Node '{node_id}' field '{f_name}' contains fake domain '{domain}'. Use {{context.sender_email}} or {{context.email}} instead.")

                # Check expression placeholders against node_ids and variable_names
                expr_errs = validate_text_expressions(val_str, valid_node_ids=node_ids, valid_variable_names=variable_names)
                for e_err in expr_errs:
                    errors.append(f"Node '{node_id}' field '{f_name}': {e_err}")

            # Check required config fields
            for f_name, f_spec in config_schema.items():
                if f_spec.get("required") and f_name not in node_config:
                    errors.append(f"Node '{node_id}' ({node_type}) missing required config field '{f_name}'.")

        # 3. Edges validation
        edges = definition.get("edges", [])
        if not isinstance(edges, list):
            errors.append("'edges' must be a list.")
            edges = []

        edge_ids = set()
        outgoing_edges_by_src: Dict[str, List[Dict[str, Any]]] = {}

        for j, edge in enumerate(edges):
            if not isinstance(edge, dict):
                errors.append(f"Edge at index {j} must be a JSON object.")
                continue

            e_id = edge.get("id")
            if e_id:
                if e_id in edge_ids:
                    errors.append(f"Duplicate edge ID '{e_id}'. Edge IDs must be unique.")
                else:
                    edge_ids.add(str(e_id))

            if "branch_type" in edge:
                errors.append(f"Edge at index {j} contains prohibited legacy field 'branch_type'. Use condition_expression instead.")

            src = edge.get("source_node_key")
            tgt = edge.get("target_node_key")

            if not src:
                errors.append(f"Edge at index {j} missing 'source_node_key'.")
            elif src not in node_ids:
                errors.append(f"Edge at index {j} source_node_key '{src}' does not match any existing node ID.")

            if not tgt:
                errors.append(f"Edge at index {j} missing 'target_node_key'.")
            elif tgt not in node_ids:
                errors.append(f"Edge at index {j} target_node_key '{tgt}' does not match any existing node ID.")

            if src and tgt and src == tgt:
                errors.append(f"Self-loop detected on edge index {j} (source and target are '{src}').")

            if src:
                outgoing_edges_by_src.setdefault(str(src), []).append(edge)

            # Validate edge condition expression
            cond_expr = edge.get("condition_expression")
            if cond_expr:
                expr_errs = validate_text_expressions(str(cond_expr), valid_node_ids=node_ids, valid_variable_names=variable_names)
                for e_err in expr_errs:
                    errors.append(f"Edge at index {j} condition_expression: {e_err}")

        # 4. Graph Integrity: Reachability / Orphan Nodes & Terminate Leaf Validation
        visited = set()
        if trigger_keys and nodes:
            start_nodes = list(trigger_keys)
            visited = set(start_nodes)
            queue = list(start_nodes)
            while queue:
                curr = queue.pop(0)
                for edge in outgoing_edges_by_src.get(curr, []):
                    t_key = edge.get("target_node_key")
                    if t_key and t_key in node_ids and t_key not in visited:
                        visited.add(t_key)
                        queue.append(t_key)

            unreachable_nodes = [
                n.get("id") for n in nodes
                if isinstance(n, dict) and n.get("id") and n.get("id") not in visited
            ]
            if unreachable_nodes:
                errors.append(f"Orphan / Unreachable node(s) detected: {unreachable_nodes}. All nodes must be reachable from the trigger.")

            # Ensure all leaf nodes (reachable nodes with 0 outgoing edges, excluding trigger) are of type 'terminate'
            for n in nodes:
                if not isinstance(n, dict):
                    continue
                n_id = str(n.get("id"))
                n_type = str(n.get("type"))
                if n_id in visited and n_id not in trigger_keys:
                    out_count = len(outgoing_edges_by_src.get(n_id, []))
                    if out_count == 0 and n_type not in ("terminate", "termination-node"):
                        errors.append(f"Leaf node '{n_id}' ({n_type}) has no outgoing edges and must be a 'terminate' or 'termination-node' node.")
                    elif n_type in ("terminate", "termination-node") and out_count > 0:
                        warnings.append(f"Terminate node '{n_id}' has {out_count} outgoing edge(s); terminate nodes should normally be leaf end nodes.")

        # 5. Graph Integrity: Cycle Detection (DFS)
        adj: Dict[str, List[str]] = {}
        for edge in edges:
            if isinstance(edge, dict):
                s_key = edge.get("source_node_key")
                t_key = edge.get("target_node_key")
                if s_key and t_key:
                    adj.setdefault(str(s_key), []).append(str(t_key))

        state: Dict[str, int] = {n: 0 for n in node_ids}
        has_cycle = False
        cycle_node = ""

        def dfs(u: str):
            nonlocal has_cycle, cycle_node
            state[u] = 1
            for v in adj.get(u, []):
                if state.get(v) == 1:
                    has_cycle = True
                    cycle_node = v
                    return
                elif state.get(v) == 0:
                    dfs(v)
                    if has_cycle:
                        return
            state[u] = 2

        for n in node_ids:
            if state.get(n) == 0:
                dfs(n)
                if has_cycle:
                    break

        if has_cycle:
            errors.append(f"Cycle detected in workflow graph involving node '{cycle_node}'. Unintended cycles are not allowed.")

        # 6. Branching Integrity: Check conditional nodes have default branch
        for node in nodes:
            if not isinstance(node, dict):
                continue
            n_id = node.get("id")
            n_type = node.get("type")
            if n_id and is_branching_node(n_type) and n_type not in ["parallel-split"]:
                out_edges = outgoing_edges_by_src.get(str(n_id), [])
                if len(out_edges) > 1:
                    has_default = any(e.get("is_default_branch") is True for e in out_edges)
                    if not has_default:
                        warnings.append(f"Conditional node '{n_id}' ({n_type}) has multiple branches but no default branch (is_default_branch: true).")

        is_pub = len(errors) == 0
        return ValidationResult(is_publishable=is_pub, errors=errors, warnings=warnings)

    @classmethod
    async def validate(cls, definition: Dict[str, Any]) -> ValidationResult:
        local_res = cls.validate_local(definition)
        if not local_res.is_publishable:
            return local_res

        try:
            payload = {"definition": definition}
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(cls.EXTERNAL_VALIDATE_URL, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    is_pub = data.get("is_publishable", True)
                    ext_errors = data.get("errors", [])
                    ext_warnings = data.get("warnings", [])
                    combined_errors = local_res.errors + [e for e in ext_errors if isinstance(e, str)]
                    combined_warnings = local_res.warnings + [w for w in ext_warnings if isinstance(w, str)]
                    return ValidationResult(is_publishable=is_pub and len(combined_errors) == 0, errors=combined_errors, warnings=combined_warnings)
                else:
                    logger.warning("External validator returned HTTP status %s, continuing with local validation result.", resp.status_code)
        except Exception as e:
            logger.info("External validator unreachable (%s), using local structural validation result.", e)

        return local_res
