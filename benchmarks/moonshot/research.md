# 문샷 효과를 확인하는 방법

두 명이 같은 문제를 풀 때 한 명에게 높은 목표만 알려 주면 결과가 달라지는지 확인합니다. 예를 들어 정석 두 명이 만든 집계 코드가 40ms, 정석 한 명과 문샷 한 명이 만든 코드가 25ms 걸렸다고 가정합니다. 두 코드가 처음 보는 입력에서 같은 답을 냈는지, 각 팀이 얼마나 오래 작업했고 토큰을 얼마나 썼는지까지 봐야 어느 쪽을 쓸지 판단할 수 있습니다.

## 선행 연구에서 확인한 내용

| 확인할 점 | 연구에서 관찰한 결과 | 이번 설계에 반영한 내용 |
|---|---|---|
| 시도 횟수만 늘려도 풀리는가 | [Large Language Monkeys](https://arxiv.org/abs/2407.21787)에서 후보 수가 늘수록 하나라도 정답을 낸 문제의 비율이 높아짐 | 정석 팀도 두 명에게 다른 가설을 주고 더 좋은 후보를 고름 |
| 중간 결과를 공유하면 항상 유리한가 | [Park 외, 표 3](https://arxiv.org/html/2609.21032v1)에서 Terminal-Bench 89문제의 평균은 단독 52.53%, 독립 두 번 중 한 번 이상 성공 62.36%, 협업 두 명 60.67%였음. 협업 쪽은 최종 결과가 하나였고 반복 수도 적었음 | 팀을 꾸린 효과와 후보를 여러 개 낸 효과를 구분함. 한 팀 안에서 다음 라운드에만 확인한 근거를 전달함 |
| 높은 목표를 주면 더 좋은 풀이를 찾는가 | [SWE-fficiency, 그림 8·9 및 4.2절](https://arxiv.org/html/2511.06090v1)에서 한 pandas 문제는 에이전트가 2.3배, 전문가가 20.5배 개선함. 다른 문제에서는 에이전트가 1.98배, 전문가가 1.38배 개선함 | 작은 개선에서 멈추는 사례와 다른 풀이가 이기는 사례를 모두 기록함. 두 목표를 다르게 준 효과는 별도 검증이 필요함 |
| 팀이 더 빠르면 비용도 적은가 | [Paradigm 3](https://www.paradigm3.org/research/swarms/)는 같은 총 토큰 예산에서 팀이 일찍 끝나도 점수가 낮아질 수 있다고 보고함 | 작업자가 쓴 시간, 입력·출력 토큰, 완성한 코드의 성능을 분리함 |
| 측정 환경의 영향은 어느 정도인가 | [Anthropic 인프라 연구](https://www.anthropic.com/research/infrastructure-noise)에서 Terminal-Bench의 자원 설정만으로 6%p 차이가 관찰됨. [Chen 외](https://arxiv.org/abs/2607.01211)는 실행 장비에 따라 기준 코드의 개선 폭도 달라진다고 보고함 | 같은 이미지와 CPU·메모리 한도로 한 번에 한 후보만 채점함 |
| 정답을 고르는 기준은 믿을 만한가 | [OpenAI의 SWE-bench 점검](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)에서 테스트가 다른 정답을 거부하거나 이미 알려진 풀이가 노출되는 문제가 발견됨 | 구현 모양 대신 결과를 검사하고 작업자에게 다음 입력이나 수정 이력을 제공하지 않음 |

이 연구들은 커뮤니티 글의 조합 전체를 검증하지 않았습니다. 특히 높은 숫자, 기존 점수 비공개, 역할별 지시문, 도달 불가 판단 직후 중단을 한꺼번에 바꾸면 어떤 항목이 영향을 줬는지 구분하기 어렵습니다.

## 공개된 결과를 다시 집계한 예

[SkillsBench의 원자료](https://github.com/benchflow-ai/skillsbench-trajectories/blob/37484902dabffa24e91fac710ddcb90395fc5114/website-data/results-registry.json)에서 `model`이 `Codex (GPT-5.5)`인 행만 골랐습니다. 87문제마다 일반 스킬 사용 여부에 따라 세 번씩 실행한 결과입니다. [논문](https://arxiv.org/abs/2602.12670)의 초기 문제 구성과 달라서 아래 숫자는 이 파일만 기준으로 계산했습니다.

| 채점 기준 | 스킬을 썼을 때 상승 | 동일 | 하락 |
|---|---:|---:|---:|
| 만점을 받은 횟수 `perfectCount` | 28 | 55 | 4 |
| 부분 점수를 포함한 평균 `score` | 31 | 52 | 4 |

`civ6-adjacency-optimizer`에서 평균은 0점에서 95점으로 올랐지만 두 조건 모두 만점은 없었습니다. 이 차이 때문에 이번 실험은 필수 조건 통과와 연속 점수를 따로 기록합니다. 이 표는 일반 스킬의 결과입니다.

## 이 저장소에서 다시 확인한 과거 오류

수정 뒤 테스트를 수정 전후 코드에 각각 세 번 적용했습니다. 세 번 모두 같은 결과였습니다. 아래는 테스트가 오류를 구분하는지 확인한 기록이며 새 작업자의 성적과 구별합니다.

| 검사 | 수정 전 | 수정 후 | 확인한 범위 |
|---|---:|---:|---|
| [커밋과 PR](https://github.com/Strongorange/strong-orange-agent-skills/blob/46989bde69b7ccd307a2ba15862218c7fe9746ef/skills/tone-fix/hooks/commit-pr-lint.py#L133-L150) | 10/13 | 13/13 | `ad8ef27`와 `46989bd`에서 확인 명령, 여러 줄 본문, 과거형 검사 |
| [문서와 주석](https://github.com/Strongorange/strong-orange-agent-skills/blob/46989bde69b7ccd307a2ba15862218c7fe9746ef/skills/tone-fix/hooks/comment-lint.py#L144-L169) | 18/21 | 21/21 | 같은 두 버전에서 본문·표·제목의 종결 검사 |
| [OpenCode 연동](https://github.com/Strongorange/strong-orange-agent-skills/blob/8df4e784ad2232083ef25b3b78fae7d0b4dcb8f4/skills/tone-fix/adapters/opencode.test.mjs) | 모듈 로드 실패 | 6/6 | `93116c0`와 `8df4e78`에서 저장소의 모의 이벤트 테스트 실행. 실제 서비스 연결은 제외 |

## 실험을 확장할 때 쓸 도구

- [OpenAI의 스킬 평가 예시](https://developers.openai.com/blog/eval-skills)처럼 스킬을 골랐는지와 결과가 합격했는지를 따로 봅니다. [Codex 비대화식 실행 문서](https://learn.chatgpt.com/docs/non-interactive-mode)의 `codex exec --json`으로 실행 기록과 사용량을 받을 수 있습니다. 이 기기에서 Codex CLI 0.180.0의 옵션을 확인했습니다.
- [Claude Code의 플러그인 평가](https://code.claude.com/docs/en/plugin-evals)는 스킬을 켜고 끄는 비교에 쓸 수 있습니다. 이 기기에서 Claude Code 2.1.358의 `claude plugin eval --help`를 확인했습니다. 문샷 한 명의 추가 효과를 보려면 같은 인원의 정석 팀도 따로 실행해야 합니다.
- [Harbor의 별도 검증 환경](https://docs.harborframework.com/tasks/verifier)은 여러 저장소로 확장할 때 유용합니다. 이번 세 문제는 [Docker 실행 옵션](https://docs.docker.com/reference/cli/docker/container/run/)으로 후보와 입력만 컨테이너에 보내고 호스트에서 정답을 검사합니다.
- [AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)와 [GEPA](https://arxiv.org/abs/2507.19457)처럼 앞선 실행에서 무엇이 실패했는지 근거를 남깁니다. 스킬 문구를 바꿀 때는 개발 문제와 평가 문제를 분리하고 한 번에 한 규칙씩 변경합니다.

## 후속 실험에서 답할 질문

1. 정석 두 명 또는 문샷을 섞은 두 명이 같은 총사용량을 받은 한 명보다 나은가.
2. 문샷 담당자에게 높은 목표를 그대로 주되 기존 성적도 알려 주면 어떻게 달라지는가.
3. 같은 횟수로 새로 시작하는 조건과 앞 라운드의 코드를 공유하는 조건 중 어느 쪽이 나은가.
4. 초반에 불가능하다고 판단한 작업자가 확인 가능한 시도도 남기지 못하는가.
5. 한 번이라도 해결한 비율과 매번 해결한 비율이 얼마나 다른가. [Anthropic의 에이전트 평가 지침](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)처럼 각 조건을 새 세션에서 독립 반복해 두 수치를 함께 확인합니다.

이번에는 문제당 팀별 한 번만 실행합니다. 더 넓은 결론을 내려면 처음 본 문제를 추가하고, 문제별로 조건 순서를 섞고, 동일 조건 반복에서 관찰한 변동 폭과 함께 보고해야 합니다.
