# MCode host notes (aris-research)

This plugin is a MiniMax Code port of ARIS. The upstream skills were written for
Claude Code and Codex CLI; this file records exactly how host-specific wording
maps onto MiniMax Code, so the rest of each SKILL.md can stay close to upstream.

## Invocation

- Skills are invoked with the skill tool, not by typing a slash command. Use the
  full plugin-qualified name shown in the skill list (typically
  `aris-research:<skill>`). Upstream wording such as "Invoke /research-lit"
  means "call the research-lit skill".
- Sibling skills live in the same plugin, so a parent workflow can call them
  directly.

## Project context

- Upstream `CLAUDE.md` references are rewritten to `AGENTS.md`, which is the
  project instruction file MiniMax Code reads.
- The GPU / remote-server block that upstream asks you to put in `CLAUDE.md`
  belongs in the project's `AGENTS.md`; `aris-setup` offers to append it.

## Reviewer backends

- `reviewer_route.py --host` only accepts `codex`, `claude-code` or `copilot`.
  On MiniMax Code pass `--host claude-code`: with the default `codex` backend
  this resolves to transport `codex-mcp` with tools `mcp__codex__codex` and
  `mcp__codex__codex-reply`, which is what this plugin ships.
- This plugin bundles three reviewer MCP servers in `aris.mcp.json`:
  `codex` (needs the `codex` CLI on PATH plus a ChatGPT login),
  `minimax-chat` (needs `pip install httpx` and `MINIMAX_API_KEY` exported
  before MiniMax Code starts), and `manual_review` (no dependency, human in the
  loop).
- The tool names above follow the upstream contract. Confirm the names actually
  exposed by the host before the first review call; if the host normalizes them
  differently, use the exposed name and keep the thread id returned by the
  first call for `codex-reply` continuations.
- `auto-review-loop-llm` needs the `llm-chat` server, which is **not** bundled.
  Take it from the upstream repository and register it in `~/.minimax/mcp.json`.

## Tool-name mapping

| Upstream wording | MiniMax Code |
| --- | --- |
| `Task` tool / subagent / leaf agent | a sub-agent spawned by the host |
| `WebSearch` / `WebFetch` | built-in web search / fetch |
| `Skill(...)` | the skill tool with the plugin-qualified name |
| `$CLAUDE_SKILL_DIR` | not set; helpers resolve through `~/.aris/repo` (set by `aris-setup`) |
| `claude mcp add ...` | already wired by `aris.mcp.json`; local MCP config is `~/.minimax/mcp.json` |
| `/loop`, `/schedule`, `CronCreate` | MiniMax Code scheduled tasks — upstream tells you **not** to wrap review loops in an external timer, and that still holds |

## Helper scripts

- Skills resolve helper scripts through `.aris/tools/` -> `tools/` ->
  `$ARIS_REPO/tools/` -> `~/.aris/repo`. `aris-setup` writes `~/.aris/repo`
  using the `aris_plugin_root` tool of the bundled `aris-env` MCP server.
- The five skills that ship their own `scripts/` directory
  (`citation-crosscheck`, `experiment-queue`, `figure-spec`,
  `paper-illustration-image2`, `render-html`) resolve them through
  `$ARIS_REPO/skills/<name>/scripts/`, so they work once `~/.aris/repo` points
  at the plugin root.
- Scripts in this package carry no executable bit; call them as
  `python3 <script>` or `bash <script>`.

## Known gaps

- The Claude Code plugin command `/aris:setup` does not exist here; run the
  `aris-setup` skill instead.
- Upstream leaf-agent profiles (`agents/aris-fanout-leaf.md`,
  `.github/agents/*.agent.md`) are not bundled; fan-out steps use the host's
  own sub-agent mechanism.
- `meta-optimize` / `meta-apply` assume a hook-based usage log
  (`CLAUDE_PROJECT_DIR`); without that hook they fall back to the current
  working directory and the logging is partial.
