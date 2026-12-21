from pathlib import Path
from langchain.agents import create_agent
from langgraph.errors import GraphRecursionError

from app.agents.llm import get_llm
from app.agents.state import AgentState
from app.config import settings
from app.tools.mcp_client import get_fs_tools

PROMPT = (Path(__file__).parent.parent / "prompts" / "coder.md").read_text()
FENCE = "`" * 3


def _fmt(name: str, code: str) -> str:
    return f"\n### {name}\n{FENCE}python\n{code}\n{FENCE}\n"


def _current_code(plan) -> str:
    out = ""
    for f in plan.files:
        p = settings.WORKSPACE_DIR / f.path
        if p.exists():
            out += _fmt(f.path, p.read_text())
    return out


async def coder(state: AgentState) -> dict:
    all_tools = await get_fs_tools()
    tools = [t for t in all_tools if t.name == "write_file"]  # one tool = no wandering
    agent = create_agent(get_llm(), tools, system_prompt=PROMPT)

    ws = settings.WORKSPACE_DIR.as_posix()
    plan = state["plan"]
    plan_text = "\n".join(f"- {f.path}: {f.purpose}" for f in plan.files)

    feedback = ""
    if state.get("test_results") and not state.get("tests_passed", False):
        feedback = (
            "\n\nPREVIOUS ATTEMPT FAILED. Current code:\n"
            f"{_current_code(plan)}\n"
            f"pytest output:\n{FENCE}\n{state['test_results']}\n{FENCE}\n"
            "Read the errors carefully. Decide whether the bug is in the app or in the tests, "
            "and fix it. Keep everything that already works.\n"
        )
        print(f"[coder] retrying with test feedback (attempt {state['iteration'] + 1})")
    elif state.get("tests_passed") and state.get("review_approved") is False:
        feedback = (
            "\n\nTESTS PASS BUT THE REVIEWER REJECTED THE CODE. Current code:\n"
            f"{_current_code(plan)}\n"
            f"Reviewer notes:\n{state.get('review_notes', '')}\n"
            "Address every note. Keep the tests passing.\n"
        )
        print(f"[coder] revising per reviewer notes (attempt {state['iteration'] + 1})")

    written_so_far: dict[str, str] = {}

    for f in plan.files:
        target = f"{ws}/{f.path}"
        print(f"[coder] writing {f.path} ...")

        context = ""
        if written_so_far:
            context = (
                "\n\nFiles already written in this attempt. Your file MUST match these exactly "
                "(same routes, field names, request/response shapes, status codes):\n"
            )
            for name, code in written_so_far.items():
                context += _fmt(name, code)

        try:
            await agent.ainvoke(
                {"messages": [{
                    "role": "user",
                    "content": (
                        f"Project spec:\n{state['spec']}\n\n"
                        f"Full plan:\n{plan_text}"
                        f"{feedback}"
                        f"{context}\n\n"
                        f"Now write ONLY this file: {f.path}\n"
                        f"Purpose: {f.purpose}\n"
                        f"Use write_file with path exactly: {target}"
                    ),
                }]},
                config={"recursion_limit": 15},
            )
        except GraphRecursionError:
            print(f"[coder] agent looped while writing {f.path}; continuing with what's on disk")

        p = settings.WORKSPACE_DIR / f.path
        if p.exists():
            written_so_far[f.path] = p.read_text()
        else:
            print(f"[coder] WARNING: {f.path} was not written")

    written = sorted(p.name for p in settings.WORKSPACE_DIR.iterdir()
                     if p.is_file() and p.name != ".gitkeep")
    print(f"[coder] workspace now has: {written}")
    return {"files": written}
