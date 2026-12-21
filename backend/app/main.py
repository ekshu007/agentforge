import asyncio
import sys
from pathlib import Path

from app.agents.graph import graph
from app.config import settings


async def run(spec_path: str):
    spec = Path(spec_path).read_text()

    for p in settings.WORKSPACE_DIR.iterdir():
        if p.is_file() and p.name != ".gitkeep":
            p.unlink()

    result = await graph.ainvoke({"spec": spec, "iteration": 0})

    print("\n=== RESULT ===")
    print(f"attempts:        {result['iteration']}")
    print(f"tests passed:    {result.get('tests_passed', False)}")
    print(f"review approved: {result.get('review_approved', False)}")
    if result.get("review_notes"):
        print(f"review notes:    {result['review_notes']}")
    print(f"files:           {result['files']}")
    print("\n=== LAST TEST OUTPUT (tail) ===")
    print(result.get("test_results", "")[-800:])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m app.main <spec.md>")
    asyncio.run(run(sys.argv[1]))
