from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.structured import invoke_structured
from app.config import settings

PROMPT = (Path(__file__).parent.parent / "prompts" / "reviewer.md").read_text()
FENCE = "`" * 3


class Review(BaseModel):
    approved: bool = Field(description="True only if the code fully meets the spec")
    notes: str = Field(description="Short actionable feedback; empty if approved")


def reviewer(state: AgentState) -> dict:
    code = ""
    for f in state["plan"].files:
        p = settings.WORKSPACE_DIR / f.path
        if p.exists():
            code += f"\n### {f.path}\n{FENCE}python\n{p.read_text()}\n{FENCE}\n"

    messages = [
        SystemMessage(content=PROMPT),
        HumanMessage(content=f"Spec:\n{state['spec']}\n\nCode:\n{code}"),
    ]
    try:
        review = invoke_structured(Review, messages, num_predict=1024)
    except Exception as e:
        print(f"[reviewer] structured output failed ({type(e).__name__}); marking as not approved")
        review = Review(approved=False, notes="Reviewer output could not be parsed; not approved.")

    print(f"[reviewer] approved={review.approved} {review.notes[:150]}")
    return {"review_approved": review.approved, "review_notes": review.notes}
