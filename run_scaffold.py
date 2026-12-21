"""Run a generated scaffold with a simulated reviewer and simulated tools."""
import argparse
import runpy

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

parser = argparse.ArgumentParser()
parser.add_argument("scaffold")
parser.add_argument("--approve", choices=["yes", "no"], default="yes")
args = parser.parse_args()
module = runpy.run_path(args.scaffold)
app = module["build"]().compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "demo"}}
result = app.invoke({"choices": {"decide": True}, "events": []}, config)
if result.get("__interrupt__"):
    print("Approval requested:", result["__interrupt__"][0].value)
    result = app.invoke(Command(resume=args.approve == "yes"), config)
print("Events:", result.get("events", []))
