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
brew install --cask mactex    # or: brew install basictex
brew install poppler          # provides pdfinfo

# verify
latexmk --version && pdfinfo -v
```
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
bash ~/aris_repo/tools/install_aris.sh --list-groups                  # show the 10 skill groups
bash ~/aris_repo/tools/install_aris.sh --groups paper-core,lit-search # install by group
bash ~/aris_repo/tools/install_aris.sh --skills paper-writing         # by skill (hard deps auto-included)
# A fresh install with no selection flags (run in a terminal) opens a checkbox picker (Space toggles, group rows toggle all)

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
| `claude-review` | Codex CLI | Using Codex as executor with Claude as reviewer | `codex mcp add claude-review -- python3 ~/.codex/mcp-servers/claude-review/server.py` (see `mcp-servers/claude-review/README.md`) |
| `gemini-review` | Codex CLI | Using Codex as executor with Gemini as reviewer | `codex mcp add gemini-review --env GEMINI_REVIEW_BACKEND=api -- python3 ~/.codex/mcp-servers/gemini-review/server.py` (see `mcp-servers/gemini-review/README.md`) |
| `llm-chat` | Claude Code | Using arbitrary OpenAI-compatible API as reviewer | `claude mcp add llm-chat -s user -- python3 /path/to/aris_repo/mcp-servers/llm-chat/server.py` (see `docs/LLM_API_MIX_MATCH_GUIDE.md`) |
| `minimax-chat` | Claude Code | Using MiniMax as reviewer (no OpenAI key needed) | See `docs/MINIMAX_MCP_GUIDE.md` |
| `manual-review` | Claude Code | Human-in-the-loop manual review | `claude mcp add manual-review -s user -- python3 /path/to/aris_repo/mcp-servers/manual-review/server.py` |
| `feishu-bridge` | — (standalone HTTP service) | Receiving notifications via Feishu/飞书 | See `mcp-servers/feishu-bridge/` |
| `codex-image2` | Claude Code | Enhanced image processing in Codex | See `mcp-servers/codex-image2/` |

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
