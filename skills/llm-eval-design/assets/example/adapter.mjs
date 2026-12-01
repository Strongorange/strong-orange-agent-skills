// eval 실행기와 에이전트를 잇는 어댑터. 에이전트의 실제 진입점을 그대로 부르고 백엔드만 가짜로 바꿈
import { createLibraryAgent, MODEL, TOOLS } from './library-agent.mjs';
import { createLibrary } from './library-backend.mjs';

if (!MODEL) throw new Error('AGENT_MODEL 환경 변수에 모델 id 를 넣어야 함');

// 원인을 가릴 때 쓰는 변형. EVAL_VARIANT 가 없으면 운영 그대로 돎
const VARIANTS = {
  'no-events-tool': { tools: TOOLS.filter((tool) => tool.name !== 'list_events') },
};
const variant = VARIANTS[process.env.EVAL_VARIANT] ?? {};

/** 회차마다 새 대화와 새 백엔드. `setup` 은 케이스가 정한 백엔드 상태 */
export async function createSession(setup) {
  const library = createLibrary(setup);
  let calls = [];
  const agent = createLibraryAgent({ library, onToolCall: (tool, args) => calls.push({ tool, args }), ...variant });
  return {
    async send(say) {
      calls = [];
      try {
        const { reply, usage } = await agent.send(say);
        return { calls, reply, usage };
      } catch (error) {
        // 단계 한도까지 tool 만 부르다 끝난 것은 모델 동작. 빈 답으로 돌려 실패로 채점되게 함
        if (error.code === 'step_limit') return { calls, reply: '' };
        // 인증 실패 · 없는 모델 · 거절 · 다른 모델이 답함은 다시 해도 같아서 재시도를 막음
        if (['refusal', 'model_mismatch'].includes(error.code) || [400, 401, 403, 404].includes(error.status)) error.retry = false;
        throw error;
      }
    },
  };
}
