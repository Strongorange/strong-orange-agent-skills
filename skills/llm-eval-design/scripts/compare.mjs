#!/usr/bin/env node
// 실행 결과(summary.json)를 케이스별로 나란히 놓음.
// 사용법: compare.mjs <A> <B> [...]   같은 상태로 돌린 폴더는 + 로 합침: compare.mjs before after+after-more
// 통과 횟수가 달라도 회차 수가 적으면 우연일 수 있어서, 구간이 겹치지 않는 차이에만 표시를 붙임
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { interval } from './stats.mjs';

const columns = process.argv.slice(2).filter((arg) => !arg.startsWith('--'));
const ALL = process.argv.includes('--all');
if (columns.length < 2) {
  console.error('사용법: compare.mjs <결과 폴더 A> <결과 폴더 B> [...] [--all]\n  같은 상태로 돌린 폴더 여럿은 + 로 이어 합침(예: after+after-more)');
  process.exit(2);
}
const keyOf = (row) => `[${row.group || '-'}] ${row.name}`;

/** + 로 이은 폴더들의 회차를 케이스별로 더함 */
function pool(spec) {
  const cases = new Map();
  const labels = [];
  for (const dir of spec.split('+')) {
    if (!existsSync(resolve(dir, 'summary.json'))) {
      console.error(`${dir}/summary.json 없음. 실행기를 먼저 돌려 결과 폴더를 만들 것`);
      process.exit(2);
    }
    const run = JSON.parse(readFileSync(resolve(dir, 'summary.json'), 'utf8'));
    labels.push(run.totals.label);
    for (const row of run.cases) {
      const sum = cases.get(keyOf(row)) ?? { passed: 0, scored: 0, errors: 0 };
      cases.set(keyOf(row), { passed: sum.passed + row.passed, scored: sum.scored + row.scored, errors: sum.errors + row.errors });
    }
  }
  return { label: labels.join('+'), cases };
}

const runs = columns.map(pool);
const keys = [...new Set(runs.flatMap((run) => [...run.cases.keys()]))];

/** 앞 실행에서 뒤 실행으로 통과율 구간이 겹치지 않게 움직였으면 방향, 아니면 null */
function moved(before, after) {
  if (!before?.scored || !after?.scored) return null;
  const [a, b] = [interval(before.passed, before.scored), interval(after.passed, after.scored)];
  if (a[1] < b[0]) return 'up';
  if (b[1] < a[0]) return 'down';
  return null;
}

console.log(['케이스', ...runs.map((run) => run.label)].join(' | '));
let marked = 0;
const shared = { passed: runs.map(() => 0), scored: runs.map(() => 0) };
for (const key of keys) {
  const cells = runs.map((run) => run.cases.get(key));
  const text = cells.map((row) => (row ? `${row.passed}/${row.scored}${row.errors ? `(오류 ${row.errors})` : ''}` : '-'));
  if (cells.every(Boolean)) {
    cells.forEach((row, index) => {
      shared.passed[index] += row.passed;
      shared.scored[index] += row.scored;
    });
  }
  const notes = [];
  const overall = moved(cells[0], cells.at(-1));
  if (overall) notes.push(overall === 'up' ? '▲ 올라감' : '▼ 내려감');
  // 가운데 실행에서 내려갔다 돌아온 케이스는 처음과 끝만 보면 안 보임
  for (let index = 1; index < cells.length - 1; index++) {
    if (moved(cells[index - 1], cells[index]) === 'down') notes.push(`${runs[index].label} 에서 내려갔다 돌아옴`);
  }
  const rates = cells.filter((row) => row?.scored).map((row) => row.passed / row.scored);
  if (notes.length === 0 && new Set(rates).size > 1) notes.push('(차이가 흔들림 범위 안)');
  if (cells.some((row) => !row)) notes.push('(없는 실행이 있음)');
  if (notes.some((note) => note.startsWith('▲') || note.startsWith('▼') || note.includes('내려갔다'))) marked++;
  if (notes.length > 0 || ALL) console.log([key, ...text].join(' | ') + (notes.length ? `  ${notes.join(' · ')}` : ''));
}
console.log(
  `\n모든 실행에 있는 케이스만 더한 합계: ${runs.map((run, index) => `${run.label} ${shared.passed[index]}/${shared.scored[index]}`).join(' · ')}` +
    `\n흔들림 범위를 넘는 차이 ${marked}개` +
    (ALL ? '' : ' · 차이 없는 케이스는 생략(--all 로 전부 표시)')
);
