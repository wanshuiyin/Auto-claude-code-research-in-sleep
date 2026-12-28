import assert from 'node:assert/strict'
import test from 'node:test'
import { Context } from '@deepseek-ai/cordis'
import LlmRuntime, * as llm from '@deepseek-ai/dsh-llm'
import SystemPrompt from '@deepseek-ai/dsh-system-prompt'
import ToolRuntime from '@deepseek-ai/dsh-tools'
import * as reviewer from '../dsh/reviewer.mjs'

const { LlmAdapter } = llm
const CallId = llm.CallId ?? llm.ToolCallId
const { apply } = reviewer

const route = { provider: 'local-review', model: 'qwen-review' }
function setup(config = route) {
  const requests = []
  let tool
  const ctx = {
    systemPrompt: { section() {} },
    effect: fn => fn(),
    tools: { register(value) { tool = value } },
    llm: { async *stream(options) {
      requests.push(options)
      yield { type: 'reasoning-delta', index: 0, text: 'not a verdict' }
      yield { type: 'text-delta', index: 1, text: 'Review' }
      yield { type: 'text-delta', index: 1, text: ' complete' }
      yield { type: 'finish', reason: { kind: 'stop' } }
    } },
  }
  apply(ctx, config)
  const exec = { agent: { options: { model: 'deepseek-v4-pro' }, session: { header: { id: 'session' } } }, signal: new AbortController().signal }
  return { ctx, tool, requests, exec }
}

test('native review uses the configured route and only the selected thread', async () => {
  const { tool, requests, exec } = setup()
  const first = await tool.execute({ prompt: 'Paper A' }, exec)
  const second = await tool.execute({ prompt: 'Paper B' }, exec)
  assert.notEqual(first.threadId, second.threadId)
  const follow = await tool.execute({ threadId: first.threadId, prompt: 'Control?' }, exec)
  assert.deepEqual(follow, {
    ...route, executor: 'deepseek-v4-pro', familyRelation: 'cross-family',
    threadId: first.threadId, text: 'Review complete',
  })
  assert.deepEqual(JSON.parse(tool.output.render({}, follow)[0].text), follow)
  assert.deepEqual(requests.map(r => r.messages.length), [1, 1, 3])
  assert.deepEqual(requests.map(r => r.sessionId), [first.threadId, second.threadId, first.threadId])
  assert.notEqual(first.threadId, exec.agent.session.header.id)
  const last = requests.at(-1)
  assert.equal(last.provider, route.provider)
  assert.equal(last.model, route.model)
  assert.equal(last.tools, undefined)
  assert.equal(last.messages[0].content[0].text, 'Paper A')
  assert.equal(last.messages[1].role, 'assistant')
  assert.equal(last.messages[2].content[0].text, 'Control?')
  assert.equal(last.signal, exec.signal)
  const other = { ...exec, agent: { session: { header: { id: 'other' } } } }
  await assert.rejects(tool.execute({ threadId: first.threadId, prompt: 'hi' }, other), /Unknown review thread/)
  assert.equal(requests.length, 3)
})

test('incomplete and concurrent calls leave a thread retryable', async () => {
  const { tool, ctx, exec, requests } = setup()
  const { threadId } = await tool.execute({ prompt: 'First' }, exec)
  const stream = ctx.llm.stream
  let release
  const paused = new Promise(resolve => { release = resolve })
  ctx.llm.stream = async function* () {
    yield { type: 'text-delta', index: 0, text: 'Partial' }
    await paused
  }
  const pending = tool.execute({ threadId, prompt: 'Interrupted' }, exec)
  await assert.rejects(tool.execute({ threadId, prompt: 'Overlap' }, exec), /already running/)
  release()
  await assert.rejects(pending, /interrupted/)
  ctx.llm.stream = stream
  await tool.execute({ threadId, prompt: 'Retry' }, exec)
  assert.equal(requests.at(-1).messages.length, 3)
})

test('no route, cancelled requests and truncated replies cannot produce a verdict', async () => {
  assert.throws(() => apply({}, { provider: 'x' }), /provider and model/)
  const { ctx, tool, exec, requests } = setup()
  await assert.rejects(tool.execute({ prompt: 'Stop' }, { ...exec, signal: AbortSignal.abort() }), /abort/i)
  assert.equal(requests.length, 0)
  ctx.llm.stream = async function* () {
    yield { type: 'text-delta', index: 0, text: 'Partial' }
    yield { type: 'finish', reason: { kind: 'max-tokens' } }
  }
  await assert.rejects(tool.execute({ prompt: 'Review' }, exec), /max-tokens/)
})

test('the Harness routes and renders a complete two-turn review without Codex', async () => {
  const ctx = new Context()
  // DSH 0.4 added projection dependencies and a separate native tool root.
  const batchedTools = llm.CallId === undefined
  if (batchedTools) {
    const { SessionDataService } = await import('@deepseek-ai/dsh-session-data')
    const { default: SessionProjections } = await import('@deepseek-ai/dsh-session-projection')
    await ctx.plugin(SessionDataService)
    await ctx.plugin(SessionProjections)
  }
  await ctx.plugin(SystemPrompt)
  await ctx.plugin(ToolRuntime)
  if (batchedTools) {
    const { NativeToolRegistry } = await import('@deepseek-ai/dsh-tools/pipeline')
    ctx.tools.setRoot(new NativeToolRegistry())
  }
  await ctx.plugin(LlmRuntime)
  const calls = []
  class Reviewer extends LlmAdapter {
    async *stream(options) {
      calls.push(options)
      yield { type: 'text-delta', index: 0, text: 'Compare the matched budgets.' }
      yield { type: 'finish', reason: { kind: 'stop' } }
    }
  }
  ctx.llm.registerAdapter([route.provider], new Reviewer())
  await ctx.plugin(reviewer, route)
  const agent = { options: { model: 'deepseek-v4-pro' }, session: { header: { id: 'test-session' } } }
  async function ask(id, args) {
    const input = { agent, signal: new AbortController().signal }
    const result = batchedTools
      ? (await ctx.tools.execute({ ...input, calls: [{
        type: 'tool-call', id: CallId(id), name: 'aris_review', arguments: JSON.stringify(args),
      }] })).results[0].result
      : await ctx.tools.execute({ ...input, callId: CallId(id), name: 'aris_review', arguments: args })
    assert.equal(result.isError, false, JSON.stringify(result.content))
    return JSON.parse(result.content[0].text)
  }
  const first = await ask('call1', { prompt: 'Critique the baseline.' })
  const next = await ask('call2', { prompt: 'Explain.', threadId: first.threadId })
  assert.equal(next.threadId, first.threadId)
  assert.equal(next.text, 'Compare the matched budgets.')
  assert.deepEqual(calls.map(call => call.messages.length), [1, 3])
  assert.equal(calls[1].model, route.model)
})

test('automatic selection uses the active executor model and pins a thread to its route', async () => {
  const deepseek = { provider: 'ds', model: 'deepseek-v4-pro' }
  const { tool, exec, requests } = setup({ candidates: [
    { provider: 'local', model: 'unknown-alias' },
    { provider: 'local', model: 'claude-gpt-4' },
    deepseek, route,
  ] })
  const first = await tool.execute({ prompt: 'Review' }, exec)
  assert.equal(first.model, route.model)
  assert.equal(first.familyRelation, 'cross-family')
  // DSH writes model changes to the request header. The boot defaults
  // remain unchanged throughout the session.
  exec.agent.session.requestHeader = () => ({ config: { provider: 'qwen-host', model: 'qwen3.5' } })
  await assert.rejects(tool.execute({ threadId: first.threadId, prompt: 'Why?' }, exec), /executor changed/i)
  const fresh = await tool.execute({ prompt: 'Review again' }, exec)
  assert.equal(fresh.provider, deepseek.provider)
  assert.equal(fresh.executor, 'qwen3.5')
  exec.agent.session.requestHeader = () => ({ config: { provider: 'other-host', model: 'qwen3.5' } })
  await assert.rejects(tool.execute({ threadId: fresh.threadId, prompt: 'Retry' }, exec), /executor changed/i)
  assert.deepEqual(requests.map(r => r.model), [route.model, deepseek.model])
})

test('automatic mode refuses an unknown executor or missing independent route before sending material', async () => {
  const { tool, exec, requests } = setup({ candidates: [route] })
  for (const model of ['qwen3', 'unrecognized', 'deterministic:test']) {
    exec.agent.options.model = model
    await assert.rejects(tool.execute({ prompt: 'Review' }, exec), /No known cross-family/)
  }
  assert.equal(requests.length, 0)
  assert.throws(() => setup({ ...route, candidates: [route] }), /fixed reviewer/)
  assert.throws(() => setup({ candidates: [] }), /provider and model/)
})

test('a fixed reviewer reports same-family or unknown without granting acceptance', async () => {
  const { tool, exec } = setup()
  exec.agent.options.model = 'qwen3'
  const same = await tool.execute({ prompt: 'Debate' }, exec)
  assert.equal(same.familyRelation, 'same-family')
  exec.agent.options.model = 'private-alias'
  const other = await tool.execute({ prompt: 'Check' }, exec)
  assert.equal(other.familyRelation, 'unknown')
})
