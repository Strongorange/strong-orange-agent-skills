# 실행기 연결

- 어댑터: `createSession` 모양과 지킬 것
  - 프레임워크로 만든 에이전트 · 변형 돌리기 · 여러 턴 · 승인 단계
- 케이스 파일: `expect` 의 세 모양, `replyHas`, 실행기가 알아서 하는 검사
- 명령과 결과: 옵션 표, 출력 한 줄, 결과 폴더
  - 다시 채점 · 비교

## 어댑터

실행기는 어댑터 모듈의 `createSession` 하나만 압니다. 회차마다 한 번 부르고, 돌려받은 세션에 케이스의 턴을 차례로 보냅니다.

```js
// adapter.mjs
export async function createSession(setup, info) {
  // setup: 케이스의 `setup` 값(없으면 {}). 가짜 백엔드의 상태를 정하는 데 씀
  // info: { caseName, round }
  const backend = createFakeBackend(setup);          // 회차마다 새로
  let calls = [];
  const agent = createYourAgent({                    // 운영 코드의 진입점 그대로
    backend,
    onToolCall: (tool, args) => calls.push({ tool, args }),
  });
  return {
    async send(say, turn) {                          // turn: 케이스에 적은 그 턴 객체
      calls = [];
      const { reply, usage } = await agent.send(say);
      return { calls, reply, usage };                // calls: [{ tool, args }], reply: 문자열
    },
    async close() {},                                // 선택. 연결 · 임시 파일 정리
  };
}
```

지킬 것:

- **운영 진입점을 부릅니다.** 프롬프트 · tool 정의 · 모델 설정을 어댑터에 다시 적지 않습니다.
- **`calls` 는 턴마다 비웁니다.** 이번 턴에 부른 것만 기대값과 대조됩니다.
- **모델이 낸 결과가 아니면 던집니다.** 연결 실패, 요청 한도, 답이 `max_tokens` 에서 잘림, 요청한 모델과 다른 모델이 답함, 거절(refusal). 실행기는 던져진 오류를 잠깐 기다렸다 다시 시도하고(`--retries`, 기본 2), 그래도 실패하면 그 회차를 "실행 오류"로 따로 셉니다. 이런 것을 빈 답으로 돌려주면 모델이 틀린 것으로 채점됩니다. 반대로 모델이 정상으로 끝냈는데 글이 없는 것은 모델 동작이라 던지지 않고 빈 문자열을 돌려줍니다(실행기가 실패로 채점). 에이전트가 단계 한도까지 tool 만 부르다 끝난 것도 모델 동작입니다. 어댑터가 그 오류를 잡아 그때까지의 `calls` 와 빈 `reply` 를 돌려줍니다.
- **다시 해도 같은 오류에는 `retry: false` 를 붙입니다.** 인증 실패, 없는 모델, 거절, 다른 모델이 답함. `Object.assign(new Error('…'), { retry: false })` 로 던지면 실행기가 다시 시도하지 않습니다.
- **`send` 에 시간 제한을 겁니다.** 실행기는 끝날 때까지 기다리기만 합니다. 제한을 넘으면 던져 실행 오류로 세게 합니다.
- **가짜 백엔드의 값은 고정합니다.** 오늘 날짜 · 난수 · 목록 순서가 회차마다 달라지면 모델과 무관한 흔들림이 생깁니다.

실행기는 어댑터와 케이스 파일을 `import()` 로 읽습니다. 에이전트 코드가 TypeScript 면 그 프로젝트가 쓰는 TS 실행 방법으로 실행기를 돌리거나 빌드 결과를 import 합니다. Node 가 아닌 언어로 짠 에이전트는 아래 HTTP 방식으로 연결합니다.

에이전트가 HTTP 서버로만 열려 있으면 `send` 안에서 그 서버에 요청하고 응답(SSE 라면 이벤트)에서 tool 호출과 답을 모읍니다. 이때 백엔드를 가짜로 바꾸는 방법(테스트용 설정 · 가짜 서버)이 따로 필요합니다.

### 프레임워크로 만든 에이전트

`calls` 와 `reply` 를 꺼내는 방법은 프레임워크마다, 같은 프레임워크도 버전마다 다릅니다. 설치된 버전의 공식 문서에서 아래 넷을 찾은 뒤 어댑터를 씁니다.

- 실행 결과에서 tool 호출을 읽는 방법. 메시지 목록을 돌려주면 이번 턴에 새로 붙은 메시지의 tool 호출만 모으고, 이벤트 스트림을 주면 tool 시작 이벤트를 모읍니다.
- 대화를 이어 가는 방법(대화 id, 대화 저장소). 회차마다 새 대화로 시작해야 합니다.
- 실행 중단과 재개(승인 단계).
- 테스트용으로 바꿔 끼울 수 있는 것(모델 · tool · 저장소).

프레임워크가 자체 테스트 · eval 도구를 주면 그 문서도 읽습니다. 호출 순서 대조처럼 겹치는 부분은 그 도구를 써도 됩니다. 케이스마다 여러 번 돌려 통과율 범위를 내고 실행 오류를 따로 세는 부분은 이 실행기가 맡습니다.

### 변형 돌리기

여러 변경 중 원인을 가릴 때는 운영 코드를 복사해 고치지 말고, 어댑터가 진입점에 바뀐 판을 넘기게 합니다. 환경 변수가 없으면 운영 그대로 돕니다.

```js
import { createYourAgent, SYSTEM_PROMPT, TOOLS } from './agent.mjs';

// NEW_SENTENCE · NEW_TOOL 은 이번에 더한 프롬프트 문장과 tool 이름. 변형 이름을 줬을 때만 그것을 뺀 판으로 돎
const VARIANTS = {
  'no-new-sentence': { system: SYSTEM_PROMPT.replace(NEW_SENTENCE, '') },
  'no-new-tool': { tools: TOOLS.filter((tool) => tool.name !== NEW_TOOL) },
};
const variant = VARIANTS[process.env.EVAL_VARIANT] ?? {};
// ...
const agent = createYourAgent({ backend, onToolCall, ...variant });
```

```bash
EVAL_VARIANT=no-new-sentence node "$SKILL_DIR/scripts/eval-runner.mjs" ... --only='내려간 케이스' --rounds=10 --label=no-new-sentence
```

진입점이 프롬프트 · tool 목록을 인자로 받지 않으면 받도록 고칩니다(기본값은 운영 값).

### 여러 턴

세션이 대화를 기억하므로 케이스의 `turns` 에 턴을 이어 적으면 됩니다. 앞 턴이 실패하면 그 회차는 거기서 끝납니다.

### 승인 · 확인 단계가 있는 에이전트

tool 실행 전에 사용자 승인을 받는 에이전트는 `send` 가 승인 요청에서 멈춥니다. 어댑터가 턴 객체의 값(예: `turn.approve`)을 보고 승인 · 거절을 대신 보내도록 하고, 승인 요청 자체도 `calls` 에 남겨 기대값으로 대조합니다.

## 케이스 파일

```js
// cases.mjs
export const cases = [
  {
    group: '대출',                       // 선택. 요약과 --group 에 쓰임
    name: '책 제목으로 연장 요청',
    setup: { today: '2026-03-10' },      // 선택. createSession 의 첫 인자로 감
    turns: [
      {
        say: '느린 수학 연장해줘',
        expect: [{ tool: 'list_my_loans' }, { tool: 'renew_loan', args: { loanId: 'L-7781' } }],
        replyHas: [/3월 28일/],
        replyHasNot: [/대출 번호를 알려/],
      },
    ],
  },
];
```

`expect` 의 세 모양:

| 모양 | 뜻 |
|---|---|
| `[{ tool, args? }, ...]` | 이 순서로 정확히 이 호출들. `[]` 는 아무 tool 도 부르지 않음 |
| `{ oneOf: [[...], [...]] }` | 적힌 순서들 중 하나와 같으면 통과 |
| `{ only: ['a', 'b'] }` | 이 tool 들만 부름. 횟수 · 순서는 안 봄(안 불러도 통과) |

`expect` 를 안 적으면 호출은 안 보고 답만 봅니다.

`args` 는 적은 키만 대조합니다. 값이 정규식이면 문자열에 대조하고, 배열이면 그중 하나와 같으면 됩니다. 그래서 값이 배열인 인자는 대조하지 못합니다. 숫자 `3` 과 문자열 `"3"` 은 다른 값으로 봅니다.

`replyHas` · `replyHasNot` 은 문자열(포함 여부)이나 정규식의 배열입니다.

`check` 는 직접 쓰는 검사입니다. `check: (record) => 실패 사유 문자열 | null` 이고 `record` 는 `{ say, calls, reply, state }` 입니다. 어댑터가 `send` 결과에 `state`(예: 가짜 백엔드의 예약 목록)를 넣어 주면 그 턴이 끝난 뒤의 상태를 볼 수 있습니다. 예: `check: ({ state }) => (state.holds.includes('b102') ? null : '예약이 백엔드에 없음')`.

실행기가 알아서 하는 검사 둘:

- **빈 답은 실패입니다.** 글 없이 끝난 턴은 `replyHas` 를 안 적어도 "답이 비어 있음"으로 실패합니다. 답 없이 끝나는 것이 맞는 턴(화면 카드만 내는 tool 등)에는 `emptyReplyOk: true` 를 적습니다.
- **`replyHas` 가 그 턴의 질문에도 걸리면 경고합니다.** 질문에 있던 낱말로는 맞는 답과 질문을 되풀이한 답을 못 가립니다.

케이스 이름은 파일 안에서 겹치면 안 됩니다(결과를 이름으로 맞춤).

## 명령과 결과

```bash
node "$SKILL_DIR/scripts/eval-runner.mjs" --cases=cases.mjs --adapter=adapter.mjs --rounds=5 --label=before --out=eval-results/before
```

| 옵션 | 기본 | 뜻 |
|---|---|---|
| `--rounds` | 5 | 케이스마다 돌리는 횟수 |
| `--group` | 전체 | 이 이름의 묶음만(글자 그대로 같아야 함) |
| `--only` | 전체 | 케이스 이름에 대조할 정규식. 묶음 이름에는 대조하지 않음 |
| `--plan` | 끔 | 고른 케이스와 턴 수만 출력하고 끝냄(모델 호출 없음) |
| `--label` | run | 결과에 붙는 이름. `compare.mjs` 의 열 제목 |
| `--out` | `eval-results/<label>` | 결과 폴더 |
| `--concurrency` | 4 | 동시에 돌리는 회차 수. 낮은 요청 한도에서도 도는 값이라, 한도가 넉넉하면 올리고 걸리면 줄임 |
| `--retries` | 2 | 실행 오류를 다시 시도하는 횟수. 2초 · 4초 기다린 뒤 다시 함 |
| `--force` | 끔 | 일부 케이스만 골랐어도 기록이 더 많은 결과 폴더에 덮어씀 |
| `--show` | 끔 | 회차마다 호출과 답을 출력. `--show=fail` 은 통과 못 한 회차만 |
| `--rescore=<폴더>` | 끔 | 그 폴더의 기록을 지금 케이스 파일로 다시 채점. 모델을 안 부르고 `--adapter` 도 필요 없음 |

출력 한 줄: `ok 5/5 [묶음] 이름 · 실제 통과율 57~100%`. 분모는 채점된 회차이고 실행 오류는 `· 실행 오류 N` 으로 따로 붙습니다. 실패한 케이스 아래에는 실패 사유가 횟수와 함께 나옵니다. 제보의 빈도를 말할 때는 범위의 위쪽 끝을 씁니다(8회 중 0회 통과면 "통과율 32% 이하").

결과 폴더:

- `trials.jsonl`: 회차마다 한 줄. 상태(`pass` · `fail` · `error`), 실패 사유, 턴별 말 · 호출 · 답 · 걸린 시간 · 토큰. 회차가 끝날 때마다 덧붙여서 중간에 끊겨도 돌린 만큼 남음
- `summary.json`: 케이스별 통과 · 채점 · 오류 · 턴 수와 합계

같은 결과 폴더로 다시 돌리면 앞 기록을 지우고 새로 씁니다. 회차를 더 쌓으려면 다른 `--label` 로 돌려 `compare.mjs` 의 `+` 로 합칩니다. `--group` · `--only` 로 일부만 골라 기록이 더 많은 폴더에 쓰려 하면 실행기가 멈춥니다.

`trials.jsonl` 한 줄의 모양:

```json
{"label":"before","group":"대출","name":"책 제목으로 연장 요청","round":0,"status":"fail",
 "failure":"1번째 턴 \"느린 수학 연장해줘\": 호출이 기대와 다름: list_my_loans({})","attempts":1,
 "turns":[{"say":"느린 수학 연장해줘","calls":[{"tool":"list_my_loans","args":{}}],"reply":"…","ms":1840,"usage":{"input":1210,"output":96}}]}
```

### 다시 채점

기대값을 고친 뒤 앞서 돌린 실행을 같은 기준으로 맞출 때 씁니다. 앞 턴에서 실패해 뒤 턴이 기록되지 않은 회차가 고친 기대값으로는 앞 턴을 통과하면, 그 회차는 "다시 돌려야 함" 오류로 표시됩니다. 지금 케이스 파일에 없는 케이스의 기록은 결과에서 빠집니다.

```bash
node "$SKILL_DIR/scripts/eval-runner.mjs" --cases=cases.mjs --rescore=eval-results/before --label=before --out=eval-results/before
```

### 비교

```bash
node "$SKILL_DIR/scripts/compare.mjs" eval-results/before eval-results/after
node "$SKILL_DIR/scripts/compare.mjs" eval-results/before eval-results/after+eval-results/after-more   # 같은 상태로 돌린 실행을 합침
```

- 첫 열과 마지막 열의 통과율 범위가 겹치지 않을 때만 ▲ · ▼ 를 붙입니다. 열이 셋 이상이면 가운데에서 내려갔다 돌아온 케이스도 따로 표시합니다.
- 합계는 모든 열에 있는 케이스만 더합니다. 케이스를 추가한 실행과 섞어도 합계가 어긋나지 않습니다.
- `--all` 을 붙이면 차이 없는 케이스도 전부 보여 줍니다.
