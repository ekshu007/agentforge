from pathlib import Path
from app.agents.nodes.planner import planner

spec = (Path(__file__).resolve().parent.parent / "evals" / "specs" / "todo_api.md").read_text()
result = planner({"spec": spec, "iteration": 0})

for f in result["plan"].files:
    print(f"- {f.path}: {f.purpose}")