from langgraph.types import interrupt
from app.agents.state import AgentState


def human_approval(state: AgentState) -> dict:
    answer = interrupt({
        "files": state.get("files", []),
        "tests_passed": state.get("tests_passed", False),
        "review_approved": state.get("review_approved", False),
        "review_notes": state.get("review_notes", ""),
    })
    return {"human_approved": str(answer).strip().lower() in ("y", "yes")}
