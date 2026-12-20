from langchain_core.tools import tool
from app.agents.llm import get_llm

@tool
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b

llm = get_llm()

# 1. plain streaming
print("STREAM: ", end="", flush=True)
for chunk in llm.stream("Explain what an AI agent is in 2 sentences."):
    print(chunk.content, end="", flush=True)
print("\n")

# 2. streaming with tools: chunks add up into the final tool call
full = None
for chunk in llm.bind_tools([add]).stream("What is 17 + 25? Use the add tool."):
    full = chunk if full is None else full + chunk
print("TOOL CALLS:", full.tool_calls)