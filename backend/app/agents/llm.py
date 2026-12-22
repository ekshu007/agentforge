from langchain_ollama import ChatOllama
from app.config import settings


def get_llm(temperature: float = 0, reasoning: bool = False, num_predict: int | None = None):
    if settings.LLM_PROVIDER == "ollama":
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            temperature=temperature,
            num_ctx=8192,
            reasoning=reasoning,
            num_predict=num_predict,  # cap output tokens; None = no cap
        )
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER}")
