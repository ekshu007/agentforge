import asyncio
import sys
from pathlib import Path

from app.agents.graph import graph
from app.config import settings


async def run(spec_path: str):
    spec = Path(spec_path).read_text()

    # start from a clean workspace
    for p in settings.WORKSPACE_DIR.iterdir():
        if p.is_file() and p.name != ".gitkeep":
            p.unlink()

    result = await graph.ainvoke({"spec": spec, "iteration": 0})

    print("\n=== PLAN ===")
    for f in result["plan"].files:
        print(f"- {f.path}: {f.purpose}")
    print("\n=== FILES WRITTEN ===")
    print(result["files"])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m app.main <spec.md>")
    asyncio.run(run(sys.argv[1]))