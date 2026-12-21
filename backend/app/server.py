from contextlib import asynccontextmanager

from dotenv import load_dotenv

from app.config import ROOT

load_dotenv(ROOT / ".env")  # LangSmith vars before LangChain loads

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from sqlalchemy import update  # noqa: E402

from app.api.routes import auth, runs, ws  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import models  # noqa: E402,F401  (registers tables)
from app.db.models import Run  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # checkpoints live in memory, so runs cut off by a restart cannot resume
    async with SessionLocal() as db:
        await db.execute(
            update(Run)
            .where(Run.status.in_(("running", "awaiting_approval")))
            .values(status="interrupted", error="Server restarted before the run finished")
        )
        await db.commit()
    yield
    await engine.dispose()


app = FastAPI(title="AgentForge", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(runs.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
