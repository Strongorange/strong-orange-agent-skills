import json
import sys
from time import process_time_ns


def measure():
    source, inputs = json.load(sys.stdin)
    scope = {"__name__": "solution"}
    exec(compile(source, "solution.py", "exec"), scope)
    solve = scope["solve"]
    outputs = []
    durations = []
    for payload in inputs:
        original = json.dumps(payload)
        start = process_time_ns()
        output = solve(payload)
        durations.append((process_time_ns() - start) / 1e6)
        if original != json.dumps(payload):
            raise ValueError("원본 입력이 바뀜")
        outputs.append(output)
    json.dump([outputs, durations], sys.stdout, allow_nan=False)


if __name__ == "__main__":
    measure()
