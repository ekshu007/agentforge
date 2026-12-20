from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # C:\dev\agentforge

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    LLM_PROVIDER: str = "ollama"
    OLLAMA_MODEL: str = "qwen3.5:4b"
    WORKSPACE_DIR: Path = ROOT / "workspace"

settings = Settings()