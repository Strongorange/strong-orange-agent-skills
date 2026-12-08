import { spawnSync } from "node:child_process"
import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

const HOOKS = path.join(path.dirname(fs.realpathSync(fileURLToPath(import.meta.url))), "..", "hooks")
const MARK = "[tone-fix]"

function lint(script, input) {
  const r = spawnSync("python3", [path.join(HOOKS, script)], { input: JSON.stringify(input), encoding: "utf8" })
  if (r.error) console.error(`tone-fix: python3 실행 실패(${r.error.message})`)
  return r
}

function toClaude(tool, args, directory) {
  const cwd = path.resolve(directory, args.workdir ?? ".")
  const file = path.resolve(cwd, args.path ?? args.filePath ?? ".")
  if (tool === "bash" || tool === "shell") return ["commit-pr-lint.py", { tool_name: "Bash", tool_input: { command: args.command }, cwd }]
  if (tool === "edit") return ["comment-lint.py", { tool_name: "Edit", tool_input: { file_path: file, new_string: args.newString } }]
  if (tool === "write") return ["comment-lint.py", { tool_name: "Write", tool_input: { file_path: file, content: args.content } }]
  if (tool === "apply_patch" || tool === "patch") return ["comment-lint.py", { tool_name: "apply_patch", tool_input: { command: args.patchText }, cwd }]
  return null
}

function checkTool(tool, args, directory) {
  const call = toClaude(tool, args, directory)
  if (!call) return
  const result = lint(...call)
  if (result.error || result.status !== 0) throw new Error(result.stderr?.trim() || result.error?.message || "tone-fix 검사 실행 실패")
}

function rewriteReason(text) {
  const result = lint("response-lint.py", { hook_event_name: "Stop", last_assistant_message: text })
  if (result.error || result.status !== 0) throw new Error(result.stderr?.trim() || result.error?.message || "tone-fix 응답 검사 실행 실패")
  return result.stdout.trim() ? JSON.parse(result.stdout).reason : undefined
}

export const ToneFix = async ({ client, directory }) => {
  const handled = new Set()
  return {
    "tool.execute.before": async (input, output) => {
      checkTool(input.tool, output.args ?? {}, directory)
    },
    event: async ({ event }) => {
      if (event.type !== "session.idle") return
      const id = event.properties.sessionID
      // 하위 세션의 재작성은 상위 세션이 이미 받은 결과에 반영되지 않음.
      const session = await client.session.get({ path: { id } })
      if (session.data?.parentID) return
      const msgs = (await client.session.messages({ path: { id } })).data ?? []
      const userAt = msgs.findLastIndex((m) => m.info.role === "user")
      const lastUserText = (msgs[userAt]?.parts ?? []).find((p) => p.type === "text")?.text ?? ""
      if (lastUserText.startsWith(MARK)) return
      const replies = msgs.slice(userAt + 1).filter((m) => m.info.role === "assistant")
      const last = replies.at(-1)
      if (!last || handled.has(last.info.id)) return
      handled.add(last.info.id)
      const text = replies.flatMap((m) => m.parts.filter((p) => p.type === "text").map((p) => p.text)).join("\n")
      const reason = rewriteReason(text)
      if (!reason) return
      await client.session.promptAsync({
        path: { id },
        body: { parts: [{ type: "text", text: `${MARK} ${reason}`, synthetic: true }] },
      })
    },
  }
}

async function latestTurn(ctx, sessionID) {
  const messages = await ctx.session.context({ sessionID })
  const userAt = messages.findLastIndex((message) => message.type === "user")
  return userAt < 0 ? [] : messages.slice(userAt)
}

export default {
  id: "tone-fix",
  server: ToneFix,
  async setup(ctx) {
    const handled = new Set()
    const controller = new AbortController()
    await ctx.tool.hook("execute.before", (event) => checkTool(event.tool, event.input ?? {}, ctx.location.directory))

    const consume = async () => {
      for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
        if (event.type !== "session.execution.succeeded" && event.type !== "session.idle") continue
        try {
          const sessionID = event.data.sessionID
          const session = await ctx.session.get({ sessionID })
          if (session.parentID || session.location.directory !== ctx.location.directory) continue
          const messages = await latestTurn(ctx, sessionID)
          const user = messages.find((message) => message.type === "user")
          if (!user || user.text.startsWith(MARK)) continue
          const replies = messages.filter((message) => message.type === "assistant")
          const last = replies.at(-1)
          if (!last || handled.has(last.id)) continue
          handled.add(last.id)
          const text = replies.flatMap((message) => message.content.filter((part) => part.type === "text").map((part) => part.text)).join("\n")
          const reason = rewriteReason(text)
          if (reason) await ctx.session.prompt({ sessionID, text: `${MARK} ${reason}` })
        } catch (error) {
          if (!controller.signal.aborted) console.error("tone-fix 응답 검사 실패:", error)
        }
      }
    }
    void consume().catch((error) => {
      if (!controller.signal.aborted) console.error("tone-fix 이벤트 연결 실패:", error)
    })
    return () => controller.abort()
  },
}
