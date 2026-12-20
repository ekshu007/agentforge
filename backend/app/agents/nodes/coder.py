from pathlib import Path
from langchain.agents import create_agent

from app.agents.llm import get_llm
from app.agents.state import AgentState
from app.config import settings
from app.tools.mcp_client import get_fs_tools

PROMPT = (Path(__file__).parent.parent / "prompts" / "coder.md").read_text()
FENCE = "`" * 3  # markdown code fence, built this way to avoid copy-paste issues


async def coder(state: AgentState) -> dict:
    tools = await get_fs_tools()
    agent = create_agent(get_llm(), tools, system_prompt=PROMPT)

    ws = settings.WORKSPACE_DIR.as_posix()
    plan = state["plan"]
    plan_text = "\n".join(f"- {f.path}: {f.purpose}" for f in plan.files)

    written_so_far: dict[str, str] = {}

    for f in plan.files:
        target = f"{ws}/{f.path}"
        print(f"[coder] writing {f.path} ...")

        # give this file the code of every file already written
        context = ""
        if written_so_far:
            context = (
                "\n\nFiles already written. Your file MUST match these exactly "
                "(same routes, field names, request/response shapes, status codes):\n"
            )
            for name, code in written_so_far.items():
                context += f"\n### {name}\n{FENCE}python\n{code}\n{FENCE}\n"

        await agent.ainvoke(
            {"messages": [{
                "role": "user",
                "content": (
                    f"Project spec:\n{state['spec']}\n\n"
                    f"Full plan:\n{plan_text}"
                    f"{context}\n\n"
                    f"Now write ONLY this file: {f.path}\n"
                    f"Purpose: {f.purpose}\n"
                    f"Use write_file with path exactly: {target}"
                ),
            }]},
            config={"recursion_limit": 10},
        )

        # read back what was actually written so the next file can see it
        p = settings.WORKSPACE_DIR / f.path
        if p.exists():
            written_so_far[f.path] = p.read_text()
        else:
            print(f"[coder] WARNING: {f.path} was not written")

    written = sorted(p.name for p in settings.WORKSPACE_DIR.iterdir()
                     if p.is_file() and p.name != ".gitkeep")
    print(f"[coder] workspace now has: {written}")
    return {"files": written}