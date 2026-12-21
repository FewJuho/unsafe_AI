"""Print a Mermaid diagram for a JSON workflow. This is a display helper."""
import html
import json
import sys
from pathlib import Path


def mermaid(graph):
    nodes = graph["nodes"]
    ids = {name: f"n{i}" for i, name in enumerate(nodes)}
    def label(value):
        return html.escape(str(value), quote=True).replace("\n", " ")
    lines = ["flowchart TD"]
    for name, node in nodes.items():
        text = f"{name} · {node.get('kind', '?')}"
        if node.get("kind") == "tool":
            text += f" · {node.get('tool', '?')}"
        if node.get("kind") == "approval":
            text += f" · target={node.get('target', '?')}"
        lines.append(f'    {ids[name]}["{label(text)}"]')
    for name, node in nodes.items():
        for i, (edge, dst) in enumerate(node.get("edges", {}).items()):
            target = ids.get(dst)
            if target is None:
                target = f"missing_{ids[name]}_{i}"
                lines.append(f'    {target}["{label(dst)} · отсутствует"]')
            lines.append(f"    {ids[name]} -->|{label(edge)}| {target}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(mermaid(json.loads(Path(sys.argv[1]).read_text())), end="")
