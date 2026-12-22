from pathlib import Path
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState, FileSpec, Plan
from app.agents.structured import invoke_structured

PROMPT = (Path(__file__).parent.parent / "prompts" / "planner.md").read_text()

FALLBACK_PLAN = Plan(files=[
    FileSpec(path="main.py", purpose="FastAPI app implementing the spec"),
    FileSpec(path="test_main.py", purpose="pytest tests for every endpoint"),
])


def planner(state: AgentState) -> dict:
    messages = [
        SystemMessage(content=PROMPT),
        HumanMessage(content=f"Spec:\n{state['spec']}"),
    ]
    try:
        plan = invoke_structured(Plan, messages, num_predict=512)
    except Exception as e:
        print(f"[planner] structured output failed ({type(e).__name__}); using fallback plan")
        plan = FALLBACK_PLAN
    print(f"[planner] {len(plan.files)} files planned")
    return {"plan": plan}
