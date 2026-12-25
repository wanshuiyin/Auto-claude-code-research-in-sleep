# ARIS on Pi

[Pi](https://pi.dev/) loads ARIS as a native skills package. The
[manifest](../package.json) matches `skills/*/SKILL.md` so Pi skips nested
Codex mirrors without moving skills or breaking relative links.

## Install in a research project

Run these commands in your research project. Review its settings and the
package first: `--approve` trusts project-local files for that command.

```sh
pi install --local --approve git:github.com/wanshuiyin/Auto-claude-code-research-in-sleep
pi list --approve
pi
```

For a user-wide install, omit both flags. In Pi, use `/skill:name` instead
of Claude Code's `/name`:

```text
/skill:formula-derivation Derive the least-squares normal equations and state the rank assumptions.
```

For `Skill(other-name)` steps, ask Pi to read `../other-name/SKILL.md`
relative to the current skill. If names collide, check `.agents/skills`
for an existing Codex installation.

## Local checkout and helpers

If a workflow uses [ARIS helpers](../skills/shared-references/integration-contract.md),
install a local checkout **instead** and start Pi with `ARIS_REPO` set:

```bash
export ARIS_REPO="$HOME/aris_repo"  # absolute path to the ARIS clone
pi install --local --approve "$ARIS_REPO"
pi
```

To update, pull the local checkout or run `pi update --approve --extension <source>`
for a Git install. To uninstall, run `pi remove --local --approve <source>`.
Use the original install path or Git source. Run `/reload` in existing sessions.

## Tool boundaries

Pi does not enforce `allowed-tools`. This package provides skills only, not
Claude hooks, subagents, web search or MCP tools. If a required
[reviewer tool](../skills/shared-references/reviewer-backends.md) is missing,
stop and report it rather than substituting self-review.
