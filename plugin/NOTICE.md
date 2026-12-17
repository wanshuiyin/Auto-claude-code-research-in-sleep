# NOTICE

This package is a MiniMax Code port of ARIS (Auto-Research-In-Sleep).

- Upstream: https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep
- Upstream license: MIT (see LICENSE, copyright notice retained)
- Port: aris-research 1.0.0, packaged for the MiniMax Code plugin format

## What changed relative to upstream

1. Plugin manifest added (`.minimax-plugin/plugin.json`) and reviewer MCP servers
   bundled (`aris.mcp.json`): `codex`, `minimax-chat`, `manual_review`, plus a new
   read-only `aris-env` server that reports the plugin path.
2. `aris-setup` skill added; the upstream Claude Code plugin command
   `/aris:setup` and the `tools/install_aris*.sh` / `smart_update*` installers are
   not shipped (this port is wired by the plugin, not by an installer).
3. Every SKILL.md frontmatter is reduced to `name` + `description`. The upstream
   Claude-specific keys `argument-hint`, `allowed-tools` and
   `disable-model-invocation` are dropped.
4. Body text rewrites, applied mechanically:
   `CLAUDE.md` → `AGENTS.md`; `~/.claude/feishu.json` → `~/.aris/feishu.json`;
   installer hints (`install_aris.sh` / `smart_update.sh`) → `aris-setup`;
   `claude mcp add ...` lines → comments stating the plugin already bundles them;
   the `llm-chat` example config is key-free and points at `~/.minimax/mcp.json`.
5. A short MCode host note is inserted at the top of every skill, and
   `skills/shared-references/mcode-host.md` documents the full mapping.
6. Executable bits removed (call scripts through `python3` / `bash`); the
   Codex-specific skill mirrors (`skills/skills-codex*`) are not shipped.

Everything else — skill bodies, helper scripts, reviewer servers — is upstream
content, unmodified except for the rewrites listed above.
