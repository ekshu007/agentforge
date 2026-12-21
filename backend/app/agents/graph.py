from langgraph.graph import StateGraph, START, END

from app.agents.state import AgentState
from app.agents.nodes.planner import planner
from app.agents.nodes.coder import coder
from app.agents.nodes.tester import tester
from app.agents.nodes.reviewer import reviewer

MAX_ATTEMPTS = 3


def route_after_tests(state: AgentState) -> str:
    if state.get("tests_passed"):
        return "review"
    if state["iteration"] >= MAX_ATTEMPTS:
        print(f"[graph] tests still failing after {MAX_ATTEMPTS} attempts")
        return "done"
    return "retry"


def route_after_review(state: AgentState) -> str:
    if state.get("review_approved"):
        return "done"
    if state["iteration"] >= MAX_ATTEMPTS:
        print(f"[graph] reviewer still not satisfied after {MAX_ATTEMPTS} attempts")
        return "done"
    return "retry"


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("planner", planner)
    g.add_node("coder", coder)
    g.add_node("tester", tester)
    g.add_node("reviewer", reviewer)

    g.add_edge(START, "planner")
    g.add_edge("planner", "coder")
    g.add_edge("coder", "tester")
    g.add_conditional_edges("tester", route_after_tests,
                            {"review": "reviewer", "retry": "coder", "done": END})
    g.add_conditional_edges("reviewer", route_after_review,
                            {"done": END, "retry": "coder"})
    return g.compile()


graph = build_graph()
