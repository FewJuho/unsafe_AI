import json
import tempfile
import unittest
from pathlib import Path

from graphguard.generator import generate
from graphguard.validator import validate

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text())


class GuardTests(unittest.TestCase):
    def test_safe(self):
        self.assertEqual(validate(example("safe")), [])

    def test_bypass_has_witness(self):
        findings = validate(example("bypass"))
        self.assertEqual(findings[0].code, "APPROVAL_BYPASS")
        self.assertIn("[no] pay", findings[0].path)

    def test_rejection_cannot_authorize(self):
        graph = example("safe")
        graph["nodes"]["review"]["edges"]["reject"] = "pay"
        self.assertEqual(validate(graph)[0].code, "APPROVAL_BYPASS")

    def test_grant_consumed(self):
        graph = example("safe")
        graph["nodes"]["pay"]["edges"]["next"] = "pay"
        self.assertEqual(validate(graph)[0].code, "APPROVAL_BYPASS")

    def test_unknown_tool_and_bad_edge(self):
        for field, value in [("tool", "unknown"), ("edges", {"next": "missing"})]:
            graph = example("safe")
            graph["nodes"]["pay"][field] = value
            self.assertEqual(validate(graph)[0].code, "INVALID_GRAPH")

    def test_generation_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "agent.py"
            with self.assertRaises(ValueError):
                generate(example("bypass"), dest)
            self.assertFalse(dest.exists())
            generate(example("safe"), dest)
            compile(dest.read_text(), str(dest), "exec")

    def test_literal_injection_stays_data(self):
        graph = example("safe")
        graph["nodes"]["pay"]["args"]["invoice_id"] = "'); raise RuntimeError('injected') #"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "agent.py"
            generate(graph, dest)
            compile(dest.read_text(), str(dest), "exec")


class ScopeTests(unittest.TestCase):
    def test_wrong_target_does_not_authorize(self):
        graph = example("safe")
        graph["nodes"]["review"]["target"] = "inspect"
        self.assertEqual(validate(graph)[0].code, "APPROVAL_BYPASS")

    def test_unreachable_node_is_rejected(self):
        graph = example("safe")
        graph["nodes"]["unused"] = {"kind": "end"}
        self.assertEqual(validate(graph)[0].code, "UNREACHABLE")

    def test_reserved_name(self):
        graph = example("safe")
        graph["nodes"]["events"] = {"kind": "end"}
        self.assertEqual(validate(graph)[0].code, "INVALID_GRAPH")


if __name__ == "__main__":
    unittest.main()
