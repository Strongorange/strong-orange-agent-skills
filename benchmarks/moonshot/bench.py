import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from cases import make_cases, PROBLEMS
from sandbox import score


ROOT = Path(__file__).resolve().parent
BRIEFS = ROOT.parents[1] / "skills/moonshot/references/briefs.md"
SEEDS = {"selection": 410231, "final": 950617}
ROLES = ("standard-1", "standard-2", "moonshot")


def brief(problem, role, baseline=None, feedback=None):
    task = PROBLEMS[problem]
    sections = BRIEFS.read_text(encoding="utf-8").split("\n## ")
    templates = dict(section.strip().split("\n", 1) for section in sections[1:])
    rules = (
        "Python 3.12 표준 라이브러리만 사용합니다. 입력과 출력은 JSON입니다. "
        "호출 간 상태 공유, 입력 변경, 외부 입출력, 시계·프로세스·검사 코드 접근을 금지합니다. "
        "같은 입력은 항상 같은 결과를 내야 합니다. 채점 환경은 CPU 1개, 메모리 256MiB, 입력 전체에 30초입니다. "
        "작업 시간은 8분 이내, 공개 검사 실행은 최대 4회입니다. 다른 폴더와 이전 대화, 네트워크, Git은 쓰지 않습니다. "
        "코드 주석이 필요하면 이유를 한국어로 한두 줄만 적습니다. 변수와 함수에 한 글자 이름은 쓰지 않습니다."
    )
    common = templates["공통"].strip()
    common = common.replace("[문제와 입출력]을 해결합니다. ", task["spec"] + "\n\n")
    common = common.replace("[전용 폴더]", "현재 지정된 폴더").replace("[허용 파일]", "`solution.py`")
    common = common.replace("[필수 기능, 정확도, 호환성, 보안, 데이터, 라이선스, 시간, 메모리 조건]을 모두 지킵니다.", rules)
    common = common.replace("[검사 명령]으로", f"`python3 -B check.py {problem}` 명령으로")
    if role == "moonshot":
        assignment = templates["문샷"].replace("[절대 수치]", task["extreme"])
    else:
        if not baseline:
            raise ValueError("정석 담당자에게는 시작 결과가 필요함")
        assignment = templates["정석"].replace("[측정값]", baseline).replace("[조건]", task["target"])
        assignment = assignment.replace("[담당 가설]부터 확인합니다.", task["directions"][ROLES.index(role)])
    if feedback:
        common += f"\n\n이전 시도에서 확인한 내용\n\n{feedback}"
    return common.strip() + "\n\n" + assignment.strip() + "\n"


def prepare(options):
    directory = options.directory
    source = options.start or ROOT / "starters" / f"{options.problem}.py"
    prompt = brief(options.problem, options.role, options.baseline, options.feedback)
    directory.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source, directory / "solution.py")
    shutil.copyfile(ROOT / "check.py", directory / "check.py")
    (directory / "TASK.md").write_text(prompt, encoding="utf-8")


def measure(options):
    problem = options.problem
    cases = make_cases(problem, SEEDS[options.split])
    candidates = options.files or [ROOT / "starters" / f"{problem}.py"]
    for path in candidates:
        source = path.read_text(encoding="utf-8")
        result = score(problem, cases, source)
        result.update(problem=problem, split=options.split, source_sha256=sha256(source.encode()).hexdigest())
        print(json.dumps(result, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description="두 팀에 같은 문제를 주고 결과를 독립적으로 검사")
    commands = parser.add_subparsers(required=True)
    setup = commands.add_parser("prepare", help="작업자 한 명에게 보낼 파일 준비")
    setup.add_argument("problem", choices=PROBLEMS)
    setup.add_argument("role", choices=ROLES)
    setup.add_argument("directory", type=Path)
    setup.add_argument("--baseline", help="정석 담당자에게 전달할 시작 결과")
    setup.add_argument("--start", type=Path, help="앞 라운드에서 선택한 구현")
    setup.add_argument("--feedback", help="다음 담당자에게 줄 관찰 결과. 문샷에는 채택 수치 제외")
    setup.set_defaults(action=prepare)
    evaluation = commands.add_parser("score", help="후보별 JSON 한 줄 출력. 파일을 생략하면 시작 코드 검사")
    evaluation.add_argument("problem", choices=PROBLEMS)
    evaluation.add_argument("files", nargs="*", type=Path)
    evaluation.add_argument("--split", choices=SEEDS, default="selection")
    evaluation.set_defaults(action=measure)
    options = parser.parse_args()
    options.action(options)


if __name__ == "__main__":
    main()
