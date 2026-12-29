import json
from pathlib import Path
import subprocess
from uuid import uuid4

from cases import evaluate


IMAGE = "python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76"


def run_candidate(source, inputs):
    name = f"moonshot-{uuid4().hex}"
    runner = Path(__file__).with_name("worker.py").read_text(encoding="utf-8")
    command = [
        "docker", "run", "--name", name, "--rm", "-i", "--network", "none",
        "--read-only", "--memory", "256m", "--memory-swap", "256m", "--cpus", "1",
        "--pids-limit", "32", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--user", "65534:65534", IMAGE, "python", "-I", "-B", "-c", runner,
    ]
    try:
        completed = subprocess.run(command, input=json.dumps([source, inputs]), capture_output=True,
                                   text=True, timeout=30)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "container", "rm", "--force", name], capture_output=True, timeout=15)
        raise TimeoutError("후보 실행이 30초를 넘음") from None
    if completed.returncode in (125, 126, 127):
        raise RuntimeError(f"Docker 실행 실패\n{completed.stderr[-500:]}")
    if completed.returncode:
        raise ValueError(f"후보 실행 실패({completed.returncode})\n{completed.stderr[-300:]}")
    outputs, durations = json.loads(completed.stdout)
    return outputs, durations


def score(problem, cases, source):
    inputs = [payload for payload, _ in cases]
    try:
        outputs, durations = run_candidate(source, inputs)
        result = evaluate(problem, cases, outputs, durations)
    except (TimeoutError, ValueError, TypeError) as error:
        return {"score": None, "accepted": False, "error": str(error)}
    result["cpu_ms"] = durations if problem != "messages" else [sum(durations)]
    return result
