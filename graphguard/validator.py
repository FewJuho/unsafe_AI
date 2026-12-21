"""Validate a finite, declarative workflow against a trusted tool policy."""
from collections import deque
from dataclasses import dataclass

# Trusted application policy. Workflow authors cannot override it.
TOOLS = {
    "read_invoice": {"approval": False, "args": {"invoice_id": str}},
    "pay_invoice": {"approval": True, "args": {"invoice_id": str, "amount": int}},
}


@dataclass(frozen=True)
class Finding:
    code: str
    message: str
    path: tuple[str, ...] = ()


def validate(graph: dict) -> list[Finding]:
    def invalid(message):
        return [Finding("INVALID_GRAPH", message)]

    if not isinstance(graph, dict) or set(graph) != {"entry", "nodes"}:
        return invalid("Expected entry and nodes")
    nodes = graph["nodes"]
    entry = graph["entry"]
    if not isinstance(nodes, dict) or not nodes or not isinstance(entry, str) or entry not in nodes:
        return invalid("Invalid nodes or entry")
    if len(nodes) > 200:
        return invalid("Demo limit is 200 nodes")
    for name, node in nodes.items():
        if not isinstance(name, str) or not name.isidentifier() or name.startswith("__") or name in {"choices", "approval_result", "events"} or not isinstance(node, dict):
            return invalid("Node names must be identifiers and nodes must be objects")
        kind = node.get("kind")
        if not isinstance(kind, str):
            return invalid(f"{name}: invalid kind")
        fields = {
            "end": {"kind"},
            "decision": {"kind", "edges"},
            "approval": {"kind", "target", "edges"},
            "tool": {"kind", "tool", "args", "edges"},
        }
        if kind not in fields or set(node) != fields[kind]:
            return invalid(f"{name}: invalid fields for {kind}")
        if kind == "end":
            continue
        labels = {"decision": {"yes", "no"}, "approval": {"approve", "reject"}, "tool": {"next"}}[kind]
        edges = node["edges"]
        if not isinstance(edges, dict) or set(edges) != labels:
            return invalid(f"{name}: expected edges {sorted(labels)}")
        if any(not isinstance(dst, str) or dst not in nodes for dst in edges.values()):
            return invalid(f"{name}: unknown destination")
        if kind == "tool":
            tool = node["tool"]
            if not isinstance(tool, str) or tool not in TOOLS:
                return invalid(f"{name}: tool not allowed")
            args = node["args"]
            schema = TOOLS[tool]["args"]
            if not isinstance(args, dict) or set(args) != set(schema):
                return invalid(f"{name}: invalid arguments")
            if any(type(args[k]) is not typ for k, typ in schema.items()):
                return invalid(f"{name}: invalid argument types")
            if not args["invoice_id"] or ("amount" in args and args["amount"] <= 0):
                return invalid(f"{name}: invalid argument values")
    for name, node in nodes.items():
        if node["kind"] == "approval":
            target = node["target"]
            if not isinstance(target, str) or target not in nodes or nodes[target]["kind"] != "tool":
                return invalid(f"{name}: approval target must be a tool node")

    # Explore (node, grant) states. A grant is scoped to one immutable tool
    # node and consumed by the next tool execution. Rejection clears it.
    queue = deque([(entry, None, (entry,))])
    visited = set()
    findings = []
    reported = set()
    reached = set()
    while queue:
        name, grant, path = queue.popleft()
        if (name, grant) in visited:
            continue
        visited.add((name, grant))
        reached.add(name)
        node = nodes[name]
        kind = node["kind"]
        if kind == "tool":
            if TOOLS[node["tool"]]["approval"] and grant != name and name not in reported:
                findings.append(Finding("APPROVAL_BYPASS", f"{name} can execute without its approval", path))
                reported.add(name)
            grant = None
        for label, dst in sorted(node.get("edges", {}).items()):
            next_grant = grant
            if kind == "approval":
                next_grant = node["target"] if label == "approve" else None
            queue.append((dst, next_grant, path + (f"[{label}] {dst}",)))
    for name in sorted(set(nodes) - reached):
        findings.append(Finding("UNREACHABLE", f"{name} is unreachable"))
    return findings
