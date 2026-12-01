// 통과 횟수에서 실제 통과율의 범위를 구함. 실행기와 비교 스크립트가 같이 씀

/** 통과율의 95% 구간(Wilson). 5번 중 5번이면 [0.57, 1], 8번 중 0번이면 [0, 0.32] */
export function interval(passed, scored) {
  if (!scored) return [0, 1];
  const z = 1.96;
  const p = passed / scored;
  const centre = p + (z * z) / (2 * scored);
  const margin = z * Math.sqrt((p * (1 - p)) / scored + (z * z) / (4 * scored * scored));
  const denominator = 1 + (z * z) / scored;
  return [Math.max(0, (centre - margin) / denominator), Math.min(1, (centre + margin) / denominator)];
}

export const percent = (value) => Math.round(value * 100);
