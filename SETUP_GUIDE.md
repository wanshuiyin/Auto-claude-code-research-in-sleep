# ARIS Quick Setup Guide

> Get ARIS fully configured from scratch. Once done, you're ready to use the complete research workflow.
>
> This guide targets a **macOS local + remote Linux GPU server** setup with the recommended configuration: **Claude Code as executor, Codex MCP (GPT) as reviewer**.
>
> English | [中文版](SETUP_GUIDE_CN.md)

---

## Step 1: Install Required Tools

### 1.1 Claude Code

Claude Code is Anthropic's CLI tool — all ARIS skills run on top of it. See the [Claude Code docs](https://docs.anthropic.com/en/docs/claude-code) for installation.

```bash
claude --version   # verify installation
```

### 1.2 Codex CLI + MCP Registration

Codex CLI is OpenAI's CLI tool — ARIS uses it to call GPT as a cross-model reviewer. See the [Codex CLI docs](https://developers.openai.com/codex) for installation.

After installing, authenticate Codex (one-time, opens a browser to log in to ChatGPT):

```bash
codex --version   # verify installation
codex login       # one-time ChatGPT auth (skip if already logged in)
```

The MCP registration that lets Claude Code call Codex is the last line of [Step 3.1](#31-install-skills) — it needs the ARIS clone, which does not exist yet.

> **⚠️ Important**: After registering or modifying any MCP server, you **must restart Claude Code** for the change to take effect. MCP configurations are loaded at startup. For additional MCP servers needed by alternative model combinations, see [Step 3.2](#32-register-mcp-servers-optional).

### 1.3 LaTeX Environment (Optional)

Workflow 3 (paper writing) needs LaTeX and PDF tools. On macOS, install them with Homebrew.

```bash
# macOS
brew install --cask mactex    # or: brew install basictex
brew install poppler          # provides pdfinfo and pdffonts

# Ubuntu/Debian
sudo apt install texlive-full latexmk poppler-utils

# verify
latexmk --version && pdfinfo -v
```
> **Windows (PowerShell):** Install a TeX distribution using the [MiKTeX Basic Installer](https://miktex.org/howto/install-miktex) or [TeX Live for Windows](https://tug.org/texlive/windows.html). Install [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases) separately, add the directory containing `pdfinfo.exe` to `PATH`, and open a new PowerShell window. Then verify:
> ```powershell
> latexmk --version
> pdfinfo -v
> ```
> If either command is not found, refresh the TeX distribution's package/path settings and check that the Poppler directory containing `pdfinfo.exe` is on `PATH`.
> If you only need Workflow 1 & 2 (idea discovery + auto review), LaTeX is not required.

#### Workflow 3 on Windows (PowerShell)

Follow the [Windows prerequisites](README.md#prerequisites) and reopen PowerShell. From the ARIS clone, set `$project` to an existing paper project folder. Check the tools and preview the project-local installation of `paper-writing` and its dependencies.

```powershell
$project = 'C:\path\to\your-paper-project'
Get-Command pdflatex, latexmk, bibtex, pdfinfo, pdftotext, pdffonts
latexmk --version
.\tools\install_aris.ps1 -ProjectPath $project -Platform claude -Skills paper-writing -DryRun
```

`-DryRun` only shows the plan. Once all six tools resolve, rerun the last command without `-DryRun` if you need to install the skills. The installer needs permission to create the `aris-fanout-leaf.md` symbolic link.

With the reviewer configured, save your research narrative as `NARRATIVE_REPORT.md` at the project root. Run `Set-Location -LiteralPath $project` and then `claude`. At the **Claude Code prompt**, enter `/paper-writing "NARRATIVE_REPORT.md"` to start the writing workflow.

After compilation, run these commands in PowerShell from the project root to check the page count, fonts, and first page's text.

```powershell
pdfinfo .\paper\main.pdf
pdffonts .\paper\main.pdf
pdftotext -f 1 -l 1 .\paper\main.pdf -
```

## Step 2: Create a Research Project

```bash
mkdir ~/your-paper-project
cd ~/your-paper-project
git init
touch CLAUDE.md
```

- `git init` — some skills need git to locate the project root
- `CLAUDE.md` — Claude Code's project config file; the install script will write ARIS info into it

## Step 3: Install Skills and Configure MCP

### 3.1 Install Skills

Install ARIS skills into your project via symlinks (the recommended project-local install method):

```bash
# 1. Clone ARIS once to a stable location, ~/aris_repo is the local dir name (customizable)
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git ~/aris_repo

# 2. Install in each project that uses ARIS (via symlinks):
cd ~/your-paper-project
bash ~/aris_repo/tools/install_aris.sh

# Install only what you need (selective install):
bash ~/aris_repo/tools/install_aris.sh --profile core                 # 38 core research skills (upgrade to all 85 anytime)
bash ~/aris_repo/tools/install_aris.sh --list-groups                  # show the 10 skill groups
bash ~/aris_repo/tools/install_aris.sh --groups paper-core,lit-search # install by group
bash ~/aris_repo/tools/install_aris.sh --skills paper-writing         # by skill (hard deps auto-included)
bash ~/aris_repo/tools/install_aris.sh --exclude patent-pipeline      # opt out (declined; never re-asked on update)
# A fresh install with no selection flags (run in a terminal) opens a checkbox picker (Space toggles, group rows toggle all)

# Windows (PowerShell, no WSL required; creates flat per-skill junctions):
.\tools\install_aris.ps1 C:\path\to\your-paper-project -Platform claude
.\tools\install_aris.ps1 C:\path\to\your-codex-project -Platform codex

# Other useful flags:
bash ~/aris_repo/tools/install_aris.sh --dry-run        # preview install plan, no changes
bash ~/aris_repo/tools/install_aris.sh --uninstall      # uninstall per manifest, leaves other files intact

# 3. Register ARIS's Codex MCP server in Claude Code (once, global):
claude mcp remove codex -s user 2>/dev/null   # drop an older `codex mcp-server` registration, if you have one
claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"
```

- `codex` (after `add`) — the registered name. ARIS skills hardcode this name, **do not change it**
- `-s user` — applies globally to all projects
- `python3 .../mcp-servers/codex-exec/server.py` — ARIS's own MCP server for Codex, driving `codex exec` underneath; use the absolute path of your clone. codex-cli 0.154 removed the built-in `codex mcp-server`; the bridge is verified on 0.153.4 and 0.154.0 (it needs `codex exec resume`), so register it regardless of which of those you run

Restart Claude Code after registration, then verify:

```bash
claude mcp list | grep codex
# should show: codex: python3 .../codex-exec/server.py - ✓ Connected
```

The script shows an install plan and asks for confirmation (type `y`). See [`install_aris.sh`](tools/install_aris.sh):

```
.claude/skills/<skill>        ← one symlink per skill → ~/aris_repo/skills/<skill>
.aris/installed-skills.txt    ← install manifest (tracks every skill symlink ARIS created)
.aris/tools                   ← → ~/aris_repo/tools/ (helper scripts)
CLAUDE.md                     ← updates the ARIS config block
```

Symlinks reference ARIS repo source files directly — no copies. Updates fall into two cases:

```bash
# Case 1: upstream modified existing skill content
# symlinks pick up changes automatically, just pull the latest
cd ~/aris_repo && git pull

# Case 2: upstream added or removed skill directories
# pull first, then rerun the install script to sync
cd ~/aris_repo && git pull
cd ~/your-paper-project
bash ~/aris_repo/tools/install_aris.sh
```

### 3.2 Register MCP Servers (Optional)

Depending on your model combination, you may need to register additional MCP servers beyond the default `codex` registered in Step 1.2. ARIS ships the following MCP servers:

| MCP Server | Registered Into | Required When | Registration Method |
|---|---|---|---|
| `codex` | Claude Code | Default setup (Claude + GPT review) | `claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"` (already done in Step 3.1) |
| `claude-review` | Codex CLI | Using Codex as executor with Claude as reviewer | `codex mcp add claude-review -- python3 /path/to/aris_repo/mcp-servers/claude-review/server.py` (see [`mcp-servers/claude-review/README.md`](mcp-servers/claude-review/README.md)) |
| `gemini-review` | Codex CLI | Using Codex as executor with Gemini as reviewer (legacy `— reviewer: agy`) | `codex mcp add gemini-review --env GEMINI_REVIEW_BACKEND=api -- python3 /path/to/aris_repo/mcp-servers/gemini-review/server.py` (see [`mcp-servers/gemini-review/README.md`](mcp-servers/gemini-review/README.md)) |
| `antigravity-exec` | Claude Code / Codex | Selectable Antigravity CLI reviewer (`— reviewer: antigravity`) | See [`mcp-servers/antigravity-exec/README.md`](mcp-servers/antigravity-exec/README.md) & [`reviewer-backends.md`](skills/shared-references/reviewer-backends.md) |
| `grok-exec` | Claude Code / Codex | Selectable Grok CLI reviewer (`— reviewer: grok`, default `grok-4.7` + `xhigh`) | See [`mcp-servers/grok-exec/README.md`](mcp-servers/grok-exec/README.md) |
| `cursor-exec` | Claude Code / Codex | Standalone Cursor CLI bridge (private read-only policy; not a `— reviewer:` value) | See [`mcp-servers/cursor-exec/README.md`](mcp-servers/cursor-exec/README.md) |
| `model-worker` | Codex / Claude Code | Optional file-editing writer MCP (`worker` / `worker_reply`) | See [`mcp-servers/model-worker/README.md`](mcp-servers/model-worker/README.md) |
| `llm-chat` | Claude Code | Arbitrary OpenAI-compatible API (incl. MiniMax via `auto-review-loop-llm`) | `claude mcp add llm-chat -s user -- python3 /path/to/aris_repo/mcp-servers/llm-chat/server.py` (see [`docs/LLM_API_MIX_MATCH_GUIDE.md`](docs/LLM_API_MIX_MATCH_GUIDE.md)) |
| `minimax-chat` | Claude Code | MiniMax reviewer without OpenAI key (legacy MCP; `auto-review-loop-minimax` merged into `auto-review-loop-llm`) | See [`docs/MINIMAX_MCP_GUIDE.md`](docs/MINIMAX_MCP_GUIDE.md) |
| `manual-review` | Claude Code | Human-in-the-loop manual review | `claude mcp add manual-review -s user -- python3 /path/to/aris_repo/mcp-servers/manual-review/server.py` |
| `feishu-bridge` | — (standalone HTTP service) | Receiving notifications via Feishu/飞书 | See [`mcp-servers/feishu-bridge/`](mcp-servers/feishu-bridge/) |
| `codex-image2` | Claude Code | Enhanced image generation bridge | See [`mcp-servers/codex-image2/`](mcp-servers/codex-image2/) |

> **⚠️ Important**: After registering or modifying any MCP server, you **must restart Claude Code** for the changes to take effect. MCP configurations are loaded at startup. Correct order: register all needed MCP servers → restart Claude Code → start using ARIS workflows.

## Step 4: Configure GPU Server

If your experiments run on a remote GPU server, you need two things: SSH key-based auth + server info in CLAUDE.md.

### 4.1 Set Up SSH Key-Based Login

Make sure you have an SSH key locally; generate one if you don't:

```bash
ls ~/.ssh/id_*.pub
# output exists → key already present, skip the next command
# No such file → run:

ssh-keygen -t ed25519   # press Enter through all prompts
```

Copy your public key to the server:

```bash
# will ask for server password once
ssh-copy-id username@your-server-ip
```

Verify key-based login (should not ask for password):

```bash
ssh username@your-server-ip "echo ok"
```

### 4.2 Add Server Info to CLAUDE.md

Append the following to your project's `CLAUDE.md`, replacing with your actual values:

```markdown
## Remote Server

- gpu: remote
- SSH: `ssh username@your-server-ip` (key-based auth, no password)
- GPU: 8x RTX 4090 (24GB)
- Conda env: `YOUR_ENV` (Python 3.x + PyTorch x.x.x)
- Activate: `eval "$(/path/to/miniconda3/bin/conda shell.bash hook)" && conda activate YOUR_ENV`
- Code directory: `/home/user/experiments/`
- Use `tmux` for background jobs: `tmux new -d -s exp0 'bash -c "..."'`
```

You can also use `screen`: `screen -dmS exp0 bash -c '...'` (ARIS README defaults to `screen`).

Verify the remote environment (run on your local Mac, replace with your actual values):

```bash
ssh username@your-server-ip 'eval "$(/path/to/miniconda3/bin/conda shell.bash hook)" && conda activate YOUR_ENV && python --version && python -c "import torch; print(torch.__version__, torch.cuda.device_count())"'
```

Should output Python version, PyTorch version, and GPU count.

## Step 5: Initialize Research Wiki

Research Wiki is ARIS's core knowledge base — it automatically accumulates papers you've read, ideas you've generated, and experiments you've run. Other skills write to it automatically; you don't need to maintain it manually.

> **⚠️ If you haven't restarted Claude Code after MCP registration in Step 3.2, do it now** — MCP servers are loaded at startup and won't be available without a restart.

Open Claude Code in your research project directory and enter:

```
/research-wiki init
```

This creates a `research-wiki/` directory. See [`research_wiki.py`](tools/research_wiki.py):

```
research-wiki/
  index.md               ← categorical index (auto-generated)
  log.md                 ← append-only timeline
  gap_map.md             ← field gap map
  query_pack.md          ← compressed summary (for /idea-creator)
  papers/                ← auto-populated by /alphaxiv, /arxiv, etc.
  ideas/                 ← auto-populated by /idea-creator
  experiments/           ← auto-populated by /result-to-claim
  claims/                ← scientific claims
  graph/                 ← relationship graph (edges.jsonl)
```

## Step 6: Verify

Restart Claude Code and test in your research project directory.

**In your terminal:** verify MCP servers are connected:

```bash
claude mcp list          # all Claude Code MCP servers should show ✓ Connected
codex mcp list           # Codex CLI MCP servers (if applicable)
```

**In Claude Code:**

**1. Test MCP connectivity** — enter in Claude Code:

```
Ask GPT via codex MCP: what is 1+1?
```

Receiving GPT's answer means cross-model communication is working.

**2. Test skill recognition** — enter in Claude Code:

```
/alphaxiv https://arxiv.org/abs/1706.03762
```

A successful invocation means skills are installed. This skill will also auto-write the paper into Research Wiki — check `research-wiki/papers/`.

---

After completing all steps, your research project structure looks like:

```
~/your-paper-project/
  CLAUDE.md               ← ARIS config + GPU server info
  .claude/skills/          ← skill symlinks
  .aris/
    installed-skills.txt   ← install manifest
    tools/                 ← → ARIS repo tools/
  research-wiki/           ← knowledge base (auto-accumulated)
  .git/                    ← git repository
```

You're now ready to use ARIS research workflows:

```
claude
> /idea-discovery "your research direction"          # Workflow 1 — be specific! not "NLP" but "factorized gap in discrete diffusion LMs"
> /experiment-bridge                                 # Workflow 1.5 — have a plan? implement + deploy + collect results
> /auto-review-loop "your paper topic or scope"      # Workflow 2: review → fix → re-review overnight
> /paper-writing "NARRATIVE_REPORT.md"               # Workflow 3: narrative → polished PDF
> /rebuttal "paper/ + reviews" — venue: ICML          # Workflow 4: parse reviews → draft rebuttal → follow-up
> /resubmit-pipeline "paper/" — venue: NeurIPS        # Workflow 5: port to new venue (text-only, no new experiments)
> /paper-talk "paper/" — venue: ICLR                  # Workflow 6: paper → Beamer + PPTX talk + speaker notes + assurance audits
> /research-pipeline "your research direction"       # Full pipeline: W1 → 1.5 → 2 → handoff; default stops at NARRATIVE_REPORT.md. Add `— auto_write: true, venue: ICLR` to chain W3 paper writing too
```

---

<a id="advanced-install"></a>

## Advanced Install, Updates & Troubleshooting

### Plugin Installation (Claude Code & Codex CLI)

- **Claude Code plugin:** `claude plugin marketplace add wanshuiyin/Auto-claude-code-research-in-sleep`, then `claude plugin install aris@aris`, then run **`/aris:setup`** once (registers the bundled Codex reviewer bridge and helper path), and restart Claude Code. Skills are invoked with the prefix (`/aris:idea-discovery`, `/aris:paper-writing`). Update: `claude plugin update aris@aris`.
- **Codex CLI plugin:** `codex plugin marketplace add wanshuiyin/Auto-claude-code-research-in-sleep`, then `codex plugin add aris@aris`, then point helper resolution at the cache once: `mkdir -p ~/.aris && printf '%s\n' ~/.codex/plugins/cache/aris/aris/local > ~/.aris/repo` (use the path shown by `codex plugin list`).
- **Missing Codex skills?** Run `codex plugin list` to locate the installed plugin and confirm its `.codex-plugin/plugin.json` contains `"skills": "./skills/skills-codex/"`. Check visibility with `codex debug prompt-input | grep -o 'aris:research-review'`. If absent, use `install_aris_codex.sh` and report OS, CLI version, marketplace source, and cached `skills` field in [#523](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/issues/523).

### Project-Local Copy, Global Copy & Uninstall

```bash
# Project-local copy (no symlinks, useful for per-project skill edits):
mkdir -p ~/your-project/.claude/skills
bash ~/aris_repo/tools/smart_update.sh --project ~/your-project --apply

# Global copy (watch for skill-name collisions with other global packs):
mkdir -p ~/.claude/skills
bash ~/aris_repo/tools/smart_update.sh                   # dry-run first; back up any edited SKILL.md
bash ~/aris_repo/tools/smart_update.sh --apply --add-new   # preserves custom subfiles/symlinks and personal-pattern hits; may overwrite plain SKILL.md edits
# On update, new upstream skills prompt one-by-one on TTY; pass --add-new or --skip-new non-interactively.

# Copied Codex global install (do NOT use on symlink-managed install_aris_codex.sh projects):
mkdir -p ~/.codex/skills
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills --apply   # add --add-new / --skip-new as needed

# Uninstall:
# - Symlink-managed projects: bash ~/aris_repo/tools/install_aris.sh ~/your-project --uninstall
# - Copy installs: back up any locally edited skills first, then remove only ARIS skill folders you want gone.
#   (Avoid blind `rm -rf` on shared global directories if you have custom skills with the same names.)
```

### Legacy Migrations

- **codex-cli 0.154+ (pre-2026-09-11 installs):** `codex-cli 0.154` removed `codex mcp-server`. Run `git pull` in your ARIS clone, then `claude mcp remove codex -s user && claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"` and restart Claude Code.
- **Old nested symlink/copy layout (pre-2026-04-20):** Migrate `.claude/skills/aris/` to the flat layout discovered by Claude Code:
  ```bash
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old
  # Copy-style legacy installs — pick strategy explicitly:
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old --migrate-copy keep-user
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old --migrate-copy prefer-upstream
  ```
- **Frozen Codex partial overlays:** The old Claude/Gemini partial overlays are frozen; [migrate safely](skills/skills-codex/README.md#migrate-frozen-partial-overlays) to the full `skills/skills-codex/` pack. Historical guides: [Claude](docs/CODEX_CLAUDE_REVIEW_GUIDE.md) and [Gemini](docs/CODEX_GEMINI_REVIEW_GUIDE.md).

<a id="codex-and-sandbox"></a>

### Codex Config, Optional Code-Review Plugin & Sandbox `strictMode`

- **Pinning `model` in `~/.codex/config.toml`:** ARIS skills pin `model: gpt-6-astra` and per-tier effort explicitly in every fresh call. Still set `model = "gpt-6-astra"` in `~/.codex/config.toml` for codex-native/mirror sessions and unpinned calls (`ultra`/`max` effort requires codex-cli ≥ 0.144.1 + restart). Same-family reviews remain `provisional`; other routes require actual model identities and completed, in-scope reviews before cross-family acceptance.
- **Optional `codex-plugin-cc` (code review & auto-debug rescue):**
  ```bash
  /plugin marketplace add openai/codex-plugin-cc
  /plugin install codex@openai-codex
  /reload-plugins
  /codex:setup
  ```
  Adds `/codex:review` (W1.5 code review), `/codex:adversarial-review` (W1.5 edge cases), and `/codex:rescue` (W1.5 + W3 diagnosis after 2 failures). Core cross-model review still uses Codex MCP.
- **Sandbox `strictMode`:** Control whether LLM tool-call overrides may weaken your configured sandbox policy:
  ```json
  {
    "sandbox": {
      "enabled": true,
      "strictMode": true
    }
  }
  ```
  When `strictMode: true`, overrides (`dangerouslyDisableSandbox`, `namespaceRestrictions`, `isolateNetwork`, `filesystemMode`, `allowedMounts`) are ignored. Opt-in (legacy behavior preserved by default). Run `aris doctor` to inspect reported sandbox state; OS permissions/network policies still apply separately.

<a id="optional-search-sources"></a>

### Optional Literature & Web Search Sources

- **DeepXiv** (progressive paper retrieval): `pip install deepxiv-sdk`, then use [`/deepxiv`](skills/deepxiv/SKILL.md) or `/research-lit "topic" — sources: all, deepxiv`.
- **Exa** (AI-powered web search): `pip install exa-py && export EXA_API_KEY=...`, then use [`/exa-search`](skills/exa-search/SKILL.md) or `— sources: all, exa`.
- **Keenable** (keyless web search / URL-to-Markdown): optional `export KEENABLE_API_KEY=...` (higher rate limits), then use [`/keenable-search`](skills/keenable-search/SKILL.md).
- **WebRouter** (keyless fallback search & PDF-to-Markdown): see [`/webrouter-search`](skills/webrouter-search/SKILL.md) for isolated Python 3.11+ setup.
- **Firecrawl** (full-page Markdown search & scraping): `export FIRECRAWL_API_KEY=...`, then use [`/firecrawl-search`](skills/firecrawl-search/SKILL.md).

**Ready-to-use input templates:** [`templates/`](templates/) — [research brief](templates/RESEARCH_BRIEF_TEMPLATE.md) (W1), [experiment plan](templates/EXPERIMENT_PLAN_TEMPLATE.md) (W1.5), [narrative report](templates/NARRATIVE_REPORT_TEMPLATE.md) (W3), [paper plan](templates/PAPER_PLAN_TEMPLATE.md) (W3).
