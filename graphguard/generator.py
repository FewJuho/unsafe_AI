"""Emit a Python LangGraph scaffold only after successful validation."""
import json
from pathlib import Path

from .validator import validate


def generate(graph: dict, destination: Path) -> None:
    findings = validate(graph)
    if findings:
        raise ValueError("Generation blocked: " + ", ".join(f.code for f in findings))
    # Serialize data as a Python string literal. No workflow text becomes code.
    data = repr(json.dumps(graph, ensure_ascii=True, sort_keys=True))
    template = Path(__file__).with_name("scaffold.py.tmpl").read_text()
    destination.write_text(template.replace("__GRAPH_JSON__", data))
