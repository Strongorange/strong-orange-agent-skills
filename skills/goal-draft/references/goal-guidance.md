# 도구별 Goal 작성 기준

공식 자료 확인일은 2026-12-06입니다. 설치 버전과 실행 화면에 따라 적용 범위가 달라집니다. 이 문서는 `goal-refresh`로 갱신합니다.

## Codex

- 공식 문서에서 ChatGPT 데스크톱 앱, Codex 대화형 CLI, IDE 확장의 `/goal`을 확인했습니다. 입력 문장을 첫 작업 지시와 완료 판단에 함께 사용합니다. 원하는 최종 상태와 검증 방법을 한 줄에 넣습니다. CLI는 `/goal`로 상태를 확인하고 `/goal edit`, `/goal pause`, `/goal resume`, `/goal clear`를 제공합니다. [장기 작업 가이드](https://learn.chatgpt.com/docs/long-running-work) · [개발자 명령](https://learn.chatgpt.com/docs/developer-commands) · [공식 Goal 예제](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex)
- GPT-6.2 모델에는 검증할 결과와 지켜야 할 프로젝트 제약을 명시합니다. GPT-6 Astra에 대해 OpenAI는 첫 구현에서 작업을 끝낼 수 있으므로 실행·확인·수정까지 필요한 경우 완료 조건에 넣도록 권합니다. 모델별 관찰은 해당 모델에 적용합니다. [GPT-6.2 프롬프트 지침](https://developers.openai.com/api/docs/guides/latest-model) · [GPT-6 Astra 지침](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)

## Claude Code

- `/goal <조건>`으로 작업을 시작합니다. 별도 평가 모델이 대화에 나온 증거로 판단하므로, 검사 명령과 종료 코드나 핵심 결과를 대화에 남기도록 씁니다. 조건은 최대 4,000자입니다. 작업공간 신뢰 여부와 훅 설정에 따라 기능을 사용할 수 있는지가 달라지며, 기존 도구 권한이 적용됩니다. `/goal`로 상태를 확인하고 `/goal clear`로 해제합니다. 활성 Goal이 있는 세션을 재개하는 방법과 지원 조건은 공식 문서를 따릅니다. [Claude Code Goal 문서](https://code.claude.com/docs/en/goal)
- Claude의 프롬프트 가이드는 긴 작업을 조금씩 진행하고 대화 맥락을 정리한 뒤에도 이어갈 수 있게 진행 상태를 기록하는 방식을 설명합니다. 구체적인 지침은 선택한 Claude 모델의 항목을 확인합니다. [Anthropic 프롬프트 지침](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

## OpenCode

- v2.2.1에서 TUI와 데스크톱에 `/goal <목표>`가 추가됐습니다. 세션이 할 일을 마칠 때 평가 결과에 따라 완료 여부를 결정합니다. `/goal pause`, `/goal resume`, `/goal clear`를 제공합니다. v2.4.5 소스에서는 서버를 재시작한 뒤 활성 Goal을 일시정지로 처리합니다. 최종 검사 결과와 남은 작업을 남기면 재개할 때 확인할 수 있습니다. [v2.2.1 릴리스](https://github.com/anomalyco/opencode/releases/tag/v2.2.1) · [v2.4.5 Goal 소스](https://github.com/anomalyco/opencode/blob/v2.4.5/packages/core/src/plugin/goal.ts)
- 모델은 OpenCode에서 설정한 공급자와 모델을 기준으로 확인합니다. 모델이 지정되면 공급자의 해당 모델 공식 지침을 참고합니다. [OpenCode 모델 문서](https://opencode.ai/docs/models/)
