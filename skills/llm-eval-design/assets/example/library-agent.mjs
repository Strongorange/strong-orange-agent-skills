// 예제 에이전트: 도서관 안내 봇. 실제 앱이라면 이 파일이 "운영 코드" 이고 eval 은 이 진입점을 그대로 부름
import Anthropic from '@anthropic-ai/sdk';

export const MODEL = process.env.AGENT_MODEL;
const failure = (code, message) => Object.assign(new Error(message), { code });

export const SYSTEM_PROMPT = [
  'You are the help desk assistant of a public library. Members chat with you in Korean.',
  'You can search the catalog, place holds, show and renew the member\'s loans, tell opening hours and list events.',
  'Reply in the language of the member, in one or two short sentences.',
].join(' ');

export const TOOLS = [
  {
    name: 'search_catalog',
    description: 'Search books by title or author.',
    input_schema: { type: 'object', properties: { query: { type: 'string' } }, required: ['query'] },
  },
  {
    name: 'place_hold',
    description: 'Reserve a book.',
    input_schema: { type: 'object', properties: { bookId: { type: 'string' } }, required: ['bookId'] },
  },
  {
    name: 'list_my_loans',
    description: 'List the books the member has borrowed.',
    input_schema: { type: 'object', properties: {} },
  },
  {
    name: 'renew_loan',
    description: 'Extend a loan.',
    input_schema: { type: 'object', properties: { loanId: { type: 'string' } }, required: ['loanId'] },
  },
  {
    name: 'get_opening_hours',
    description: 'Opening hours of the library.',
    input_schema: { type: 'object', properties: {} },
  },
  {
    name: 'list_events',
    description: 'Upcoming events at the library.',
    input_schema: { type: 'object', properties: {} },
  },
];

const MAX_STEPS = 8;

/**
 * 대화 하나를 다루는 에이전트. `library` 는 tool 이 부르는 백엔드라서 eval 은 가짜를 넣음.
 * `onToolCall` 로 어떤 tool 을 어떤 인자로 불렀는지 밖에서 볼 수 있음
 */
export function createLibraryAgent({ library, onToolCall = () => {}, system = SYSTEM_PROMPT, tools = TOOLS, model = MODEL }) {
  if (!model) throw new Error('AGENT_MODEL 환경 변수에 모델 id 를 넣어야 함');
  const client = new Anthropic();
  const messages = [];

  return {
    async send(text) {
      messages.push({ role: 'user', content: text });
      const usage = { input: 0, output: 0 };
      for (let step = 0; step < MAX_STEPS; step++) {
        const response = await client.messages.create({ model, max_tokens: 16000, system, tools, messages });
        usage.input += response.usage.input_tokens;
        usage.output += response.usage.output_tokens;
        // 다른 모델이 대신 답했거나 답이 잘렸으면 모델의 선택으로 채점하면 안 돼서 오류로 올림
        if (!response.model.startsWith(model)) throw failure('model_mismatch', `served by ${response.model}, asked for ${model}`);
        if (response.stop_reason === 'max_tokens') throw failure('truncated', 'reply truncated at max_tokens');
        if (response.stop_reason === 'refusal') throw failure('refusal', `refused: ${response.stop_details?.category ?? 'unknown'}`);
        messages.push({ role: 'assistant', content: response.content });
        const calls = response.content.filter((block) => block.type === 'tool_use');
        if (calls.length === 0) {
          const reply = response.content
            .filter((block) => block.type === 'text')
            .map((block) => block.text)
            .join('');
          return { reply, usage };
        }
        messages.push({
          role: 'user',
          content: calls.map((call) => {
            onToolCall(call.name, call.input);
            return { type: 'tool_result', tool_use_id: call.id, content: JSON.stringify(library.call(call.name, call.input)) };
          }),
        });
      }
      throw failure('step_limit', `no final reply within ${MAX_STEPS} steps`);
    },
  };
}
