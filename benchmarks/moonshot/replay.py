import argparse
from hashlib import sha256
import json
from statistics import median

from bench import ROOT, SEEDS
from cases import make_cases
from sandbox import score


def read_candidate(problem, team, digest):
    path = ROOT / ("starters" if team == "start" else f"pilot/{team}") / f"{problem}.py"
    source = path.read_text(encoding="utf-8")
    if sha256(source.encode()).hexdigest() != digest:
        raise ValueError(f"{path.name} 파일이 실험 당시와 다릅니다.")
    return source


def replay(problem, records):
    sources = {}
    for team in ("start", "standard", "mix"):
        digest = records[team][0]["source_sha256"]
        sources[team] = read_candidate(problem, team, digest)
    cases = make_cases(problem, SEEDS["final"])
    teams = list(sources)
    scores = {team: [] for team in teams}
    repeats = {"visitors": 3, "atlas": 2, "messages": 1}[problem]
    for repeat in range(repeats):
        for team in teams[repeat:] + teams[:repeat]:
            result = score(problem, cases, sources[team])
            if result["score"] is None:
                raise ValueError(f"{problem} {team} 채점 실패 {result}")
            scores[team].append(result["score"])
    for team, values in scores.items():
        previous = median(record["score"] for record in records[team])
        current = median(values)
        print(f"{problem} {team} | 기록 {previous:.3f} | 이번 실행 {current:.3f} | 측정값 {values}")
        if problem != "visitors" and any(value != previous for value in values):
            raise ValueError("같은 입력에서 점수가 달라졌습니다.")


def main():
    report = json.loads((ROOT / "pilot/results.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description="새 작업자를 호출하지 않고 보존한 풀이를 재검사")
    parser.add_argument("problem", choices=report["final"], nargs="?")
    options = parser.parse_args()
    for problem, records in report["final"].items():
        if options.problem is None or options.problem == problem:
            replay(problem, records)


if __name__ == "__main__":
    main()
