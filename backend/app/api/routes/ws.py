from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.events import bus
from app.core.security import decode_access_token
from app.db.models import Run, Step
from app.db.session import SessionLocal

router = APIRouter()


@router.websocket("/ws/runs/{run_id}")
async def run_events(ws: WebSocket, run_id: str, token: str | None = None):
    if not token or not decode_access_token(token):
        await ws.close(code=1008)  # policy violation: not logged in
        return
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
