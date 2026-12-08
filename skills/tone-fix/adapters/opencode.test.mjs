import assert from "node:assert/strict"
import { test } from "node:test"
import plugin, { ToneFix } from "./opencode.js"

const directory = "/tmp/tone-fix-opencode-tests"

async function setup(events = [], messages = [], session = {}) {
  let before
  let signal
  let finish
  const finished = new Promise((resolve) => { finish = resolve })
  const prompts = []
  const ctx = {
    location: { directory },
    tool: { hook: async (name, callback) => { assert.equal(name, "execute.before"); before = callback } },
    session: {
      get: async () => ({ location: { directory }, ...session }),
      prompt: async (input) => { prompts.push(input) },
      context: async () => messages,
    },
    event: {
      async *subscribe(options) {
        signal = options.signal
        try { yield* events } finally { finish() }
      },
    },
  }
  const cleanup = await plugin.setup(ctx)
  return { before, prompts, finished, cleanup, signal }
}

test("v2의 파일 작성과 수정에서 잘못된 주석을 막음", async () => {
  const ctx = await setup()
  await ctx.finished
  for (const tool of ["write", "edit"]) {
    assert.throws(() => ctx.before({ tool, input: { path: "sample.js", content: "// 캐시를 비운다", newString: "// 캐시를 비운다" } }), /종결/)
    assert.doesNotThrow(() => ctx.before({ tool, input: { path: "sample.js", content: "const count = 1", newString: "const count = 2" } }))
  }
  ctx.cleanup()
})

test("v2의 patch에서 잘못된 주석을 막음", async () => {
  const ctx = await setup()
  await ctx.finished
  assert.throws(() => ctx.before({ tool: "patch", input: { patchText: "*** Begin Patch\n*** Add File: sample.js\n+// 캐시를 비운다\n*** End Patch" } }), /종결/)
  assert.doesNotThrow(() => ctx.before({ tool: "patch", input: { patchText: "*** Begin Patch\n*** Add File: sample.js\n+const count = 1\n*** End Patch" } }))
  ctx.cleanup()
})

test("v2의 shell에서 잘못된 커밋 문장을 막음", async () => {
  const ctx = await setup()
  await ctx.finished
  assert.throws(() => ctx.before({ tool: "shell", input: { command: "git commit -m '[fix] 캐시를 비운다'" } }), /종결/)
  assert.doesNotThrow(() => ctx.before({ tool: "shell", input: { command: "git status --short" } }))
  assert.doesNotThrow(() => ctx.before({ tool: "shell", input: { command: "git commit -m '[fix] 캐시 갱신 오류를 고침'" } }))
  ctx.cleanup()
})

const idle = { type: "session.idle", data: { sessionID: "ses_test" } }
const replies = [
  { type: "user", text: "상태 설명", id: "msg_user" },
  { type: "assistant", id: "msg_reply", content: [{ type: "text", text: "이 값은 저장되어진다." }] },
]

test("같은 응답의 재작성 요청은 한 번만 보냄", async () => {
  const ctx = await setup([{ ...idle, type: "session.execution.succeeded" }, idle, idle], replies)
  await ctx.finished
  assert.equal(ctx.prompts.length, 1)
  assert.equal(ctx.prompts[0].sessionID, "ses_test")
  assert.ok(ctx.prompts[0].text.startsWith("[tone-fix]"))
  ctx.cleanup()
  assert.equal(ctx.signal.aborted, true)
})

test("재작성 응답과 하위 세션에는 다시 요청하지 않음", async () => {
  for (const [messages, session] of [
    [[{ ...replies[0], text: "[tone-fix] 문장 수정" }, replies[1]], {}],
    [replies, { parentID: "ses_parent" }],
    [replies, { location: { directory: "/tmp/another-project" } }],
  ]) {
    const ctx = await setup([idle], messages, session)
    await ctx.finished
    assert.equal(ctx.prompts.length, 0)
    ctx.cleanup()
  }
})

test("v1의 도구 검사도 계속 동작", async () => {
  const hooks = await ToneFix({ directory, client: {} })
  await assert.rejects(() => hooks["tool.execute.before"]({ tool: "write" }, { args: { filePath: "sample.js", content: "// 캐시를 비운다" } }), /종결/)
  await hooks["tool.execute.before"]({ tool: "bash" }, { args: { command: "git status" } })
})
