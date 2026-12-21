import argparse
import json
from pathlib import Path

from .generator import generate
from .validator import validate


def main():
    parser = argparse.ArgumentParser(description="Validate a workflow before generating LangGraph code")
    parser.add_argument("graph", type=Path)
    parser.add_argument("--output", type=Path, help="Write scaffold if validation passes")
    args = parser.parse_args()
    try:
        graph = json.loads(args.graph.read_text())
        findings = validate(graph)
        if findings:
            for finding in findings:
                print(f"FAIL {finding.code}: {finding.message}")
                if finding.path:
                    print("  " + " -> ".join(finding.path))
            return 1
        print("PASS: graph satisfies demo policy")
        if args.output:
            generate(graph, args.output)
            print(f"Generated {args.output}")
        return 0
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
