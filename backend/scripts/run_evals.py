"""Run every spec in evals/specs through the agent graph and score the results.

Usage (from backend/):
  uv run python -m scripts.run_evals              # all specs
  uv run python -m scripts.run_evals todo_api     # only the named specs
"""
import asyncio
import json
import os
import re
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from app.config import ROOT, settings

load_dotenv(ROOT / ".env")
os.environ["LANGSMITH_PROJECT"] = "agentforge-evals"  # keep eval traces separate

from langgraph.types import Command  # noqa: E402

from app.agents.graph import graph  # noqa: E402

SPECS = ROOT / "evals" / "specs"
RESULTS = ROOT / "evals" / "results"


def clean_workspace() -> None:
    for p in settings.WORKSPACE_DIR.iterdir():
        if p.is_file() and p.name != ".gitkeep":
            p.unlink()


def count(pattern: str, text: str) -> int:
    m = re.search(rf"(\d+) {pattern}", text)
    return int(m.group(1)) if m else 0


async def run_one(path: Path) -> dict:
    clean_workspace()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    start = time.perf_counter()
    error = None
    try:
        result = await graph.ainvoke({"spec": path.read_text(encoding="utf-8"), "iteration": 0}, config)
        if "__interrupt__" in result:
            result = await graph.ainvoke(Command(resume="y"), config)
    except Exception as e:  # one broken run must not stop the whole eval
        result, error = {}, repr(e)[:300]
    out = result.get("test_results", "")
    return {
        "spec": path.stem,
        "tests_passed": bool(result.get("tests_passed")),
        "review_approved": bool(result.get("review_approved")),
        "attempts": result.get("iteration", 0),
        "passed": count("passed", out),
        "failed": count("failed", out),
        "errors": count("error", out),
        "seconds": round(time.perf_counter() - start),
        "error": error,
    }


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    done = [r for r in rows if not r["error"]]  # runs that finished without crashing
    ok = [r for r in done if r["tests_passed"]]
    return {
        "specs": n,
        "crashed": n - len(done),
        "tests_pass_rate": round(len(ok) / n * 100) if n else 0,
        "tests_passed": len(ok),
        "first_attempt_passes": sum(1 for r in ok if r["attempts"] == 1),
        "fixed_by_retry": sum(1 for r in ok if r["attempts"] > 1),
        "reviewer_approved": sum(1 for r in done if r["review_approved"]),
        "avg_attempts": round(sum(r["attempts"] for r in done) / len(done), 2) if done else 0,
        "avg_minutes": round(sum(r["seconds"] for r in rows) / n / 60, 1) if n else 0,
    }


def to_markdown(rows: list[dict], s: dict) -> str:
    lines = [
        f"# AgentForge eval - {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"Model: {settings.OLLAMA_MODEL} ({settings.LLM_PROVIDER}) - {s['specs']} specs",
        "",
        f"- Tests pass rate: **{s['tests_pass_rate']}%** ({s['tests_passed']} / {s['specs']})",
        f"- Passed on first attempt: {s['first_attempt_passes']} - fixed by retry loop: {s['fixed_by_retry']}",
        f"- Reviewer approved: {s['reviewer_approved']} / {s['specs']}",
        f"- Crashed runs: {s['crashed']}",
        f"- Average attempts (completed runs): {s['avg_attempts']} - average time per spec: {s['avg_minutes']} min",
        "",
        "| Spec | Tests pass | Attempts | Passed | Failed | Errors | Reviewer | Minutes | Crash |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        crash = (r["error"] or "").split("(")[0]
        lines.append(
            f"| {r['spec']} | {'yes' if r['tests_passed'] else 'no'} | {r['attempts']} | {r['passed']} | "
            f"{r['failed']} | {r['errors']} | {'approved' if r['review_approved'] else 'rejected'} | "
            f"{round(r['seconds'] / 60, 1)} | {crash} |"
        )
    return "\n".join(lines) + "\n"


async def main(only: list[str]) -> None:
    specs = sorted(SPECS.glob("*.md"))
    if only:
        specs = [p for p in specs if p.stem in only]
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = f"{datetime.now():%Y%m%d_%H%M}"

    rows: list[dict] = []
    for i, path in enumerate(specs, 1):
        print(f"\n===== [{i}/{len(specs)}] {path.stem} =====")
        row = await run_one(path)
        rows.append(row)
        status = f"CRASH {row['error']}" if row["error"] else (
            f"tests_passed={row['tests_passed']} attempts={row['attempts']} "
            f"reviewer={'approved' if row['review_approved'] else 'rejected'}"
        )
        print(f"-> {status} {row['seconds']}s")
        s = summarize(rows)
        (RESULTS / f"eval_{stamp}.json").write_text(json.dumps({"summary": s, "runs": rows}, indent=2))
        (RESULTS / f"eval_{stamp}.md").write_text(to_markdown(rows, s), encoding="utf-8")

    print("\n" + to_markdown(rows, summarize(rows)))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
