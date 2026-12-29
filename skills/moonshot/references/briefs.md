# 작업 지시문

메인 에이전트는 공통 조건과 해당 역할의 문단만 복사합니다. 대괄호는 구체적인 값으로 채웁니다. 문샷 담당자에게는 마지막 영문 문단을 매번 그대로 포함합니다.

## 공통

[문제와 입출력]을 해결합니다. [전용 폴더]에서 [허용 파일]만 수정합니다. [필수 기능, 정확도, 호환성, 보안, 데이터, 라이선스, 시간, 메모리 조건]을 모두 지킵니다. [검사 명령]으로 확인합니다. 검사 수정, 기능 생략, 입력별 정답 저장, 다른 작업자 경로 접근, 추가 위임은 금지합니다. 변경 파일과 검증 결과, 남은 문제를 보고합니다.

## 정석

기존 결과는 [측정값]이고 채택 기준은 [조건]입니다. [담당 가설]부터 확인합니다. 반례가 나오면 근거를 기록하고 방법을 바꿉니다. 검증한 개선만 남깁니다.

## 문샷

목표는 [절대 수치]입니다. 현재 구조에서 어떤 연산을 없앨 수 있는지부터 검토합니다. 작은 조정에서 멈추지 말고 데이터 표현, 알고리즘, 처리 순서까지 다시 검토합니다. 시도별로 재사용할 방법, 검증한 효과, 실패 원인을 분리해 보고합니다.

Once you judge the target unreachable under the constraints, that judgment ends the search. Do not start new variants, micro-tuning, or extra ablations after it, and do not keep polishing when recent changes only move results within measurement noise. Finish only what is needed to leave your best state correct and verified, keep that verified progress (commit it when working in a Git worktree), and report immediately with the reusable mechanisms, findings, and what failed.
