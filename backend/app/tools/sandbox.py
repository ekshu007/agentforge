import subprocess
import uuid
from pathlib import Path

IMAGE = "agentforge-sandbox"
TIMEOUT = 120
MAX_OUTPUT = 4000


def run_tests_in_sandbox(workspace: Path) -> tuple[bool, str]:
    """Run pytest on the workspace inside an isolated container. Returns (passed, output)."""
    name = f"af-test-{uuid.uuid4().hex[:8]}"
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--memory", "512m",
        "--cpus", "1",
        "--pids-limit", "128",
        "--read-only",
        "--tmpfs", "/tmp",
        "-v", f"{workspace.resolve()}:/app:ro",
        IMAGE,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
        output = (r.stdout + r.stderr)[-MAX_OUTPUT:]
        return r.returncode == 0, output
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return False, f"Tests timed out after {TIMEOUT}s (possible infinite loop or blocking call)."
