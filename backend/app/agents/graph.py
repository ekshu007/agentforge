from langgraph.graph import StateGraph, START, END

from app.agents.state import AgentState
from app.agents.nodes.planner import planner
from app.agents.nodes.coder import coder
from app.agents.nodes.tester import tester

MAX_ATTEMPTS = 3


def route_after_tests(state: AgentState) -> str:
    if state.get("tests_passed"):
        return "done"
    if state["iteration"] >= MAX_ATTEMPTS:
        print(f"[graph] giving up after {MAX_ATTEMPTS} attempts")
        return "done"
    return "retry"


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("planner", planner)
    g.add_node("coder", coder)
    g.add_node("tester", tester)

    g.add_edge(START, "planner")
    g.add_edge("planner", "coder")
    g.add_edge("coder", "tester")
    g.add_conditional_edges("tester", route_after_tests, {"retry": "coder", "done": END})
    return g.compile()


graph = build_graph()