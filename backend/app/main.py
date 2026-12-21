import asyncio
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langgraph.types import Command

from app.config import ROOT, settings

load_dotenv(ROOT / ".env")  # exports LangSmith vars before LangChain loads

from app.agents.graph import graph  # noqa: E402


async def run(spec_path: str):
    spec = Path(spec_path).read_text()

    for p in settings.WORKSPACE_DIR.iterdir():
        if p.is_file() and p.name != ".gitkeep":
            p.unlink()

    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = await graph.ainvoke({"spec": spec, "iteration": 0}, config)

    if "__interrupt__" in result:
        info = result["__interrupt__"][0].value
        print("\n=== HUMAN APPROVAL NEEDED ===")
        print(f"files:           {info['files']}")
        print(f"tests passed:    {info['tests_passed']}")
        print(f"review approved: {info['review_approved']}")
        if info["review_notes"]:
            print(f"review notes:    {info['review_notes']}")
        answer = input("\nApprove this result? (y/n): ")
        result = await graph.ainvoke(Command(resume=answer), config)

    print("\n=== RESULT ===")
    print(f"attempts:        {result['iteration']}")
    print(f"tests passed:    {result.get('tests_passed', False)}")
    print(f"review approved: {result.get('review_approved', False)}")
    print(f"human approved:  {result.get('human_approved', False)}")
    print("\n=== LAST TEST OUTPUT (tail) ===")
    print(result.get("test_results", "")[-800:])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m app.main <spec.md>")
    asyncio.run(run(sys.argv[1]))
