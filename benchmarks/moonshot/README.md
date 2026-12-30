# 정석 두 명과 정석 한 명·문샷 한 명을 비교하는 방법

같은 문제를 두 팀에 줍니다. 예를 들어 방문 기록이 `[[2, "가"], [2, "가"], [7, "나"]]`이고 질의가 `[[2, 7, 2], [2, 8, 1]]`이면 답은 `[1, 2]`입니다. 첫 구간에는 두 번 이상 온 사람이 한 명이고, 두 번째 구간에는 한 번 이상 온 사람이 두 명입니다. 두 팀 모두 모든 답을 맞힌 뒤에 실행 시간을 비교합니다.

[첫 실험 결과](pilot/README.md) · [난도 확인에서 멈춘 두 번째 실험](repeat-plan.md) · [실행 전에 정한 기준](plan.md) · [연구와 도구](research.md) · [문샷 스킬](../../skills/moonshot/SKILL.md)

## 기존 결과를 다시 확인하기

Python 3.12와 Docker를 쓰는 환경에서 저장소 루트 기준으로 실행합니다. 아래 명령은 새 모델을 호출하지 않습니다. 첫 실행에는 Python 이미지를 내려받을 수 있습니다.

```sh
cd benchmarks/moonshot
python3 -B -m unittest -v
python3 -B replay.py
```

`replay.py visitors`처럼 문제를 지정해도 됩니다. `messages`는 일치한 명령 수, `visitors`는 CPU 시간의 중앙값(ms), `atlas`는 면적 사용률(%)을 출력합니다. 처리 시간은 기기와 부하에 따라 달라집니다. 같은 기기에서 함께 측정한 시작 코드와 비교하세요.

## 새 비교 실험

먼저 병렬 인원과 라운드 수를 승인받습니다. 첫 실험과 같은 구성은 최대 24회입니다. 아래 명령은 작업자를 부르지 않고 파일을 준비하고 채점합니다. 모델 사용량은 새 작업자에게 실제로 일을 맡길 때 발생합니다.

### 1. 시작 코드와 조건 고정

```sh
python3 -B bench.py score messages
python3 -B bench.py score visitors
python3 -B bench.py score atlas
```

코드, 시드, CPU와 메모리 한도, 모델, 작업 시간을 먼저 기록합니다. 이번에 공개한 문제를 새 실험에 다시 쓸 때는 정답 코드가 포함된 저장소를 작업자에게 통째로 주지 않습니다. 규칙을 다듬을 때 본 적이 없는 문제와 새 입력도 따로 마련합니다.

### 2. 서로 독립된 작업 폴더 준비

아래는 메시지 문제의 첫 라운드 예시입니다. 시작 수치는 방금 확인한 결과로 바꿉니다. 같은 팀의 두 작업자는 함께 시작합니다. 두 팀은 한 팀씩 실행합니다.

```sh
trial=$(mktemp -d)
python3 -B bench.py prepare messages standard-1 "$trial/a1" --baseline '128개 중 8개 일치'
python3 -B bench.py prepare messages standard-2 "$trial/a2" --baseline '128개 중 8개 일치'
python3 -B bench.py prepare messages standard-1 "$trial/b1" --baseline '128개 중 8개 일치'
python3 -B bench.py prepare messages moonshot "$trial/b2"
```

각 작업자에게 지정한 폴더만 알려 주고 `TASK.md` 전체를 읽어 수행하도록 합니다. 문샷은 부모 대화와 이전 세션을 전달하지 않습니다. 작업자마다 `solution.py`만 고치고 `python3 -B check.py messages`로 확인합니다. 폴더를 나눠도 운영체제의 읽기 권한까지 제한되지는 않습니다. 프로세스 목록에도 다른 작업자의 명령이 보입니다. 첫 실험에서 한 번 있었던 일입니다. 엄격한 분리가 필요하면 각 폴더만 보이는 별도 실행 환경을 사용하세요.

### 3. 후보를 고르고 다음 라운드 판단

소스와 공개 검사 변경 여부를 직접 확인합니다. 최종 채점용 입력은 이 단계에서 쓰지 않습니다.

```sh
python3 -B bench.py score messages "$trial/a1/solution.py" "$trial/a2/solution.py"
python3 -B bench.py score messages "$trial/b1/solution.py" "$trial/b2/solution.py"
```

후보별로 JSON 한 줄이 파일 순서대로 나옵니다. `accepted`가 참이면 해당 팀은 끝냅니다. 모두 미달이면 `prepare`에 `--start`로 같은 팀에서 고른 코드 경로를, `--feedback`으로 재사용할 아이디어와 실패 원인을 전달합니다. 문샷에 보낼 문장과 코드에 현재 수치나 채택선이 남지 않았는지 사람이 다시 확인합니다. 작업을 마친 뒤 보존할 후보와 측정 기록을 복사하고 이번 실험의 임시 폴더만 정리합니다.

### 4. 선택을 바꾸지 않고 새 입력으로 확인

아래는 각 팀의 첫 번째 후보를 골랐다고 가정한 예시입니다. 시작 코드도 같은 입력으로 다시 잽니다.

```sh
python3 -B bench.py score messages starters/messages.py "$trial/a1/solution.py" "$trial/b1/solution.py" --split final
```

후보는 읽기 전용 컨테이너에서 실행합니다. 외부 네트워크와 호스트 파일을 연결하지 않습니다. 입력과 소스만 보내고 정답과 점수 계산은 호스트에 둡니다. 시간 측정은 후보와 같은 Python 프로세스에서 하므로 소스 검토도 필요합니다. 출처를 신뢰할 수 없는 코드를 검증 없이 실행하지 마세요.

## 이 실험에서 구분할 수 있는 것

- 같은 인원으로 정석 한 명의 역할을 바꿨을 때 팀이 고른 답과 사용량이 어떻게 달라지는지 확인합니다.
- 같은 팀이 앞선 풀이를 이어받았을 때 개선이 있었는지 확인합니다. 같은 시간 동안 혼자 다시 시도했을 때의 결과는 별도 실험이 필요합니다.
- 역할 지시문은 [실험 때 쓴 문구](briefs.md)에서 읽습니다. 지금 스킬은 실험 뒤에 짧게 고쳐 써서 문구가 다르고, 고친 문구로는 아직 실험하지 않았습니다. 사용자의 자연어만 보고 스킬을 알아서 선택하는지, 다른 모델도 같은 성과를 내는지까지 평가하지는 않습니다.
