from app.agents.state import AgentState
from app.config import settings
from app.tools.sandbox import run_tests_in_sandbox


def tester(state: AgentState) -> dict:
    passed, output = run_tests_in_sandbox(settings.WORKSPACE_DIR)

    lines = output.strip().splitlines()
    summary = lines[-1] if lines else "no output"
    iteration = state["iteration"] + 1
    print(f"[tester] attempt {iteration} (sandboxed): {summary}")

    return {"test_results": output, "tests_passed": passed, "iteration": iteration}