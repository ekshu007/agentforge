from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.events import bus
from app.db.models import Run, Step
from app.db.session import SessionLocal

router = APIRouter()


@router.websocket("/ws/runs/{run_id}")
async def run_events(ws: WebSocket, run_id: str):
    await ws.accept()
    q = bus.subscribe(run_id)
    try:
        async with SessionLocal() as db:
            run = await db.get(Run, run_id)
            steps = (await db.execute(select(Step).where(Step.run_id == run_id).order_by(Step.id))).scalars().all()
        for s in steps:  # catch up a late joiner
            await ws.send_json({"type": "step", "node": s.node, "data": s.data})
        if run:
            await ws.send_json({"type": "status", "status": run.status, "error": run.error})
        while True:
            await ws.send_json(await q.get())
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(run_id, q)
