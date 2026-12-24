/**
 * Opt-in reviewer for profiles with a second model already configured in DSH.
 * Only explicit review prompts and successful replies enter a review thread.
 */
import { execFile } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { randomUUID } from 'node:crypto'
import { BlockAssembler, createAssistantMessage, createUserMessage } from '@deepseek-ai/dsh-llm'
import { defineTool } from '@deepseek-ai/dsh-tools'

export const name = 'aris-reviewer'
export const inject = ['llm', 'tools', 'systemPrompt']

const instructions = [
  'Use aris_review for ARIS reviewer requests, including calls described as codex or codex-reply in skills.',
  'Include the review material in the prompt. The reviewer cannot open files or call tools.',
  'Omit threadId for a fresh review. For a follow-up send the returned threadId and only the new material.',
  'Record the actual DSH route. Apply the ARIS family checks before claiming independent review.',
  'A same-family review is provisional. An unknown family cannot establish independence.',
].join(' ')

const run = promisify(execFile)
const provenance = fileURLToPath(new URL('../tools/provenance.py', import.meta.url))

async function selectRoute(executor, routes, automatic, signal) {
  // Keep family aliases, collisions and unknowns identical to run_state.py.
  const { stdout } = await run('python3', [
    '-I', '-B', provenance, 'families', '--', executor, ...routes.map(route => route.model),
  ], { signal })
  const [author, ...families] = JSON.parse(stdout)
  const known = family => family && family !== 'unknown' && family !== 'deterministic'
  const relations = families.map(family => {
    if (!known(author) || !known(family)) return 'unknown'
    return family === author ? 'same-family' : 'cross-family'
  })
  const index = automatic ? relations.indexOf('cross-family') : 0
  if (index < 0) throw new Error('No known cross-family reviewer in the configured candidates')
  return { ...routes[index], executor, familyRelation: relations[index] }
}

export function apply(ctx, config = {}) {
  const automatic = config.candidates !== undefined
  if (automatic && (config.provider !== undefined || config.model !== undefined)) {
    throw new Error('Choose a fixed reviewer or a list of candidates')
  }
  const routes = automatic ? config.candidates : [config]
  if (!Array.isArray(routes) || !routes.length || routes.some(route =>
    ![route?.provider, route?.model].every(value => typeof value === 'string' && value.trim())
  )) throw new Error('aris-reviewer requires a configured DSH provider and model for each route')
  const sessions = new WeakMap()
  ctx.effect(() => ctx.systemPrompt.section({
    name: 'aris:reviewer', order: 120, text: instructions,
  }), 'ARIS native reviewer routing')

  ctx.tools.register(defineTool({
    name: 'aris_review',
    description: 'Ask the configured DSH reviewer for a critique in an isolated conversation.',
    parameters: {
      prompt: { type: 'string', required: true, description: 'Review instructions and material to review.' },
      threadId: { type: 'string', description: 'Continue a review from this session.' },
    },
    timeoutMs: 1200000,
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          threadId: { type: 'string', required: true },
          provider: { type: 'string', required: true },
          model: { type: 'string', required: true },
          executor: { type: 'string', required: true },
          familyRelation: { type: 'string', required: true },
          text: { type: 'string', required: true },
        },
      },
      render: (_args, result) => [{ type: 'text', text: JSON.stringify(result) }],
    },
    async execute({ prompt, threadId }, { agent, signal }) {
      if (!agent?.session) throw new Error('ARIS review requires an active session')
      if (!prompt.trim()) throw new Error('Review prompt is empty')
      const session = agent.session
      if (!sessions.has(session)) sessions.set(session, new Map())
      const threads = sessions.get(session)
      const id = threadId ?? randomUUID()
      const thread = threadId === undefined ? { messages: [] } : threads.get(id)
      if (!thread) throw new Error('Unknown review thread in this session')
      if (thread.busy) throw new Error('Review already running on this thread')
      thread.busy = true
      try {
        signal.throwIfAborted()
        // Model switches override boot defaults on the current request.
        const active = session.requestHeader?.()?.config
        const executor = active?.model ?? agent.options?.model ?? 'unknown'
        const executorProvider = active?.provider ?? agent.options?.provider
        if (thread.route && (thread.route.executor !== executor ||
          thread.executorProvider !== executorProvider)) {
          throw new Error('Executor changed. Start a fresh review without threadId.')
        }
        const route = thread.route ?? await selectRoute(executor, routes, automatic, signal)
        const { provider, model, familyRelation } = route
        signal.throwIfAborted()
        const messages = [...thread.messages, createUserMessage({
          content: [{ type: 'text', text: prompt }],
          source: { kind: 'plugin', plugin: name },
        })]
        const assembler = new BlockAssembler()
        let finished = false
        for await (const chunk of ctx.llm.stream({
          provider, model, messages, signal, sessionId: id,
          system: 'Review the supplied research critically. Cite concrete evidence and identify missing checks. Use only the material supplied in this review conversation.',
        })) {
          signal.throwIfAborted()
          assembler.push(chunk)
          if (chunk.type === 'finish') finished = true
        }
        signal.throwIfAborted()
        if (!finished || assembler.finish.kind !== 'stop') {
          throw new Error(`Incomplete ARIS review (${finished ? assembler.finish.kind : 'stream interrupted'})`)
        }
        const blocks = assembler.blocks()
        if (blocks.some(block => block.type === 'tool-call')) throw new Error('Review requested an unavailable tool')
        const text = blocks.filter(block => block.type === 'text').map(block => block.text).join('\n').trim()
        if (!text) throw new Error('Reviewer returned no text')

        // Commit both sides of the turn together. Retain provider replay state
        // privately; render only the verdict and continuation metadata.
        const reply = createAssistantMessage({
          source: { provider, model, replayState: assembler.replayState },
          content: blocks,
        })
        thread.executorProvider = executorProvider
        thread.route = route
        thread.messages = [...messages, reply]
        threads.set(id, thread)
        return { threadId: id, provider, model, executor, familyRelation, text }
      } finally {
        thread.busy = false
      }
    },
  }))
}
