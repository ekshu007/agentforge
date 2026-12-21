from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # C:\dev\agentforge


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    LLM_PROVIDER: str = "ollama"
    OLLAMA_MODEL: str = "qwen3.5:4b"
    WORKSPACE_DIR: Path = ROOT / "workspace"
    DATABASE_URL: str = "postgresql+asyncpg://agentforge:agentforge@127.0.0.1:5433/agentforge"

    JWT_SECRET: str  # required: set in .env
    JWT_EXPIRE_MINUTES: int = 720
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]


settings = Settings()
