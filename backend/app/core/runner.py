import asyncio

from fastapi.encoders import jsonable_encoder
from langgraph.types import Command

from app.agents.graph import graph
from app.config import settings
from app.core.events import bus
from app.db.models import Run, Step
from app.db.session import SessionLocal

_tasks: set[asyncio.Task] = set()
RESULT_KEYS = ("iteration", "tests_passed", "review_approved", "review_notes", "human_approved", "files")
MAX_FILE_CHARS = 20000


def _clean_workspace() -> None:
    for p in settings.WORKSPACE_DIR.iterdir():
        if p.is_file() and p.name != ".gitkeep":
            p.unlink()


def _read_files(names: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for name in names:
        p = settings.WORKSPACE_DIR / name
        if p.is_file():
            out[name] = p.read_text(encoding="utf-8", errors="replace")[:MAX_FILE_CHARS]
    return out


async def _record(run_id: str, node: str, data: dict) -> None:
    payload = jsonable_encoder(data)
    async with SessionLocal() as db:
        db.add(Step(run_id=run_id, node=node, data=payload))
        await db.commit()
    await bus.publish(run_id, {"type": "step", "node": node, "data": payload})


async def _set_status(run_id: str, status: str, result: dict | None = None, error: str | None = None) -> None:
    async with SessionLocal() as db:
        run = await db.get(Run, run_id)
        run.status = status
        if result is not None:
            run.result = jsonable_encoder(result)
        if error is not None:
            run.error = error
        await db.commit()
    await bus.publish(run_id, {"type": "status", "status": status, "error": error})


async def _stream(run_id: str, graph_input) -> None:
    config = {"configurable": {"thread_id": run_id}}
    async for chunk in graph.astream(graph_input, config, stream_mode="updates"):
        for node, update in chunk.items():
            if node == "__interrupt__":
                await _record(run_id, "human_approval", {"waiting": True, **update[0].value})
                await _set_status(run_id, "awaiting_approval")
                return
            data = dict(update or {})
            if node == "coder":
                data["contents"] = _read_files(data.get("files", []))
            await _record(run_id, node, data)

    state = (await graph.aget_state(config)).values
    result = {k: state.get(k) for k in RESULT_KEYS}
    await _set_status(run_id, "completed" if state.get("human_approved") else "rejected", result)


async def _safe_stream(run_id: str, graph_input) -> None:
    try:
        await _stream(run_id, graph_input)
    except Exception as e:  # a crashed run must never take the server down
        await _set_status(run_id, "failed", error=repr(e)[:2000])


def _spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _tasks.add(task)  # keep a reference so the task is not garbage-collected
    task.add_done_callback(_tasks.discard)


def launch_run(run_id: str, spec: str) -> None:
    _clean_workspace()
    _spawn(_safe_stream(run_id, {"spec": spec, "iteration": 0}))


def launch_resume(run_id: str, approve: bool) -> None:
    _spawn(_safe_stream(run_id, Command(resume="y" if approve else "n")))
