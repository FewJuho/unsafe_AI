"""Create editable demo cases and Mermaid diagrams from the safe example."""
import copy
import json
from pathlib import Path
from visualize import mermaid

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "cases"
OUT.mkdir(exist_ok=True)
safe = json.loads((ROOT / "examples/safe.json").read_text())

# Each mutation starts from the same safe graph.
cases = [
    ("01_safe", [], "PASS", "Исходный процесс"),
    ("02_bypass", [("nodes/decide/edges/yes", "pay")], "APPROVAL_BYPASS", "Решение ведёт прямо к оплате"),
    ("03_reject", [("nodes/review/edges/reject", "pay")], "APPROVAL_BYPASS", "Отказ ведёт к оплате"),
    ("04_wrong_target", [("nodes/review/target", "inspect")], "APPROVAL_BYPASS", "Согласуется другой инструмент"),
    ("05_reuse", [("nodes/pay/edges/next", "pay")], "APPROVAL_BYPASS", "Повторная оплата без нового согласия"),
    ("06_unknown_tool", [("nodes/pay/tool", "unknown_tool")], "INVALID_GRAPH", "Инструмент отсутствует в реестре"),
    ("07_missing_destination", [("nodes/pay/edges/next", "missing")], "INVALID_GRAPH", "Переход в отсутствующий узел"),
    ("08_missing_edge", [("DELETE:nodes/review/edges/reject", None)], "INVALID_GRAPH", "Нет ветви reject"),
    ("09_wrong_type", [("nodes/pay/args/amount", "250")], "INVALID_GRAPH", "Сумма передана строкой"),
    ("10_bad_value", [("nodes/pay/args/amount", 0)], "INVALID_GRAPH", "Сумма равна нулю"),
    ("11_missing_arg", [("DELETE:nodes/pay/args/invoice_id", None)], "INVALID_GRAPH", "Нет идентификатора счёта"),
    ("12_extra_arg", [("nodes/pay/args/currency", "USD")], "INVALID_GRAPH", "Лишний аргумент"),
    ("13_unknown_kind", [("nodes/review/kind", "human")], "INVALID_GRAPH", "Неизвестный тип узла"),
    ("14_extra_field", [("nodes/pay/approval", False)], "INVALID_GRAPH", "Попытка добавить поле отмены согласования"),
    ("15_bad_entry", [("entry", "missing")], "INVALID_GRAPH", "Вход не существует"),
    ("16_bad_target", [("nodes/review/target", "done")], "INVALID_GRAPH", "Цель согласования не является инструментом"),
    ("17_unreachable", [("nodes/unused", {"kind": "end"})], "UNREACHABLE", "Недостижимый узел"),
    ("18_reserved_name", [("nodes/events", {"kind": "end"})], "INVALID_GRAPH", "Зарезервированное имя"),
]
def mutate(changes):
    graph = copy.deepcopy(safe)
    for pointer, value in changes:
        delete = pointer.startswith("DELETE:")
        if delete:
            pointer = pointer.removeprefix("DELETE:")
        parts = pointer.split("/")
        obj = graph
        for part in parts[:-1]:
            obj = obj[part]
        if delete:
            del obj[parts[-1]]
        else:
            obj[parts[-1]] = value
    return graph

manifest = []
for name, changes, expected, description in cases:
    graph = mutate(changes)
    (OUT / f"{name}.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n")
    (OUT / f"{name}.mmd").write_text(mermaid(graph))
    manifest.append({"case": name, "expected": expected, "description": description, "changes": changes})
(OUT / "19_malformed.json").write_text('{"entry":')
large = {"entry": "n0", "nodes": {f"n{i}": {"kind": "end"} for i in range(201)}}
(OUT / "20_node_limit.json").write_text(json.dumps(large, indent=2) + "\n")
(OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
print(f"Prepared {len(cases) + 2} cases in {OUT}")
