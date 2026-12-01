#!/usr/bin/env node
// 사람 판정과 채점 모델 판정을 대조함.
// 입력: [{ id, human, judge }] 배열이 든 json. human · judge 는 true/false 또는 같은 낱말(예: "pass" · "fail")
import { readFileSync } from 'node:fs';

const file = process.argv.find((arg) => arg.startsWith('--file='))?.slice(7);
if (!file || process.argv.includes('--help')) {
  console.log('사용법: agreement.mjs --file=<labels.json>\n  labels.json: [{ "id": "s03-정책준수", "human": true, "judge": false }, ...]');
  process.exit(file ? 0 : 2);
}
const rows = JSON.parse(readFileSync(file, 'utf8'));
if (!Array.isArray(rows) || rows.length === 0) {
  console.error(`${file} 에 [{ id, human, judge }] 배열이 있어야 함`);
  process.exit(2);
}
const missing = rows.filter((row) => row.human === undefined || row.judge === undefined || row.judge === null);
const usable = rows.filter((row) => !missing.includes(row));
const labels = [...new Set(usable.flatMap((row) => [String(row.human), String(row.judge)]))];
const same = usable.filter((row) => String(row.human) === String(row.judge));

// 우연 일치를 뺀 일치도(Cohen's kappa). 한쪽 판정이 대부분일 때 일치 수만 보면 높게 나옴
const share = (key, label) => usable.filter((row) => String(row[key]) === label).length / usable.length;
const byChance = labels.reduce((sum, label) => sum + share('human', label) * share('judge', label), 0);
const observed = same.length / usable.length;
const kappa = byChance === 1 ? 1 : (observed - byChance) / (1 - byChance);

console.log(`일치 ${same.length}/${usable.length}칸 · 우연 일치를 뺀 일치도 ${kappa.toFixed(2)}`);
for (const label of labels) {
  const mine = usable.filter((row) => String(row.human) === label);
  if (mine.length > 0) console.log(`  사람이 "${label}" 로 본 ${mine.length}칸 중 채점 모델도 같게 본 것 ${mine.filter((row) => String(row.judge) === label).length}칸`);
}
if (missing.length > 0) console.log(`판정이 빠진 칸 ${missing.length}개(일치 계산에서 뺌): ${missing.map((row) => row.id).join(', ')}`);
for (const row of usable.filter((one) => !same.includes(one))) console.log(`어긋남  ${row.id}  사람 ${row.human} · 채점 모델 ${row.judge}`);
if (usable.length < 20) console.log('20칸보다 적음. 기준마다 통과 칸과 실패 칸이 다 들어가게 늘릴 것');
