# ARIS on Pi

ARIS is a [Pi coding agent](https://pi.dev/) skills package. The
[manifest](../package.json) selects only `skills/*/SKILL.md`: Pi's recursive
discovery would otherwise also load the nested Codex mirrors. Shared references
stay beside the skills without becoming commands. No extension code is installed.

## Install in a research project

With Pi installed, run from a research project you trust, not the ARIS
checkout. Review the package and project settings before using `--approve`,
which trusts project-local files for that command.

```sh
pi install --local --approve git:github.com/wanshuiyin/Auto-claude-code-research-in-sleep
pi list --approve
pi
```

`--local` records the package in
`.pi/settings.json`; omit both flags for a user-wide install. Restart Pi or
use `/reload` after changes. Try a skill that needs only local files:

```text
/skill:formula-derivation Derive the least-squares normal equations and state the rank assumptions.
```

Use `/skill:name` instead of Claude Code's `/name`. If a workflow asks for
`Skill(other-name)`, read the sibling `../other-name/SKILL.md` relative to
the current skill and follow it with the requested inputs. Check for duplicate
names if you also installed Codex skills under `.agents/skills`.

## Local checkout and helpers

For workflows using Python or shell helpers, use an existing checkout
**instead of** the Git install above. Set `ARIS_REPO` in the shell that starts
Pi so the [helper resolver](../skills/shared-references/integration-contract.md)
can find `tools/`. For example, in Bash:

```bash
export ARIS_REPO="$HOME/aris_repo"  # absolute path to the ARIS clone
pi install --local --approve "$ARIS_REPO"
pi
```

Update a local checkout with `git -C "$ARIS_REPO" pull --ff-only`.
For a project Git install use `pi update --approve --extension git:github.com/wanshuiyin/Auto-claude-code-research-in-sleep`.
Remove the package with
`pi remove --local --approve` followed by the original source (omit both flags for
a user-wide install). See [Pi packages](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/packages.md).

## Tool boundaries

Pi can read, write, edit and run shell commands. `allowed-tools` is not a
permission boundary in Pi. This package does not provision Claude hooks,
subagents, web search, or MCP tools. Before running a review workflow, check
that your Pi extensions expose the exact tools required by the selected
[reviewer backend](../skills/shared-references/reviewer-backends.md),
including reply tools for follow-up rounds. If a required tool is missing,
stop and report it; do not substitute self-review or mark a gate as passed.
