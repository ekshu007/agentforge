from langchain_core.exceptions import OutputParserException
from pydantic import ValidationError

from app.agents.llm import get_llm


def invoke_structured(schema, messages, attempts: int = 3, num_predict: int = 1024):
    """Ask for structured output, retrying on empty or invalid JSON.

    Small models in JSON mode sometimes emit only whitespace until they hit the
    length limit. The cap makes that fail fast, and each retry raises the
    temperature slightly so the model does not repeat the same bad output.
    """
    last_error: Exception | None = None
    for i in range(attempts):
        llm = get_llm(temperature=0.3 * i, num_predict=num_predict)
        try:
            result = llm.with_structured_output(schema, method="json_schema").invoke(messages)
            if result is not None:
                return result
            last_error = OutputParserException(f"{schema.__name__}: empty output")
        except (OutputParserException, ValidationError) as e:
            last_error = e
        print(f"[structured] {schema.__name__} output invalid (try {i + 1}/{attempts})")
    raise last_error
