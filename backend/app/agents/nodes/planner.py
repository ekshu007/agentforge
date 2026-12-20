from pathlib import Path
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.llm import get_llm
from app.agents.state import AgentState, Plan

PROMPT = (Path(__file__).parent.parent / "prompts" / "planner.md").read_text()


def planner(state: AgentState) -> dict:
    llm = get_llm().with_structured_output(Plan)
    plan = llm.invoke([
        SystemMessage(content=PROMPT),
        HumanMessage(content=f"Spec:\n{state['spec']}"),
    ])
    print(f"[planner] {len(plan.files)} files planned")
    return {"plan": plan}