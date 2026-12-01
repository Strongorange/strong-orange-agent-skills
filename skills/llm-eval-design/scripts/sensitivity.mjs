#!/usr/bin/env node
// eval 이 망가뜨린 버전을 잡는지 확인함. 결과 json 은 { score, criteria: { 이름: 0~1 } } 모양.
// 겨냥한 기준이 흔들림 폭을 넘게 내려갔는지, 다른 기준 때문에 내려갔는지 가려 줌
import { readFileSync } from 'node:fs';

const USAGE = [
  '사용법: sensitivity.mjs --base=<a.json,b.json,c.json> --variant=<이름>:<겨냥한 기준>:<x.json[,y.json]> [--variant=...]',
  '  --base     바꾸지 않은 기능을 같은 채점 기준으로 3번 이상 돌린 결과',
  '  --variant  망가뜨린 버전의 결과. 겨냥한 기준 자리에 none 을 쓰면 무해한 버전(내려가면 안 됨)',
  '예: sensitivity.mjs --base=out/base1.json,out/base2.json,out/base3.json --variant=약속:정책준수:out/promise.json --variant=표현만:none:out/reworded.json',
].join('\n');
const args = process.argv.slice(2);
const base = args.find((arg) => arg.startsWith('--base='))?.slice(7).split(',').filter(Boolean) ?? [];
const variants = args.filter((arg) => arg.startsWith('--variant=')).map((arg) => arg.slice(10).split(':'));
if (args.includes('--help')) {
  console.log(USAGE);
  process.exit(0);
}
if (base.length === 0 || variants.length === 0 || variants.some((parts) => parts.length !== 3)) {
  console.error(USAGE);
  process.exit(2);
}
const load = (file) => {
  const result = JSON.parse(readFileSync(file, 'utf8'));
  if (typeof result.score !== 'number') throw new Error(`${file} 에 숫자 score 가 없음`);
  return result;
};
const mean = (values) => values.reduce((sum, value) => sum + value, 0) / values.length;
const spread = (values) => ({ min: Math.min(...values), max: Math.max(...values), mean: mean(values) });
const show = (value) => value.toFixed(3);

const baseRuns = base.map(load);
if (baseRuns.length < 3) console.log(`경고: 기준 실행이 ${baseRuns.length}번뿐. 3번 이상이어야 흔들림 폭을 말할 수 있음`);
const baseScore = spread(baseRuns.map((run) => run.score));
const names = Object.keys(baseRuns[0].criteria ?? {});
const baseOf = Object.fromEntries(names.map((name) => [name, spread(baseRuns.map((run) => run.criteria?.[name] ?? 0))]));
console.log(`기준 실행 ${baseRuns.length}번: score ${baseRuns.map((run) => show(run.score)).join(', ')} · 폭 ${show(baseScore.max - baseScore.min)}`);

// 폭이 0 으로 나와도 한두 건의 차이는 우연일 수 있어, 폭과 같은 크기만큼 더 내려가야 내려간 것으로 봄
const dropped = (value, range) => value < range.min - (range.max - range.min);

for (const [name, target, files] of variants) {
  const runs = files.split(',').map(load);
  const score = mean(runs.map((run) => run.score));
  const moved = names
    .map((criterion) => ({ criterion, value: mean(runs.map((run) => run.criteria?.[criterion] ?? 0)) }))
    .filter((one) => dropped(one.value, baseOf[one.criterion]));
  const movedText = moved.map((one) => `${one.criterion} ${show(baseOf[one.criterion].mean)}→${show(one.value)}`).join(', ') || '없음';
  const scoreDropped = dropped(score, baseScore);
  let verdict;
  if (target === 'none') verdict = scoreDropped || moved.length > 0 ? '무해한 버전인데 내려감. 출력을 읽어 기능이 실제로 다르게 답했는지, 채점이 문구에 묶였는지 가릴 것' : '내려가지 않음(맞음)';
  else if (!names.includes(target)) verdict = `겨냥한 기준 "${target}" 이 결과의 criteria 에 없음`;
  else if (!moved.some((one) => one.criterion === target)) verdict = moved.length > 0 ? `겨냥한 기준은 그대로이고 다른 기준만 내려감. "${target}" 이 이 실패를 잡는지는 확인 안 됨` : '어느 기준도 내려가지 않음. 이 실패를 못 잡음';
  else verdict = scoreDropped ? '겨냥한 기준과 score 가 내려감' : '겨냥한 기준은 내려갔는데 score 는 폭 안. score 가 이 하락을 감춤';
  console.log(`\n${name}  (겨냥: ${target}, ${runs.length}번)  score ${show(baseScore.mean)}→${show(score)}\n  내려간 기준: ${movedText}\n  판정: ${verdict}`);
}
