#!/usr/bin/env node
// 에이전트 eval 실행기. 케이스마다 N회 돌려 tool 호출과 답을 기대값에 대조하고 통과 횟수를 냄.
// 의존성 없음(Node 20+). 에이전트는 어댑터 모듈이 연결함: references/tool-runner.md
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

import { interval, percent } from './stats.mjs';

const stop = (message) => {
  console.error(message);
  process.exit(2);
};
const KNOWN = ['cases', 'adapter', 'rounds', 'group', 'only', 'label', 'out', 'concurrency', 'retries', 'show', 'plan', 'rescore', 'force', 'help'];
const USAGE = [
  '사용법: eval-runner.mjs --cases=<cases.mjs> --adapter=<adapter.mjs> [옵션]   값은 --이름=값 으로 붙여 적음',
  '  --rounds=5  --group=<묶음 이름>  --only=<케이스 이름 정규식>  --label=<이름>  --out=<폴더>',
  '  --concurrency=4  --retries=2  --show[=fail]  --plan(케이스와 턴 수만 출력, --adapter 불필요)',
  '  --rescore=<결과 폴더>  기록된 답을 지금 케이스 파일로 다시 채점(모델 호출 없음, --adapter 불필요)',
  '  --force  일부 케이스만 골랐어도 기록이 더 많은 결과 폴더에 덮어씀',
  '예: eval-runner.mjs --cases=cases.mjs --adapter=adapter.mjs --only=연장 --rounds=10 --label=after-more',
].join('\n');
// 틀린 옵션을 무시하고 기본값으로 돌면 돈 드는 실행이 엉뚱한 회차로 나감
const flags = Object.fromEntries(
  process.argv.slice(2).map((arg) => {
    const [key, ...rest] = arg.replace(/^--/, '').split('=');
    if (!arg.startsWith('--') || !KNOWN.includes(key)) stop(`알 수 없는 인자: ${arg}\n${USAGE}`);
    return [key, rest.length ? rest.join('=') : 'true'];
  })
);
if (flags.help) {
  console.log(USAGE);
  process.exit(0);
}
if (!flags.cases || (!flags.adapter && !flags.rescore && !flags.plan)) stop(USAGE);
const wholeNumber = (name, fallback, min) => {
  const value = Number(flags[name] ?? fallback);
  if (!Number.isInteger(value) || value < min) stop(`--${name} 는 ${min} 이상의 정수여야 함(받은 값: ${flags[name]})`);
  return value;
};
const ROUNDS = wholeNumber('rounds', 5, 1);
const CONCURRENCY = wholeNumber('concurrency', 4, 1);
const RETRIES = wholeNumber('retries', 2, 0);
const LABEL = flags.label ?? 'run';
const OUT = resolve(flags.out ?? `eval-results/${LABEL}`);
const SHOW = flags.show === 'true' ? 'all' : (flags.show ?? null);
const load = async (path) => import(pathToFileURL(resolve(path)).href).catch((error) => stop(`${path} 를 읽지 못함: ${error.message}`));

const { cases: allCases } = await load(flags.cases);
if (!Array.isArray(allCases)) throw new Error('cases 모듈은 `export const cases = [...]` 를 내야 함');
const names = allCases.map((item) => item.name);
const repeated = names.find((name, index) => names.indexOf(name) !== index);
if (repeated) throw new Error(`케이스 이름이 겹침: ${repeated}`);
const only = flags.only ? new RegExp(flags.only) : null;
const cases = allCases.filter(
  (item) => (!flags.group || item.group === flags.group) && (!only || only.test(item.name))
);
if (cases.length === 0) stop('--group · --only 에 맞는 케이스가 없음. --only 는 케이스 이름에만 대조함');
// 일부 케이스만 골라 전체 실행의 폴더에 쓰면 나머지 케이스의 기록이 사라짐
if ((flags.group || only) && !flags.plan && !flags.force && existsSync(`${OUT}/summary.json`)) {
  const kept = JSON.parse(readFileSync(`${OUT}/summary.json`, 'utf8')).totals.cases;
  if (kept > cases.length) stop(`${OUT} 에 케이스 ${kept}개의 기록이 있는데 이번에는 ${cases.length}개만 고름. 다른 --label · --out 을 쓰거나, 덮어써도 되면 --force`);
}

// ── 기대값 대조 ────────────────────────────────────────────────────────────

/** 기대 인자는 일부만 적음. 정규식은 문자열 값에, 배열은 그중 하나에 맞으면 됨 */
function argsMatch(expected = {}, actual = {}) {
  return Object.entries(expected).every(([key, want]) => {
    const got = actual?.[key];
    if (want instanceof RegExp) return typeof got === 'string' && want.test(got);
    if (Array.isArray(want)) return want.some((one) => argsMatch({ v: one }, { v: got }));
    if (want && typeof want === 'object') return argsMatch(want, got);
    return got === want;
  });
}
const callLabel = (call) => `${call.tool}(${JSON.stringify(call.args ?? {})})`;
const sequenceMatches = (expected, calls) =>
  expected.length === calls.length &&
  expected.every((want, i) => want.tool === calls[i].tool && argsMatch(want.args, calls[i].args));

/** 통과면 null, 아니면 실패 사유 한 줄 */
function checkCalls(expect, calls) {
  if (expect === undefined) return null;
  const made = calls.map(callLabel).join(' → ') || '(tool 없음)';
  if (Array.isArray(expect)) return sequenceMatches(expect, calls) ? null : `호출이 기대와 다름: ${made}`;
  if (expect.oneOf) return expect.oneOf.some((seq) => sequenceMatches(seq, calls)) ? null : `어느 기대와도 다름: ${made}`;
  if (expect.only) {
    const extra = calls.filter((call) => !expect.only.includes(call.tool));
    return extra.length === 0 ? null : `허용 밖 tool 을 부름: ${extra.map(callLabel).join(', ')}`;
  }
  throw new Error(`알 수 없는 expect 모양: ${JSON.stringify(expect)}`);
}
const hits = (pattern, text) => (pattern instanceof RegExp ? pattern.test(text) : text.includes(pattern));
function checkReply(turn, reply) {
  // 글 없이 끝난 턴은 사용자에게 빈 화면이라, 기대값에 적지 않아도 실패로 봄
  if (reply.trim() === '' && !turn.emptyReplyOk) return '답이 비어 있음';
  const missing = (turn.replyHas ?? []).find((pattern) => !hits(pattern, reply));
  if (missing !== undefined) return `답에 있어야 할 말(${missing})이 없음`;
  const banned = (turn.replyHasNot ?? []).find((pattern) => hits(pattern, reply));
  return banned !== undefined ? `답에 없어야 할 말(${banned})이 있음` : null;
}
const turnFailure = (turn, index, record) => {
  // `check` 는 케이스가 직접 쓴 검사. 어댑터가 넘긴 `state`(예: 백엔드의 최종 상태)까지 볼 수 있음
  const reason = checkCalls(turn.expect, record.calls) ?? checkReply(turn, record.reply) ?? turn.check?.(record) ?? null;
  return reason ? `${index + 1}번째 턴 "${turn.say}": ${reason}` : null;
};

// 질문에 이미 있는 낱말을 `replyHas` 로 찾으면 질문을 되풀이한 틀린 답도 통과함
for (const item of cases) {
  for (const turn of item.turns) {
    const echoed = (turn.replyHas ?? []).filter((pattern) => hits(pattern, turn.say));
    if (echoed.length > 0) console.warn(`경고 [${item.name}] replyHas ${echoed.join(', ')} 가 질문 "${turn.say}" 에도 걸림`);
  }
}

// ── 한 회차 ────────────────────────────────────────────────────────────────

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

/**
 * 케이스 한 번. 어댑터가 던진 오류는 모델의 실패가 아닌 실행 오류로 따로 셈.
 * 연결 끊김 같은 일시 오류가 통과율에 섞이면 모델이 나빠진 것처럼 보임
 */
async function runTrial(adapter, item, round) {
  for (let attempt = 1; ; attempt++) {
    const turns = [];
    let session;
    try {
      session = await adapter.createSession(item.setup ?? {}, { caseName: item.name, round });
      let failure = null;
      for (const [index, turn] of item.turns.entries()) {
        const started = Date.now();
        const result = await session.send(turn.say, turn);
        const calls = result.calls ?? [];
        const reply = result.reply ?? '';
        turns.push({ say: turn.say, calls, reply, state: result.state, ms: Date.now() - started, usage: result.usage });
        failure = turnFailure(turn, index, turns.at(-1));
        if (failure) break;
      }
      return { status: failure ? 'fail' : 'pass', failure, turns, attempts: attempt };
    } catch (error) {
      // 어댑터가 `retry: false` 를 붙인 오류(인증 실패 · 거절)는 다시 해도 같음
      const noRetry = error?.retry === false;
      if (attempt > RETRIES || noRetry) return { status: 'error', failure: String(error?.message ?? error), turns, attempts: attempt, noRetry };
      // 요청 한도가 풀릴 시간을 2초 · 4초로 늘려 기다림. 동시에 돌던 회차가 같은 순간에 몰리지 않게 조금씩 어긋나게 함
      await sleep(1000 * 2 ** attempt + Math.random() * 500);
    } finally {
      await session?.close?.();
    }
  }
}

/** 기록된 회차를 지금 기대값으로 다시 채점. 앞 턴에서 실패해 뒤 턴 기록이 없으면 다시 돌려야 해서 오류로 둠 */
function rescoreTrial(item, recorded) {
  if (recorded.status === 'error') return recorded;
  for (const [index, turn] of item.turns.entries()) {
    const old = recorded.turns[index];
    if (!old) return { ...recorded, status: 'error', failure: `${index + 1}번째 턴의 기록이 없어 다시 돌려야 함` };
    if (old.say !== turn.say) return { ...recorded, status: 'error', failure: `${index + 1}번째 턴의 질문이 바뀌어 다시 돌려야 함` };
    const failure = turnFailure(turn, index, old);
    if (failure) return { ...recorded, status: 'fail', failure };
  }
  return { ...recorded, status: 'pass', failure: null };
}

/** 일을 최대 `limit` 개씩 동시에 돌리고, 하나 끝날 때마다 `onDone` 을 부름 */
async function pooled(jobs, limit, onDone) {
  const results = new Array(jobs.length);
  let next = 0;
  await Promise.all(
    Array.from({ length: Math.min(limit, jobs.length) }, async () => {
      while (next < jobs.length) {
        const index = next++;
        results[index] = await jobs[index]();
        onDone(index, results[index]);
      }
    })
  );
  return results;
}

// ── 실행 ───────────────────────────────────────────────────────────────────

const turnsPerRound = cases.reduce((sum, item) => sum + item.turns.length, 0);
const rowOf = (item, round, trial) => ({ label: LABEL, group: item.group, name: item.name, round, ...trial });
const asJson = (row) => JSON.stringify(row, (_, value) => (value instanceof RegExp ? String(value) : value));

/** 케이스별 회차 결과. 다시 채점이면 기록에서, 아니면 모델을 불러서 */
async function collectTrials() {
  if (flags.rescore) {
    if (!existsSync(resolve(flags.rescore, 'trials.jsonl'))) stop(`${flags.rescore}/trials.jsonl 없음. 실행기를 먼저 돌려 결과 폴더를 만들 것`);
    const recorded = readFileSync(resolve(flags.rescore, 'trials.jsonl'), 'utf8').split('\n').filter(Boolean).map((line) => JSON.parse(line));
    console.log(`다시 채점: ${flags.rescore} 의 기록 ${recorded.length}회차(모델 호출 없음)`);
    return cases.map((item) => recorded.filter((row) => row.name === item.name).map((row) => rescoreTrial(item, row)));
  }
  console.log(`${cases.length}개 케이스 × ${ROUNDS}회 = 에이전트 턴 최대 ${turnsPerRound * ROUNDS}회(tool 을 부르는 턴은 모델 요청이 더 나감)`);
  if (flags.group || only) console.log(`고른 케이스: ${cases.map((item) => item.name).join(' · ')}`);
  if (flags.plan) process.exit(0);
  const adapter = await load(flags.adapter);
  if (typeof adapter.createSession !== 'function') throw new Error('adapter 모듈은 `createSession` 을 내야 함');
  mkdirSync(OUT, { recursive: true });
  writeFileSync(`${OUT}/trials.jsonl`, '');
  const jobs = cases.flatMap((item) => Array.from({ length: ROUNDS }, (_, round) => () => runTrial(adapter, item, round)));
  let done = 0;
  let stuck = 0;
  // 회차가 끝날 때마다 기록해, 중간에 끊겨도 돌린 만큼은 남음
  const flat = await pooled(jobs, CONCURRENCY, (index, trial) => {
    appendFileSync(`${OUT}/trials.jsonl`, asJson(rowOf(cases[Math.floor(index / ROUNDS)], index % ROUNDS, trial)) + '\n');
    // 인증 실패 · 잔액 부족처럼 다시 해도 같은 오류가 이어지면 남은 회차도 같아서 멈춤
    stuck = trial.noRetry ? stuck + 1 : 0;
    if (stuck >= 5) stop(`다시 해도 같은 오류가 5회 이어져 멈춤: ${trial.failure.slice(0, 300)}\n돌린 만큼은 ${OUT}/trials.jsonl 에 있음`);
    done++;
    if (done % 10 === 0 || done === jobs.length) process.stderr.write(`  ${done}/${jobs.length} 회차\n`);
  });
  return cases.map((_, index) => flat.slice(index * ROUNDS, (index + 1) * ROUNDS));
}

const started = Date.now();
const byCase = await collectTrials();
mkdirSync(OUT, { recursive: true });

const summary = [];
for (const [index, item] of cases.entries()) {
  const mine = byCase[index];
  const passed = mine.filter((trial) => trial.status === 'pass').length;
  const errors = mine.filter((trial) => trial.status === 'error').length;
  const scored = mine.length - errors;
  const turns = mine.reduce((sum, trial) => sum + trial.turns.length, 0);
  summary.push({ group: item.group ?? '', name: item.name, passed, scored, errors, turns });
  const verdict = mine.length === 0 ? '기록 없음' : scored === 0 ? 'ERROR' : passed === scored ? 'ok  ' : 'FAIL';
  const errorNote = errors > 0 ? ` · 실행 오류 ${errors}` : '';
  const [low, high] = interval(passed, scored);
  console.log(`${verdict} ${passed}/${scored}${errorNote}  [${item.group ?? '-'}] ${item.name} · 실제 통과율 ${percent(low)}~${percent(high)}%`);
  const reasons = new Map();
  for (const trial of mine) if (trial.failure) reasons.set(trial.failure, (reasons.get(trial.failure) ?? 0) + 1);
  for (const [reason, count] of reasons) console.log(`       ${count}회  ${reason.slice(0, 400)}`);
  if (!SHOW) continue;
  for (const [round, trial] of mine.entries()) {
    if (SHOW === 'fail' && trial.status === 'pass') continue;
    for (const [turnIndex, turn] of trial.turns.entries()) {
      const calls = turn.calls.map(callLabel).join(' → ') || '(tool 없음)';
      console.log(`       ${round + 1}회차 ${turnIndex + 1}. ${turn.say} → ${calls} / 답: ${turn.reply.replace(/\s+/g, ' ').slice(0, 300) || '(빈 답)'}`);
    }
  }
}
if (flags.rescore) {
  const rows = cases.flatMap((item, index) => byCase[index].map((trial, round) => ({ ...rowOf(item, trial.round ?? round, trial), label: LABEL })));
  writeFileSync(`${OUT}/trials.jsonl`, rows.map(asJson).join('\n') + '\n');
}
const sum = (key) => summary.reduce((total, row) => total + row[key], 0);
const totals = {
  label: LABEL,
  rounds: flags.rescore ? null : ROUNDS,
  cases: cases.length,
  passed: sum('passed'),
  scored: sum('scored'),
  errors: sum('errors'),
  turns: sum('turns'),
  seconds: Math.round((Date.now() - started) / 1000),
};
writeFileSync(`${OUT}/summary.json`, JSON.stringify({ totals, cases: summary }, null, 2));
console.log(
  `\n${LABEL}: ${totals.cases}개 케이스 · 통과 ${totals.passed}/${totals.scored} · 실행 오류 ${totals.errors}건(통과율 계산에서 뺌) · 에이전트 턴 ${totals.turns}회 · ${totals.seconds}초\n기록: ${OUT}/trials.jsonl`
);
