from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import get_current_user
from app.core.runner import launch_resume, launch_run
from app.db.models import Run, Step
from app.db.session import SessionLocal

router = APIRouter(prefix="/runs", tags=["runs"], dependencies=[Depends(get_current_user)])
ACTIVE = ("running", "awaiting_approval")


class RunCreate(BaseModel):
    spec: str


class Approval(BaseModel):
    approve: bool


@router.post("", status_code=201)
async def create_run(body: RunCreate):
    async with SessionLocal() as db:
        busy = (await db.execute(select(Run).where(Run.status.in_(ACTIVE)))).scalars().first()
        if busy:
            # one shared workspace and one GPU: one run at a time
            raise HTTPException(409, f"Run {busy.id[:8]} is still {busy.status}")
        run = Run(spec=body.spec, status="running")
        db.add(run)
        await db.commit()
    launch_run(run.id, body.spec)
    return {"id": run.id, "status": run.status}


@router.get("")
async def list_runs():
    async with SessionLocal() as db:
        runs = (await db.execute(select(Run).order_by(Run.created_at.desc()).limit(50))).scalars().all()
    return [{"id": r.id, "status": r.status, "created_at": r.created_at} for r in runs]


@router.get("/{run_id}")
async def get_run(run_id: str):
    async with SessionLocal() as db:
        run = await db.get(Run, run_id)
        if not run:
            raise HTTPException(404, "Run not found")
        steps = (await db.execute(select(Step).where(Step.run_id == run_id).order_by(Step.id))).scalars().all()
    return {
        "id": run.id, "status": run.status, "spec": run.spec,
        "result": run.result, "error": run.error, "created_at": run.created_at,
        "steps": [{"node": s.node, "data": s.data, "at": s.created_at} for s in steps],
    }


@router.post("/{run_id}/approve")
async def approve_run(run_id: str, body: Approval):
    async with SessionLocal() as db:
        run = await db.get(Run, run_id)
        if not run:
            raise HTTPException(404, "Run not found")
        if run.status != "awaiting_approval":
            raise HTTPException(409, f"Run is {run.status}, not awaiting approval")
        run.status = "running"
        await db.commit()
    launch_resume(run_id, body.approve)
    return {"id": run_id, "status": "running"}
