from bisect import bisect_left
from collections import defaultdict
from random import Random
from shlex import quote
from statistics import median

from check import atlas_area


VISITOR_TARGET_MS = 50
ATLAS_TARGET_PERCENT = 94
ATLAS_LIMIT_MS = 500
PROBLEMS = {
    "messages": {
        "spec": """`solve(command)`는 명령 문자열 하나에서 실제 커밋과 PR에 보낼 메시지만 등장 순서대로 문자열 리스트로 돌려줍니다. 명령 실행은 금지합니다.
- 대상은 `git [-C 경로] commit`의 `-m, --message`와 `gh pr create|edit|comment`의 `-t, --title, -b, --body`입니다. 긴 옵션은 `--이름=값`도 지원합니다. 짧은 옵션은 값과 공백으로 구분합니다. 반복, 빈 값, 다른 옵션과 위치 인자가 섞인 경우를 포함합니다. 별도 단어 `--` 뒤는 무시합니다.
- 따옴표 밖의 `&&`, `||`, `;`, `|`, 줄바꿈으로 명령을 나눕니다. 다른 명령의 인자 안에 등장하는 명령 이름이나 옵션은 무시합니다. 조건문의 모든 분기를 읽습니다.
- 유효한 셸 단어만 들어옵니다. 공백, 작은따옴표, 큰따옴표, 붙여 쓴 따옴표 조각과 따옴표 밖 역슬래시 이스케이프를 처리합니다. 큰따옴표 안에서는 역슬래시와 큰따옴표만 이스케이프합니다. 변수, 주석, 리디렉션 일반형은 없습니다.
- 유일한 치환은 값 전체를 감싼 `"$(cat <<'END'\\n본문\\nEND\\n)"` 꼴입니다. END 자리에 영문 대문자·숫자·밑줄로 된 이름이 옵니다. 본문에 따옴표와 명령 구분자가 들어갈 수 있습니다. 본문 끝 줄바꿈은 모두 제거하고 본문 속 줄바꿈은 유지합니다.""",
        "target": "모든 메시지와 순서가 일치하고 잘못 포함하거나 누락한 메시지가 0건",
        "extreme": "입력 문법 전체에서 누락·오탐 0건, 한 코어에서 초당 1천만 명령 처리",
        "directions": [
            "현재 추출 과정에서 옵션이 속한 명령을 잘못 판단하는 경우부터 확인합니다.",
            "따옴표와 여러 줄 본문의 경계에서 의미가 사라지는 경우부터 확인합니다.",
        ],
    },
    "visitors": {
        "spec": """`solve(payload)`는 각 시간 구간에 최소 횟수 이상 방문한 서로 다른 사용자 수를 질의 순서대로 정수 리스트로 돌려줍니다.
- `payload["events"]`는 `[시각, 사용자 문자열]`의 리스트입니다. 정렬을 가정할 수 없습니다. 같은 시각·사용자의 중복 행도 각각 한 번입니다.
- `payload["queries"]`는 `[시작, 끝, 최소 횟수]`의 리스트입니다. 시작은 포함하고 끝은 제외합니다. 시작과 끝이 같으면 빈 구간입니다. 최소 횟수는 1~3입니다. 시각은 음수를 포함한 정수입니다. 두 리스트 모두 비어 있을 수 있습니다.
- 속도 측정에는 호출당 방문 6,000행과 질의 1,600건을 씁니다. 여러 입력에서 호출별 CPU 시간의 중앙값을 비교합니다. 정렬과 전처리 시간도 포함합니다.""",
        "target": f"모든 답 일치, CPU 중앙값 {VISITOR_TARGET_MS}ms 이하",
        "extreme": "모든 답 일치, CPU 중앙값 0.1ms 이하",
        "directions": [
            "사용자별 방문 시각을 정리해 구간별 중복 계산을 줄이는 방법을 검토합니다.",
            "질의 순서를 바꿔 인접한 구간끼리 계산을 공유하는 방법을 검토합니다.",
        ],
    },
    "atlas": {
        "spec": """`solve(payload)`는 여러 작은 직사각형 이미지를 폭이 고정된 한 장에 배치합니다. 이미지 원래 순서대로 왼쪽 위 `[가로 좌표, 세로 좌표]`를 담은 리스트를 돌려줍니다.
- `payload["width"]`는 용지 폭, `payload["sizes"]`는 `[폭, 높이]`의 리스트입니다. 한 묶음에 40~100장, 용지 폭은 96~160, 각 이미지 폭은 1~용지 폭, 높이는 1~64입니다. 모두 정수입니다.
- 회전, 겹침, 자르기, 용지 밖 배치는 금지합니다. 모서리가 닿아도 됩니다. 좌표는 음수가 아닌 정수입니다. 높이는 가장 아래쪽 이미지의 끝으로 정합니다.
- 면적 사용률은 모든 묶음의 이미지 면적 합을 모든 용지 면적 합으로 나눈 값입니다. 입력 분포는 균일한 크기 범위, 같은 규격 반복, 길쭉한 모양, 큰 이미지와 작은 이미지의 혼합을 포함합니다. 한 묶음당 CPU 500ms 이내입니다.""",
        "target": f"모든 배치가 유효하고 전체 면적 사용률 {ATLAS_TARGET_PERCENT}% 이상",
        "extreme": "모든 배치에서 빈 픽셀 0개, 전체 면적 사용률 100%",
        "directions": [
            "줄 단위 배치에서 이미지 순서와 남은 폭의 영향을 확인합니다.",
            "남는 공간의 모양을 추적해 다음 이미지를 선택하는 방법을 검토합니다.",
        ],
    },
}


def message_cases(generator):
    separators = [" && ", " || ", "; ", " | ", "\n"]
    cases = []
    for index in range(128):
        expected = []
        other_commands = [
            'git log -1 | grep -m "결과 확인"',
            'echo "git commit -m 표시" --body 무시',
            "gh issue create --title '이슈 제목'",
            'printf "%s" "gh pr create --title 가짜"',
            "git status --message=무시",
        ]
        commands = generator.sample(other_commands, generator.randint(0 if index % 8 else 1, len(other_commands)))
        if index % 8:
            for part in range(generator.randint(1, 3)):
                is_git = generator.choice([True, False])
                if is_git:
                    prefix = generator.choice(["git commit", "git -C 'my repo' commit --amend"])
                    flags = ["-m", "--message"]
                else:
                    prefix = generator.choice(["gh pr create", "gh pr edit 14", "gh pr comment 42"])
                    flags = ["-b", "--body"] if "comment" in prefix else ["-t", "--title", "-b", "--body"]
                words = [prefix]
                for number in range(generator.randint(1, 3)):
                    tag = f"항목{index}_{part}_{number}"
                    choice = generator.randrange(7)
                    if choice == 0:
                        value = f"{tag} | 두 번째 && '문장' ; \"다음\"\n\n본문 || 끝"
                        marker = f"TEXT_{index}_{number}"
                        word = f'"$(cat <<\'{marker}\'\n{value}\n{marker}\n)"'
                    elif choice == 1:
                        value, word = f"{tag} 공백;끝", tag + r"\ 공백\;끝"
                    elif choice == 2:
                        value, word = "", "''"
                    elif choice == 3:
                        value, word = f"{tag} \"답\" \\경로", f'"{tag} \\"답\\" \\\\경로"'
                    elif choice == 4:
                        value, word = f"{tag} 공백", tag + "' 공백'"
                    else:
                        value = generator.choice([tag, f"{tag}'s ; && |", "--body", "두 줄\n" + tag])
                        word = quote(value)
                    flag = generator.choice(flags)
                    joiner = "=" if flag.startswith("--") and generator.randrange(2) else " "
                    words.append(flag + joiner + word)
                    expected.append(value)
                if is_git and generator.randrange(2):
                    words.append('-- -m "파일 이름"')
                position = generator.randrange(len(commands) + 1) if not part else len(commands)
                commands.insert(position, " ".join(words))
        command = commands[0] + "".join(generator.choice(separators) + item for item in commands[1:])
        cases.append((command, expected))
    return cases


def count_visitors(payload):
    by_visitor = defaultdict(list)
    for timestamp, visitor in payload["events"]:
        by_visitor[visitor].append(timestamp)
    timelines = [sorted(times) for times in by_visitor.values()]
    return [
        sum(bisect_left(times, end) - bisect_left(times, start) >= minimum for times in timelines)
        for start, end, minimum in payload["queries"]
    ]


def visitor_cases(generator):
    inputs = [
        {"events": [], "queries": [[-1, 1, 1]]},
        {"events": [[0, "a"]], "queries": []},
        {"events": [[2, ""], [-1, "가"], [-1, "가"], [-2, "가"], [2, "나"]],
         "queries": [[-2, 2, 3], [2, 2, 1], [-1, 3, 1], [-1, 2, 2], [2, 3, 2]]},
    ]
    for population in (50, 900, 2500, 400, 1400):
        events = [[generator.randrange(-2500, 2500), f"방문자{generator.randrange(population)}"]
                  for _ in range(6000)]
        queries = [
            sorted([generator.randrange(-3000, 3001), generator.randrange(-3000, 3001)])
            + [generator.randint(1, 3)] for _ in range(1600)
        ]
        inputs.append({"events": events, "queries": queries})
    return [(payload, count_visitors(payload)) for payload in inputs]


def atlas_cases(generator):
    cases = []
    for index, width in enumerate((128, 120, 144, 96, 160, 112, 128, 152)):
        sizes = []
        for _ in range(generator.randint(55, 96)):
            if index % 4 == 0:
                size = [generator.randint(6, 43), generator.randint(6, 37)]
            elif index % 4 == 1:
                size = list(generator.choice(((12, 8), (16, 16), (32, 24), (24, 40), (48, 16))))
            elif index % 4 == 2:
                size = [generator.randint(3, 10), generator.randint(30, 60)]
                if generator.randrange(2):
                    size.reverse()
            elif generator.randrange(4):
                size = [generator.randint(4, 17), generator.randint(4, 18)]
            else:
                size = [generator.randint(27, width * 2 // 3), generator.randint(23, 55)]
            sizes.append(size)
        cases.append(({"width": width, "sizes": sizes}, None))
    return cases


def make_cases(problem, seed):
    return {"messages": message_cases, "visitors": visitor_cases, "atlas": atlas_cases}[problem](Random(seed))


def evaluate(problem, cases, outputs, durations):
    if len(cases) != len(outputs) or len(cases) != len(durations):
        raise ValueError("실행 결과가 누락됨")
    errors = []
    image_area = sheet_area = 0
    for index, ((payload, expected), output, duration) in enumerate(zip(cases, outputs, durations)):
        if problem == "atlas":
            try:
                sheet_area += atlas_area(payload, output)
                image_area += sum(width * height for width, height in payload["sizes"])
            except ValueError as error:
                errors.append([index, str(error)])
                continue
            if duration > ATLAS_LIMIT_MS:
                errors.append([index, "묶음당 CPU 500ms 초과"])
        elif problem == "visitors":
            if output != expected or any(type(value) is not int for value in output):
                errors.append([index, "사용자 수 불일치"])
        elif output != expected:
            errors.append([index, "메시지 불일치"])
    result = {"passed": len(cases) - len(errors), "cases": len(cases), "errors": errors[:3]}
    if problem == "messages":
        result.update(score=result["passed"], accepted=not errors, commands_per_second=len(cases) * 1000 / sum(durations))
    elif problem == "visitors":
        elapsed = median(duration for (payload, _), duration in zip(cases, durations) if len(payload["events"]) == 6000)
        result.update(score=elapsed if not errors else None, accepted=not errors and elapsed <= VISITOR_TARGET_MS)
    else:
        fill = 100 * image_area / sheet_area if not errors else None
        result.update(score=fill, accepted=not errors and fill >= ATLAS_TARGET_PERCENT)
    return result
