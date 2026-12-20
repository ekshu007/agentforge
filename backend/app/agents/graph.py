from langgraph.graph import StateGraph, START, END
from app.agents.state import AgentState
from app.agents.nodes.planner import planner
from app.agents.nodes.coder import coder


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("planner", planner)
    g.add_node("coder", coder)
    g.add_edge(START, "planner")
    g.add_edge("planner", "coder")
    g.add_edge("coder", END)
    return g.compile()


graph = build_graph()