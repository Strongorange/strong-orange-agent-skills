# strong-orange-agent-skills

Personal skill package repository for `npx skills`.

## Install with an agent

Paste this into Claude Code, Codex, Cursor, OpenCode, or Antigravity CLI (agy):

```text
Install my skills from https://github.com/Strongorange/strong-orange-agent-skills.
0. If ~/.agents/skills/tone-fix/.tone-fix-source exists, this is the machine that holds the tone-fix source. Leave tone-fix out of step 1 and skip step 4, or its local edits are overwritten.
1. Install every skill user-level (or pick some from the "Included skills" list with -s <skill>):
   npx skills add Strongorange/strong-orange-agent-skills -g -a claude-code codex cursor -s '*' -y
2. Verify: each skill is a folder at ~/.agents/skills/<skill>, and ~/.claude/skills/<skill> is a symlink to ../../.agents/skills/<skill>.
   Codex, Cursor, OpenCode, and Antigravity CLI (agy 1.5.16 or later) read ~/.agents/skills directly. Do not add links under ~/.codex/skills, ~/.cursor/skills, or ~/.config/opencode/skills (and do not pass -a opencode), or the skill is listed twice. agy needs no link under ~/.gemini either.
3. If a skill folder has config.example.yml, copy it to config.local.yml in the same folder and ask me for the values.
4. If tone-fix was installed (needs python3):
   - Run `python3 ~/.agents/skills/tone-fix/install.py --check` and show me what it will change, then run it without --check.
     It only touches agents that exist on this machine: Claude Code (~/.claude/rules link, settings.json hooks), Codex (~/.codex/AGENTS.md block, hooks.json), OpenCode (~/.config/opencode/plugins/tone-fix.js and AGENTS.md links). Backups go to ~/.local/state/tone-fix/backups/.
   - Verify: `for h in response-lint commit-pr-lint comment-lint; do python3 ~/.agents/skills/tone-fix/hooks/$h.py --self-test; done` prints ok three times.
   - Tell me to restart the agents. In Codex I must approve the new hooks in /hooks, or they never run.
   - Run install.py again after every `npx skills update`.
```

## Install by hand

```bash
# List skills without installing
npx skills add Strongorange/strong-orange-agent-skills --list

# Install user-level to ~/.agents/skills (Claude Code gets a symlink; Codex, Cursor, OpenCode, and agy read it directly)
npx skills add Strongorange/strong-orange-agent-skills -g -a claude-code codex cursor -s '*' -y
npx skills add Strongorange/strong-orange-agent-skills -g -a claude-code codex cursor -s agent-handoff -s review-all -y

# Update or remove
npx skills update -g
npx skills remove -g -s agent-handoff
```

## Included skills

- agent-handoff
- agent-skill-sync-manager
- dev-pc-memory-audit: 개발 PC 의 RAM 을 실측하고, 에이전트 세션마다 늘어나는 MCP · LSP 부터 줄임
- functional-spec-author
- goal-draft: 새 스레드에 넘길 Goal 실행 문장을 쓰고 필요한 경우에만 문서를 작성
- goal-refresh: 공식 문서와 모델 지침을 다시 확인해 Goal 작성 기준을 갱신
- hitl-eval-dashboard
- llm-eval-design: LLM 기능 · 에이전트의 eval 을 만들 때 빠지기 쉬운 일곱 가지와 확인 스크립트
- [moonshot](skills/moonshot/SKILL.md) · 정석과 문샷 풀이를 병렬로 시도하고 가장 좋은 결과 하나를 보여 줍니다. [세 문제로 비교한 실험](benchmarks/moonshot/README.md)
- project-research-setup: marketing-skills와 k-skill을 참고해 프로젝트 조사 스킬을 구성
- reflect: 긴 작업 뒤 대화에서 지적 · 정정을 뽑아 메모리 · 규칙 · 스킬 수정안을 내고, 승인받은 것만 고침(pstack reflect 를 옮겨 씀)
- refactor-review-checklist
- research-team
- resume-asset-coach
- resume-driven-development-coach
- review-acid
- review-all
- review-comments
- review-ready-branch-rewrite
- review-solid
- review-tests
- review-ui
- runtime-evidence-debugger
- scaffold-dev-verify
- strategy-template-governor
- tone-fix
- work-check
