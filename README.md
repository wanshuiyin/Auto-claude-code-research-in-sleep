# Auto-claude-code-research-in-sleep (ARIS ⚔️🌙)

<p align="center">
  <a href="https://huggingface.co/papers/2605.03042">
    <img src="docs/hf_daily_paper_1.svg" alt="Hugging Face Daily Paper · #1 Paper of the Day" width="360">
  </a>
</p>

[![Quick Start](https://img.shields.io/badge/🚀_Quick_Start-3_commands-2E7D32?style=flat)](#quick-start) · [![How to run](https://img.shields.io/badge/🎯_How_to_run-direction_·_paper+code_·_build-orange?style=flat)](#how-to-run) · [![Technical Report](https://img.shields.io/badge/Technical%20Report-arXiv%3A2605.03042-b31b1b?style=flat&logo=arxiv)](https://huggingface.co/papers/2605.03042) · [![ARIS Intro (HTML)](https://img.shields.io/badge/ARIS%20Intro-HTML%20%C2%B7%20by%20%2Frender--html-1a4a8c?style=flat&logo=html5&logoColor=white)](https://wanshuiyin.github.io/Auto-claude-code-research-in-sleep/ARIS_INTRO.html) · [![ARIS Intro Slides — VALSE 2026](https://img.shields.io/badge/Slides%20%40%20VALSE%202026-PDF%20%C2%B7%20by%20%2Fpaper--talk-EC1C24?style=flat&logo=adobeacrobatreader&logoColor=white)](docs/aris_intro_slides.pdf) · [![AI Agents](https://img.shields.io/badge/AI%20Agents-AGENT__GUIDE.md-4B2E83?style=flat&logo=readthedocs&logoColor=white)](AGENT_GUIDE.md) · [![Featured on PaperWeekly](https://img.shields.io/badge/Featured%20on-PaperWeekly-red?style=flat)](https://mp.weixin.qq.com/s/tDniVryVGjDkkkWl-5sTkQ) · [![GitHub stars](https://img.shields.io/github/stars/wanshuiyin/Auto-claude-code-research-in-sleep?style=flat&logo=github&logoColor=white&color=gold&label=Stars)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/stargazers) · [💬 Join Community](#community) · [![Cite](https://img.shields.io/badge/📖_Cite_Us-BibTeX-green?style=flat)](#citation)

> 🎆 **Happy 2027!** Year-end update: an ever-heavier harness is a Bitter Lesson — less scaffolding, sharper research taste · **[See what we observed and the five upgrades →](#whats-new)**

🌱 *ARIS is a methodology, not a platform. What matters is the research workflow — take it wherever you go.*

💡 *Use ARIS as a skill-based workflow in [Claude Code](https://docs.anthropic.com/en/docs/claude-code) / [Codex CLI](skills/skills-codex/) / [Cursor](docs/CURSOR_ADAPTATION.md) / [Trae](docs/TRAE_ARIS_RUNBOOK_EN.md) / [Antigravity](docs/ANTIGRAVITY_ADAPTATION.md) / [GitHub Copilot CLI](docs/COPILOT_CLI_ADAPTATION.md) / [Pi](docs/PI_ADAPTATION.md) / [OpenClaw](docs/OPENCLAW_ADAPTATION.md) / [DeepSeek Harness](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/tree/dsh-aris#readme) — enjoy any way you like!*<br>*The executor drives, an independent model (Codex MCP by default) reviews. [Alternative model combinations](#alternative-model-combinations), including [ModelScope](docs/MODELSCOPE_GUIDE.md)-hosted models, need no Claude or OpenAI API.*

📦 *Those are the skills installed directly. Want it in one command? ARIS also ships as a standalone CLI and as plugins:* [![ARIS-Code CLI downloads](https://img.shields.io/github/downloads/wanshuiyin/Auto-claude-code-research-in-sleep/total?style=flat&logo=rust&logoColor=white&label=ARIS-Code%20standalone%20CLI&color=2E7D32)](docs/ARIS-Code-README_EN.md) · [![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat&logo=anthropic&logoColor=white)](#plugins) · [![Codex CLI plugin](https://img.shields.io/badge/Codex_CLI-plugin-000000?style=flat&logo=openai&logoColor=white)](#plugins) · [![DeepSeek Harness plugin](https://img.shields.io/badge/DeepSeek_Harness-dsh--aris-4D6BFE?style=flat)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/tree/dsh-aris#readme) · [![Pi skills](https://img.shields.io/badge/Pi-skills-6D4AFF?style=flat)](docs/PI_ADAPTATION.md)

**🧩 The ARIS family**

[![EasyARIS by @Ferry1231 · one autoresearch skill for Claude Code or Codex](https://img.shields.io/badge/EasyARIS-single_skill-2E7D32?style=flat)](https://github.com/Ferry1231/EasyARIS "EasyARIS by @Ferry1231 · one autoresearch skill for Claude Code or Codex") [![SuperARIS · a personal research agent with a persistent team](https://img.shields.io/badge/SuperARIS-agent_team-2563EB?style=flat)](https://github.com/wanshuiyin/SuperARIS "SuperARIS · a personal research agent with a persistent team") [![ARIS-in-AI-Offer](https://img.shields.io/github/stars/wanshuiyin/ARIS-in-AI-Offer?style=flat&logo=github&logoColor=white&label=ARIS-in-AI-Offer&color=1E88E5)](https://github.com/wanshuiyin/ARIS-in-AI-Offer "Bilingual ML and LLM interview guides") [![EasyAIOffer](https://img.shields.io/badge/EasyAIOffer-one_page-1373BC?style=flat)](https://wanshuiyin.github.io/ARIS-in-AI-Offer/ "Browse all interview cheat sheets on one page") [![ARIS-Movie-Director](https://img.shields.io/github/stars/wanshuiyin/ARIS-Movie-Director?style=flat&logo=github&logoColor=white&label=ARIS-Movie-Director&color=6A1B9A)](https://github.com/wanshuiyin/ARIS-Movie-Director "Turn stories into still-frame films and draw research diagrams")<br>[![HERO](https://img.shields.io/github/stars/wanshuiyin/HERO-Anti-OverDefense?style=flat&logo=github&logoColor=white&label=HERO&color=2E7D32)](https://github.com/wanshuiyin/HERO-Anti-OverDefense "Keep agents focused and reduce overengineering") [![Anti-Autoresearch](https://img.shields.io/github/stars/wanshuiyin/Anti-Autoresearch?style=flat&logo=github&logoColor=white&label=Anti-Autoresearch&color=B71C1C)](https://github.com/wanshuiyin/Anti-Autoresearch "Check papers for research integrity issues") [![ARIS-Monitor](https://img.shields.io/badge/ARIS--Monitor-built--in-455A64?style=flat&logo=apple&logoColor=white)](aris-monitor/ "See which sessions need your approval on macOS") [![Claude Fleet](https://img.shields.io/badge/Claude_Fleet-%40tianyilt-555B8C?style=flat)](https://github.com/tianyilt/claude-fleet "Multi-session dashboard by @tianyilt")

[![AutoResearch-Arena](https://img.shields.io/github/stars/agentos-openlab/autoresearch-arena?style=flat&logo=github&logoColor=white&label=AutoResearch-Arena&color=E53935)](https://github.com/agentos-openlab/autoresearch-arena) [![🏆 Leaderboard](https://img.shields.io/badge/🏆_Leaderboard-8_frameworks_×_5_tasks-FFB300?style=flat)](https://agentos-openlab.github.io/autoresearch-arena/leaderboard/) — AutoResearch Arena compares eight frameworks on five research tasks. The leaderboard scores final results and six evidence-linked process dimensions (plan quality, execution robustness, evidence–conclusion closure, …). Plug in your own framework with one adapter. [Paper](https://arxiv.org/abs/2612.10395)

![ARIS Logo](docs/aris_logo.svg)

![Hero](docs/hero_combined.svg)

[中文版 README](README_CN.md) | English

> 🌙 **Let Claude Code do research while you sleep.** Wake up to find your paper scored, weaknesses identified, experiments run, and narrative rewritten — autonomously.
>
> 🪶 **Radically lightweight — no infrastructure, zero lock-in.** The entire skill layer is plain Markdown files. No framework to learn, no database to maintain, no Docker to configure, no daemon to babysit. Every skill is a single `SKILL.md` readable by any LLM — swap Claude Code for [Codex CLI](skills/skills-codex/), [OpenClaw](docs/OPENCLAW_ADAPTATION.md), [Cursor](docs/CURSOR_ADAPTATION.md), [Trae](docs/TRAE_ARIS_RUNBOOK_EN.md), [Antigravity](docs/ANTIGRAVITY_ADAPTATION.md), [Copilot CLI](docs/COPILOT_CLI_ADAPTATION.md), Windsurf, or your own agent and the workflows still work. Fork it, rewrite it, adapt it to your stack.

> 💭 **Why not self-play with a single model?** Using Claude Code subagents or agent teams for both execution and review is technically possible, but tends to fall into **local minima** — the same model reviewing its own patterns creates blind spots.
>
> *Think of it like adversarial vs. stochastic bandits: a single model self-reviewing is the stochastic case (predictable reward noise), while cross-model review is adversarial (the reviewer actively probes weaknesses the executor didn't anticipate) — and adversarial bandits are fundamentally harder to game.*
>
> 💭 **Why two models, not more?** Two is the minimum needed to break self-play blind spots, and 2-player games converge to Nash equilibrium far more efficiently than n-player ones. Adding more reviewers increases API cost and coordination overhead with diminishing returns — the biggest gain is going from 1→2, not 2→4.
>
> Claude Code's strength is fast, fluid execution; Codex (GPT-6-Astra xhigh) is slower but more deliberate and rigorous in critique. These complementary styles — **speed × rigor** — produce better outcomes than either model talking to itself.

<a id="contents"></a>

## Contents

1. [More Than Just a Prompt](#more-than-just-a-prompt)
2. [Changelog](CHANGELOG.md)
3. [Quick Start](#quick-start) · install + first run
4. [Features](#features)
5. [Score Progression (Real Run)](#score-progression)
6. [Community Showcase — Papers Built with ARIS](#community-showcase)
7. [Awesome Community Skills & Extensions](#awesome-community-skills)
8. [Workflows](#workflows) · 13 named pipelines (W1 / W1.5 / W2 / W3 / W4 / W5 / W6 / Wiki / WM + Effort / Assurance / Oracle)
9. [Setup](#setup) · prerequisites / install / update / usage / [GPU server config](#gpu-server-setup)
10. [Customization](#customization) · per-skill config knobs
11. [Alternative Model Combinations](#alternative-model-combinations) · GLM / MiniMax / Kimi / etc.
12. [Community](#community)
13. [Citation](#citation)
14. [Star History](#star-history)
15. [Acknowledgements](#acknowledgements)
16. [License](#license)

---

<a id="more-than-just-a-prompt"></a>

## 1. 🎯 More Than Just a Prompt

> These are full pipelines — you can also use each workflow independently. Already have an idea? Skip to Workflow 1.5. Have results? Jump to Workflow 3. Got reviews? Jump to Workflow 4. Want persistent memory? Enable [Research Wiki](#-research-wiki--persistent-research-memory). See [Quick Start](#quick-start) for all commands and [Workflows](#workflows) for the full breakdown.

<a id="how-to-run"></a>

**Basic mode** — give ARIS a research direction, it handles everything:

```
/research-pipeline "factorized gap in discrete diffusion LMs"
```

**🔥 Targeted mode** — got a paper you want to improve? Give ARIS the paper + the code:

```
/research-pipeline "improve method X" — ref paper: https://arxiv.org/abs/2406.04329, base repo: https://github.com/org/project
```

ARIS reads the paper → finds its weaknesses → clones the codebase → generates ideas that specifically fix *those* weaknesses with *that* code → runs experiments → writes your paper. Like telling a research assistant: *"read this paper, use this repo, find what's missing, and fix it."*

> Mix and match: `ref paper` only = "what can be improved?", `base repo` only = "what can I build with this code?", both = "improve *this* paper using *this* code."

**🛠️ Build a feature** — already know what to build?

```
/research-implement-feature "add KV-cache reuse to the decoder" — base repo: https://github.com/org/project
```

Spine first, then one feature at a time, each with a runnable check. Every choice the request left open is written to an assumption ledger before the code that depends on it, and a different model family then reads the raw diff for the ones that went undeclared. It reports "the checks passed", never "the method works". Contributed by [@heroarmor](https://github.com/heroarmor).

**🔥 Rebuttal mode** — reviews just dropped? Don't panic. ARIS reads every concern, builds a strategy, and drafts a rebuttal that's grounded, structured, and under the character limit:

```
/rebuttal "paper/ + reviews" — venue: ICML, character limit: 5000
```

Three safety gates — rebuttal will NOT finalize if any fails:
- 🔒 **No fabrication** — every claim maps to paper/review/user-confirmed result
- 🔒 **No overpromise** — every promise is user-approved
- 🔒 **Full coverage** — every reviewer concern is tracked

Two outputs: `PASTE_READY.txt` (exact char count, paste to venue) + `REBUTTAL_DRAFT_rich.md` (extended version for manual editing).

<details>
<summary><b>Show rebuttal parameters</b> — venue, character limit (required), quick mode, auto experiment, stress test rounds, followup rounds</summary>

| Parameter | Default | What it does |
|-----------|---------|-------------|
| `venue` | `ICML` | Target venue (ICML/NeurIPS/ICLR/CVPR/ACL/AAAI/ACM) |
| `character limit` | — | **Required.** Hard character limit for rebuttal text |
| `quick mode` | `false` | Stop after parsing + strategy (Phase 0-3). See what reviewers want before drafting |
| `auto experiment` | `false` | Auto-run supplementary experiments via `/experiment-bridge` when reviewers ask for new evidence |
| `max stress test rounds` | `1` | How many times GPT-6-Astra xhigh stress-tests the draft |
| `max followup rounds` | `3` | Per-reviewer follow-up round limit |

</details>

**After acceptance** — your paper is in, now prepare the presentation:

```
/paper-slides "paper/"     # → Beamer PDF + PPTX + speaker notes + Q&A prep
/paper-poster-html "paper/" # → measurement-gated HTML/CSS poster → print-ready PDF
```

> *💡 From idea to paper to podium — one toolchain. 🌱*

<a id="whats-new"></a>

## 2. 📢 [Changelog →](CHANGELOG.md)

> 🎆 **Happy 2027! ARIS Year-End Update (2026-12-30)** — After a year of running autonomous research, our clearest lesson is that **an ever-heavier harness is the Bitter Lesson of the agent era**. With **zero new top-level workflows, zero persistent agents, and zero new standalone scripts**, this update trims the catalog to **85** skills (with an optional **`--profile core`** of **38** essentials), addresses five recurring pitfalls of auto-research (locking onto the first idea, stacking modules instead of simplifying, running low-value extra experiments, combinatorial novelty, and missing valuable anomalies), lets ARIS gradually learn **your personal research taste**, and upgrades **Launch Mindset writing** alongside **offline HTML/CSS+SVG → vector PDF figures**. [Read the full year-end note →](CHANGELOG.md#2026-12) ✨

Update copied skills · Claude Code `bash tools/smart_update.sh --apply` · Codex `bash tools/smart_update_codex.sh --apply`

<a id="quick-start"></a>
<a id="-quick-start"></a>

## 3. 🚀 Quick Start

```bash
# 1. Install skills — project-local symlinks (--profile core = 38 core skills; no-clone plugins: see Setup §9.2)
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git
bash Auto-claude-code-research-in-sleep/tools/install_aris.sh ~/your-project
# Codex mirror managed project install: bash Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh ~/your-codex-project

# 2. Register the Codex reviewer MCP (one-time) — restart Claude Code afterwards
npm install -g @openai/codex && codex login
claude mcp add codex -s user -- python3 "$(pwd)/Auto-claude-code-research-in-sleep/mcp-servers/codex-exec/server.py"
# Verify: `claude mcp list` must show  codex: python3 …/codex-exec/server.py - ✔ Connected

# 3. Run in Claude Code (inside your project directory; append `— key: value` to override defaults)
cd ~/your-project && claude
> /research-wiki init                                         # one-time: conditional memory & Personal Research Taste
> /idea-discovery "factorized gap in discrete diffusion LMs"  # W1: survey → ideas → pilot → plan
> /experiment-bridge                                          # W1.5: implement → review → smoke → GPU
> /auto-review-loop "your paper topic"                        # W2: review → fix → re-review overnight
> /paper-writing "NARRATIVE_REPORT.md" — illustration: html   # W3: Launch Mindset PDF + offline HTML/SVG figures
> /rebuttal "paper/ + reviews" — venue: ICML                  # W4: safe, grounded rebuttal
> /research-pipeline "your topic" — base repo: https://github.com/org/project  # Full pipeline on an existing repo
```

- **Inline overrides (`— key: value`, `AUTO_PROCEED` continues in the same turn by default):** [16 parameters & examples →](docs/CUSTOMIZATION.md#inline-overrides)
- **More workflows & input templates:** [W5 Resubmit / W6 Talk / W7 Proof / Meta-Optimize →](#workflows) · [`templates/`](templates/)
- **Optional CLI reviewers & worker bridges:** `antigravity`, `grok`, `claude-code` ([backend contract](skills/shared-references/reviewer-backends.md)) · standalone [`cursor-exec`](mcp-servers/cursor-exec/README.md) · full MCP table → [SETUP_GUIDE.md](SETUP_GUIDE.md#32-register-mcp-servers-optional)
- **Optional search sources & advanced setup:** DeepXiv / Exa / Keenable / WebRouter / Firecrawl · plugins · migrations · `strictMode` → [SETUP_GUIDE.md](SETUP_GUIDE.md#advanced-install) · [Setup summary](#setup) · [No Claude/OpenAI API?](#alternative-model-combinations)

<a id="features"></a>

## 4. ✨ Features

ARIS chains **85 composable skills** across the whole research lifecycle — literature & novelty → idea discovery → GPU experiments → autonomous review loop → paper writing → peer review — with **cross-model adversarial review** (Claude executes · GPT-6-Astra xhigh reviews · optional **GPT-5.5 Pro** via Oracle), anti-hallucination DBLP/CrossRef citations, a persistent **Research Wiki**, flexible model backends, human-in-the-loop checkpoints, and optional Feishu / Zotero / Obsidian / GPU integrations.

🔥 *And it scales to any agent's **ultracode-style deep mode** — the breadth/firepower pass adapts to the runtime (Claude Code ultracode + workflows on Opus 4.8, Codex `spawn_agent`, or plain sequential), feeding three roles: **breadth · cross-model review → accuracy · research wiki → memory**. However a loop is driven, it reports to the same cross-model jury + research wiki — **it can drive, never acquit**.*

<details>
<summary><b>Full feature list</b></summary>

- 📊 **85 composable skills** — mix and match, or chain into full pipelines (`/idea-discovery`, `/auto-review-loop`, `/paper-writing`, `/research-pipeline`). See [full catalog →](docs/SKILLS_CATALOG.md)
- 🔍 **Literature & novelty** — multi-source paper search (**[Zotero](docs/integrations/ZOTERO.md)** + **[Obsidian](docs/integrations/OBSIDIAN.md)** + **local PDFs** + arXiv/Scholar) + cross-model novelty verification
- 💡 **Idea discovery** — literature survey → brainstorm 8-12 ideas → novelty check → GPU pilot experiments → ranked report
- 🔄 **Auto review loop** — 4-round autonomous review, 5/10 → 7.5/10 overnight with 20+ GPU experiments
- 📝 **Paper writing** — narrative → outline → figures → LaTeX → PDF → auto-review (4/10 → 8.5/10), one command. Anti-hallucination citations via [DBLP](https://dblp.org)/[CrossRef](https://www.crossref.org)
- 🤖 **Cross-model collaboration** — Claude Code executes and GPT-6-Astra reviews; in Copilot CLI, `/auto-review-loop` uses the native complementary rubber-duck model and verifies the actual cross-family pair from host events. Optional: `— reviewer: oracle-pro` → **GPT-5.5 Pro** via [Oracle](https://github.com/steipete/oracle)
- 📝 **Peer review** — review others' papers as a conference reviewer, with structured scoring and meta-review
- 🖥️ **Review-driven experiments** — when GPT-6-Astra says "run an ablation", Claude auto-writes the script, rsyncs to GPU, runs in `screen`, collects results, folds back into the paper. Configure server in `CLAUDE.md` ([setup](#gpu-server-setup)), or rent from [Vast.ai](https://vast.ai) with `gpu: vast`
- 🔀 **Flexible models** — default Claude × GPT-6-Astra, also supports [GLM, MiniMax, Kimi, LongCat, DeepSeek, etc.](#alternative-model-combinations) — no Claude or OpenAI API required
- 🛑 **Human-in-the-loop** — configurable selection checkpoints. `AUTO_PROCEED=true` reports the choice and continues in the same turn; `false` asks for approval. Explicit Feishu interactive gates remain user-controlled
- 📱 **[Feishu/Lark notifications](docs/integrations/FEISHU.md)** — three modes: **off (default, recommended)**, push-only (webhook → mobile), interactive (approve/reject in Feishu). Zero impact when off

  <details>
  <summary>Preview: Push cards (group) &amp; Interactive chat (private)</summary>

  **Push Only** — group chat cards (experiment done, checkpoint, error, pipeline complete):

  <img src="assets/feishu_push.png" width="700" />

  **Interactive** — private chat with Claude Code (approve/reject, custom instructions):

  <img src="assets/feishu_interactive.jpg" width="700" />

  </details>

- 📚 **[Research Wiki](#-research-wiki--persistent-research-memory)** — persistent knowledge base across papers/ideas/experiments/claims. Failed ideas become anti-repetition memory — ARIS gets smarter every run. Inspired by [Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
- 🧩 **Extensible** — domain-specific skills welcome! Add a `SKILL.md` and open a PR. See [community skills](#awesome-community-skills) like [`dse-loop`](skills/dse-loop/SKILL.md) (architecture/EDA)

</details>

<a id="skills-catalog"></a>
<a id="-skills-catalog"></a>

ARIS ships **85+ skills** across literature, ideation, experiments, audit, writing, talks, patents, and meta-utilities — the full catalog (role / category / requirements per skill) lives in **[`docs/SKILLS_CATALOG.md`](docs/SKILLS_CATALOG.md)** to keep this README scannable.

<details>
<summary><b>Start here</b> — common entry points (use case → skill)</summary>

| Use case | Start here |
|---|---|
| End-to-end research (idea → paper) | [`/research-pipeline`](skills/research-pipeline/SKILL.md) |
| Idea discovery + method refinement | [`/idea-discovery`](skills/idea-discovery/SKILL.md) |
| Run experiments from a plan | [`/experiment-bridge`](skills/experiment-bridge/SKILL.md) |
| Auto review → fix → re-review | [`/auto-review-loop`](skills/auto-review-loop/SKILL.md) |
| Narrative → polished PDF | [`/paper-writing`](skills/paper-writing/SKILL.md) |
| Reply to peer reviews | [`/rebuttal`](skills/rebuttal/SKILL.md) |
| Port a paper to a new venue | [`/resubmit-pipeline`](skills/resubmit-pipeline/SKILL.md) |
| Paper → conference talk | [`/paper-talk`](skills/paper-talk/SKILL.md) |
| Persistent research memory | [`/research-wiki`](skills/research-wiki/SKILL.md) |
| Patent drafting (CN / US / EP) | [`/patent-pipeline`](skills/patent-pipeline/SKILL.md) |
| ARIS optimizes itself | [`/meta-optimize`](skills/meta-optimize/SKILL.md) |

</details>

→ **[Browse all 85 skills by category in the full catalog →](docs/SKILLS_CATALOG.md)**

---

<a id="score-progression"></a>

## 5. 📈 Score Progression (Real Run)

A real overnight 4-round run on an ML research project — the AI reviewer's score climbed **5.0/10 (borderline reject) → 7.5/10 (review-ready)** as the loop autonomously ran **20+ GPU experiments**, rewrote the narrative framing, and killed claims that didn't hold up, all without human intervention.

<details>
<summary>Round-by-round breakdown</summary>

| Round | Score | What Happened |
|-------|-------|---------------|
| Initial | 5.0/10 | Borderline reject |
| Round 1 | 6.5/10 | Added standard metrics, discovered metric decoupling |
| Round 2 | 6.8/10 | Key claim failed to reproduce, pivoted narrative |
| Round 3 | 7.0/10 | Large seed study killed main improvement claim |
| Round 4 | **7.5/10** ✅ | Diagnostic evidence solidified, **submission ready** |

</details>

<a id="community-showcase"></a>

## 6. 🏆 Community Showcase — Papers Built with ARIS

Real projects that used the full ARIS pipeline end-to-end. **The scores listed are AI-review signals ([CSPaper](https://cspaper.org/) / [Stanford Agentic Reviewer](https://paperreview.ai/)), not venue acceptances** — and since ARIS optimizes *through* AI-review loops, high AI scores are an expected byproduct, not proof of acceptance (human reviewers still bring literature / venue / community judgment an AI reviewer misses). **Used ARIS for a paper? Open an issue / PR to be featured!**

<details>
<summary>Papers + their AI-review signals (3)</summary>

| Paper | AI-review signal | Submission status | Built by | Notes |
|-------|:----------------:|-------------------|----------|-------|
| **CS Paper Submission** | [CSPaper](https://cspaper.org/) **8/10** — AI reviewer recommendation: "Top 50% of accepted papers, clear accept" | Submitted to a CS conference; awaiting official feedback | [@DefanXue](https://github.com/DefanXue) & [@Monglitay](https://github.com/Monglitay) | Full ARIS pipeline: idea → experiments → auto-review → paper writing. The quote is from CSPaper's simulated review, not an official venue review. |
| **AAAI 2026 Paper Submission** | [Stanford Agentic Reviewer](https://paperreview.ai/) **7/10** — AI reviewer recommendation: "Good paper, accept" | Submitted to AAAI 2026 Main Technical; awaiting official decision | [@xinbo820-web](https://github.com/xinbo820-web) | Pure **Codex CLI** (ARIS-Codex skills). The 7/10 signal comes from an AAAI-style Stanford Agentic Reviewer run, not an official AAAI acceptance result. |
| [UAV-CC](community_papers/UAV-CC.pdf) | Under review | Submitted to IEEE TGRS | [@wxx827](https://github.com/wxx827) | UAV change captioning benchmark. Claude Opus 4.6 (executor) + Codex GPT-5.5 xhigh (reviewer) + Cursor Opus 4.6 (assist). [PDF →](community_papers/UAV-CC.pdf) |

</details>

<details><summary>Reviewer screenshots</summary>
<br>
<img src="assets/community_showcase_8_10.png" width="700" alt="8/10 — CS Paper" />
<img src="assets/community_showcase_7_10_codex.png" width="700" alt="7/10 — AAAI 2026, Codex CLI" />
</details>

<a id="awesome-community-skills"></a>

## 7. 🧩 Awesome Community Skills & Extensions

Domain-specific skills and external projects contributed by the community. PRs welcome — just add a `skills/your-skill/SKILL.md` and open a PR!

> 💡 **How to use:** Community skills are not auto-wired into core workflows. To use one, ask your executor (Claude Code / OpenClaw / etc.) to read the skill's `SKILL.md`, then plug it into the appropriate workflow stage based on the description below.

🎉 **Community Skills (14):** [research-refine](skills/research-refine/SKILL.md) · [experiment-plan](skills/experiment-plan/SKILL.md) · [research-refine-pipeline](skills/research-refine-pipeline/SKILL.md) · [grant-proposal](skills/grant-proposal/SKILL.md) · [paper-slides](skills/paper-slides/SKILL.md) · [mermaid-diagram](skills/mermaid-diagram/SKILL.md) · [proof-writer](skills/proof-writer/SKILL.md) · [comm-lit-review](skills/comm-lit-review/SKILL.md) · [dse-loop](skills/dse-loop/SKILL.md) · [idea-discovery-robot](skills/idea-discovery-robot/SKILL.md) · [formula-derivation](skills/formula-derivation/SKILL.md) · [paper-illustration](skills/paper-illustration/SKILL.md) · [writing-systems-papers](skills/writing-systems-papers/SKILL.md) · [skills-codex](skills/skills-codex/)

🌐 **External Projects & Docs (18):** [Absent Author](#absent-author) · [rosetta](https://github.com/SyntaxSmith/rosetta) · [open-source-hardening-skills](https://github.com/zeyuzhangzyz/open-source-hardening-skills) · [CitationClaw](https://github.com/VisionXLab/CitationClaw) · [auto-hparam-tuning](https://github.com/zxh0916/auto-hparam-tuning) · [paper-to-course](https://github.com/KaguraTart/paper-to-course) · [deep-research-skills](https://github.com/Weizhena/deep-research-skills) · [paper-snowball-no-s2](https://github.com/yangchenghan2515/paper-snowball-no-s2) · [Antigravity Adaptation Guide](docs/ANTIGRAVITY_ADAPTATION.md) · [OpenClaw Adaptation Guide](docs/OPENCLAW_ADAPTATION.md) · [Cursor Adaptation Guide](docs/CURSOR_ADAPTATION.md) · [Codex+Claude Review Bridge](docs/CODEX_CLAUDE_REVIEW_GUIDE.md) · [Trae Adaptation Guide](docs/TRAE_ARIS_RUNBOOK_EN.md) · [MiniMax-AI/cli](https://github.com/MiniMax-AI/cli) · [posterly](https://github.com/Chenruishuo/posterly) · [Claude Fleet](https://github.com/tianyilt/claude-fleet) · [anti-defensive-writing-Skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill) · [OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay)

> 🙌 Thanks to every contributor! We fold the tables below to keep the README readable — but every skill and project here is equally valued. PRs always welcome!

<details>
<summary><b>🎉 Community Skills (14)</b> — click to expand</summary>

| Name | Domain | Description | Codex MCP? |
|------|--------|-------------|-----------|
| 🔬 [`research-refine`](skills/research-refine/SKILL.md) | General | Turn a vague idea into a problem-anchored, implementation-oriented method proposal. Best inserted between `/idea-discovery` and `/auto-review-loop` | Yes |
| 🧪 [`experiment-plan`](skills/experiment-plan/SKILL.md) | General | Turn a refined proposal into a claim-driven experiment roadmap with ablations, budgets, and run order | No |
| 🧭 [`research-refine-pipeline`](skills/research-refine-pipeline/SKILL.md) | General | One-shot chain: `/research-refine` → `/experiment-plan` for method refinement plus experiment planning | Yes |
| 📝 [`grant-proposal`](skills/grant-proposal/SKILL.md) | General | Grant proposal drafting (KAKENHI/NSF/NSFC/ERC/DFG/SNSF/ARC/NWO). Chains `/research-lit` → `/novelty-check` → `/research-review` → `/paper-illustration` | Yes |
| 🎤 [`paper-slides`](skills/paper-slides/SKILL.md) | General | Conference talk slides (beamer → PDF + PPTX) with speaker notes, full talk script + Q&A prep. Auto slide count from talk type | Yes |
| 📐 [`proof-writer`](skills/proof-writer/SKILL.md) | ML Theory | Rigorous theorem/lemma proof drafting — feasibility triage, dependency maps, honest blockage reports | No |
| 📡 [`comm-lit-review`](skills/comm-lit-review/SKILL.md) | Communications / Wireless | Domain-specific literature review — IEEE/ACM/ScienceDirect priority, venue tiering, PHY/MAC/transport/NTN taxonomy | No |
| 🏗️ [`dse-loop`](skills/dse-loop/SKILL.md) | Architecture / EDA | Autonomous design space exploration — iteratively run, analyze, and tune parameters (gem5, Yosys, etc.) | No |
| 🤖 [`idea-discovery-robot`](skills/idea-discovery-robot/SKILL.md) | Robotics / Embodied AI | Workflow 1 adaptation — grounds idea discovery in embodiment, benchmark, sim2real path, and real-robot safety constraints | Yes |
| 📐 [`mermaid-diagram`](skills/mermaid-diagram/SKILL.md) | General | Mermaid diagrams (20+ types) — free alternative to `paper-illustration`, no API key needed | No |
| 🔢 [`formula-derivation`](skills/formula-derivation/SKILL.md) | General | Research formula development — derivation, verification, and LaTeX formatting | No |
| 🖥️ [`writing-systems-papers`](skills/writing-systems-papers/SKILL.md) | Systems | Paragraph-level blueprint for 10-12 page systems papers (OSDI/SOSP/ASPLOS/NSDI/EuroSys) — page allocation, writing patterns, self-check | Yes |
| 🎨 [`paper-illustration`](skills/paper-illustration/SKILL.md) | General | AI-generated architecture diagrams via Gemini, built on [PaperBanana](https://github.com/dwzhu-pku/PaperBanana). Integrated into Workflow 3 | No |
| 🤖 [`skills-codex`](skills/skills-codex/) | General | Codex CLI sync pack mirroring the main research skills (incl. `result-to-claim`, `rebuttal`, `ablation-planner`) + the `shared-references/` support dir | — |

</details>

<details>
<summary><b>🌐 External Projects & Docs (18)</b> — click to expand</summary>

| Name | Domain | Description |
|------|--------|-------------|
| 🔎 [Absent Author](https://github.com/THUROI0787/absent-author) | Paper review / Author accountability | Sourced evidence catalog plus author self-check and reviewer screening skills, covering research steering, result verification, and writing quality. [Skills →](#absent-author) |
| 🪨 [rosetta](https://github.com/SyntaxSmith/rosetta) | Pro-tier ChatGPT MCP | Programmatic access to **ChatGPT Pro / `gpt-5.5-pro` / DeepResearch** from Node, via Chrome CDP Fetch interception + WebSocket second-leg streaming. Ships an MCP server for Claude Code / Codex / Cline — alternative implementation path to Oracle MCP for `— reviewer: oracle-pro` style high-tier review. Supports multi-turn, parallel concurrency, live token deltas, 15-min idle-timeout watchdog (long Pro thinks survive). MIT, by [@SyntaxSmith](https://github.com/SyntaxSmith) |
| 📣 [anti-defensive-writing-Skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill) | Press-release writing principle | "A paper is a launch, not a progress report": twelve rules against defensive writing — organize around the strongest advantage, pick the contest you win, every experiment has an argumentative duty, no self-weakening language. Skill (CN/EN) + copy-paste prompt. Four of its rules are folded into ARIS's writing contract. MIT, by [@Adkid-Zephyr](https://github.com/Adkid-Zephyr) |
| 🛡️ [open-source-hardening-skills](https://github.com/zeyuzhangzyz/open-source-hardening-skills) | DevOps / OSS | 10-skill pipeline to harden research code into production-ready open-source projects — audit, refactor, test, CI, docs, review |
| 📊 [CitationClaw](https://github.com/VisionXLab/CitationClaw) | General | Citation impact analysis — input paper title → citation crawling, scholar identification, tiered analysis, HTML dashboard |
| 🚀 [Antigravity Adaptation Guide](docs/ANTIGRAVITY_ADAPTATION.md) | General | Use ARIS skills in [Google Antigravity](https://antigravity.google/) — native SKILL.md support, dual model (Claude Opus 4.6 / Gemini 3.1 Pro), MCP setup, EN + [CN](docs/ANTIGRAVITY_ADAPTATION_CN.md) guides |
| 🐾 [OpenClaw Adaptation Guide](docs/OPENCLAW_ADAPTATION.md) | General | Use ARIS workflow methodology in [OpenClaw](https://github.com/All-Hands-AI/OpenHands) — skill-to-stage mapping, file-based orchestration, no Claude Code CLI needed |
| 🖱️ [Cursor Adaptation Guide](docs/CURSOR_ADAPTATION.md) | General | Use ARIS skills in [Cursor](https://www.cursor.com/) — `@`-reference skills, MCP setup, workflow mapping, state file recovery across sessions |
| 🖥️ [Trae Adaptation Guide](docs/TRAE_ARIS_RUNBOOK_EN.md) | General | Use ARIS skills in [Trae](https://www.trae.ai/) (ByteDance AI IDE) — EN + CN guides |
| 🎛️ [auto-hparam-tuning](https://github.com/zxh0916/auto-hparam-tuning) | General | Automatic hyperparameter tuning — AI agent reads project, plans strategy, runs experiments, analyzes TensorBoard, learns from results. Hydra-based |
| 🔁 [OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay) | Reproducibility | Records an agent run (Claude Code, Codex, OpenClaw, goose) and replays it offline, or forks it from any step onto a different model — so an overnight loop that went wrong can be re-examined without re-running it. Note: the trace stores the full request/response bytes, prompts and keys included — keep it where your unpublished work belongs. Apache-2.0. |
| 🔁 [Codex+Claude Review Bridge](docs/CODEX_CLAUDE_REVIEW_GUIDE.md) | General | Codex executes + Claude reviews via local `claude-review` MCP bridge with async polling |
| 📚 [paper-to-course](https://github.com/KaguraTart/paper-to-course) | Education | Convert research papers (PDF/LaTeX) into interactive six-module HTML courses with formula breakdowns, literature timelines, quizzes, and glossary tooltips — single bundled file, no server needed |
| 🤖 [MiniMax-AI/cli](https://github.com/MiniMax-AI/cli) | General | Official MiniMax CLI — text, image, video, speech, and music generation + web search. `skill/SKILL.md` follows the agentskills.io standard. Drop-in companion for the Alt B (MiniMax reviewer) setup |
| 🔎 [deep-research-skills](https://github.com/Weizhena/deep-research-skills) | General / Web Search | Modular web-search strategy bundle — per-source playbooks for Stack Overflow, GitHub Issues / error-string debugging, Chinese tech communities (CSDN / 掘金 / 知乎 / V2EX / Tencent + Aliyun cloud forums), and general web (Reddit / HN / Dev.to / Medium). Complements ARIS's academic-paper-focused [`/research-lit`](skills/research-lit/SKILL.md) stack with **non-academic** sources useful for debugging, version-compat tracking, and Chinese-language tech search. By [@Weizhena](https://github.com/Weizhena) |
| ❄️ [paper-snowball-no-s2](https://github.com/yangchenghan2515/paper-snowball-no-s2) | Literature / Citation snowballing | Turns a few seed papers (or a research question) into a scored reading list without the Semantic Scholar API: one citation hop via OpenAlex, local SPECTER2 ranking, and abstract scoring by Claude. macOS only for now; needs a free OpenAlex key. Apache-2.0, by [@yangchenghan2515](https://github.com/yangchenghan2515) |
| 🖼️ [posterly](https://github.com/Chenruishuo/posterly) | General / Posters | Academic conference posters as a single **HTML/CSS file → print-ready PDF** via headless Chromium (no LaTeX). A Claude Code skill — its gate machinery now powers ARIS’s default `/paper-poster-html`. By [@Chenruishuo](https://github.com/Chenruishuo) |
| 🛰️ [Claude Fleet](https://github.com/tianyilt/claude-fleet) | Dashboard / DevEx | Local **read-only** dashboard for many concurrent Claude Code / Codex windows — triage (working / waiting-on-you / done), one-click Focus, ~50ms full-text search across transcripts, skill/memory analytics. By [@tianyilt](https://github.com/tianyilt) |

</details>

<a id="absent-author"></a>

🔎 **[Absent Author](https://github.com/THUROI0787/absent-author)** by Ruoyu Zhao (City University of Hong Kong) and collaborators offers two skills for AI-assisted papers. [`paper-author-pass`](https://github.com/THUROI0787/absent-author/tree/main/skills/paper-author-pass) helps authors verify claims and citations before submission. [`paper-slop-screen`](https://github.com/THUROI0787/absent-author/tree/main/skills/paper-slop-screen) flags specific passages for reviewers to investigate.

<a id="workflows"></a>
<a id="-workflows"></a>

## 8. 🔄 Workflows

These skills compose into an end-to-end research lifecycle. Every workflow can run independently or chain through `/research-pipeline` (default `AUTO_WRITE=false` — delivers `NARRATIVE_REPORT.md`; pass `— auto_write: true, venue: <VENUE>` to continue into W3).

> ⚠️ **Human judgement stays in charge:** ARIS accelerates discovery, experiments, and auditing — always inspect assumptions, results, and novelty with your domain expertise.

### Full Pipeline 🚀

```text
                     /research-pipeline
                            |
                    W1   Idea Discovery
                            v
                    W1.5 Experiment Bridge
                         M0 -> M1 -> M2
                            |
                     /result-to-claim
             +--------------+--------------+
           Pivot         Continue       Supplement
        back to W1          |           back to W1.5
         or Stop            v
                    W2   Review & Fix
                            |
                    NARRATIVE_REPORT.md
                            | optional (auto_write: true, venue: ...)
                    W3   Paper Writing
                            | submission + external reviews
                    W4   Rebuttal

  Change venue -> W5 Resubmit    Accepted -> W6 Talk / Poster

  ==============================================================
  Research Wiki | Conditional Evidence | Personal Research Taste
  ==============================================================

  W7 Proof     /proof-orchestrator -> optional /lean-formalize
  WM Meta      /meta-optimize -> human approval -> /meta-apply
```

### Workflow Navigation

| Stage / Use case | Entry command | Core mechanism & key output | Deep guide |
|---|---|---|---|
| **Full pipeline** | `/research-pipeline "topic"` | W1 → W1.5 → Direction Check → W2 (`AUTO_WRITE=false` stops at `NARRATIVE_REPORT.md`; base-repo-first) | [Full Pipeline](docs/WORKFLOWS.md#full-pipeline) |
| **W1 Idea discovery** | `/idea-discovery "topic"` | Survey → Novelty/Necessity/Insight → parallel pilots (diagnostic negatives) → `FINAL_PROPOSAL.md` + `EXPERIMENT_PLAN.md` | [W1](docs/WORKFLOWS.md#workflow-1) |
| **Method & plan only** | `/research-refine-pipeline` | Problem anchor + minimal subtraction refinement → claim-driven VoI plan | [W1](docs/WORKFLOWS.md#workflow-1) |
| **W1.5 Experiment bridge** | `/experiment-bridge` | Base-repo-first code → cross-model review → M0 Sanity → M1 Smoke (explicit `GO`) → M2 GPUs | [W1.5](docs/WORKFLOWS.md#workflow-1-5) |
| **W2 Auto review loop** | `/auto-review-loop "topic"` | Stops positively only when `score ≥ 6` AND `ready/almost` (`medium`/`hard`/`nightmare`; trace-indexed memory) | [W2](docs/WORKFLOWS.md#workflow-2) |
| **W3 Paper writing** | `/paper-writing "NARRATIVE_REPORT.md"` | Claims-evidence matrix → Okabe-Ito/Type-42 plots + `figurespec`/`html` vectors → Launch Mindset PDF + 2 polish rounds | [W3](docs/WORKFLOWS.md#workflow-3) |
| **W4 Rebuttal** | `/rebuttal "paper/ + reviews"` | 3 safety gates + stress test (up to 5 rounds) → `PASTE_READY.txt` (unified or per-reviewer) | [W4](docs/WORKFLOWS.md#workflow-4) |
| **W5 Resubmit** | `/resubmit-pipeline` | Text-only venue port: no new experiments, frozen bib, physical isolation, 5-layer anonymity, `/kill-argument` | [W5 Guide](docs/RESUBMIT_AND_TALK.md) |
| **W6 Conference talk** | `/paper-talk "paper/"` | Outline → Beamer/PPTX + notes → `/slides-polish` → optional `assurance: conference-ready` | [W6 Guide](docs/RESUBMIT_AND_TALK.md) |
| **W7 Proof campaign** | `/proof-orchestrator` | Multi-day stateful proof runs · notation/structure gates · GPT Pro handoff · optional `/lean-formalize` | [W7](docs/WORKFLOWS.md#workflow-7) |
| **Feature / Patent** | `/research-implement-feature` · `/patent-pipeline` | Assumption-ledger incremental build · CN/US/EP patent drafting pipeline | [Catalog](docs/SKILLS_CATALOG.md) |

> Field notes: [Claude Code 两月 NeurIPS 指北](http://xhslink.com/o/7IvAJQ41IBA) · [开源 | 睡觉 Claude 自动跑实验改文](http://xhslink.com/o/5cBMTDigNXz) · ICLR 4→8.5/10 polish benchmark → [W3 Improvement Loop](docs/WORKFLOWS.md#auto-paper-improvement-loop).

<a id="-research-wiki--persistent-research-memory"></a>

### 📚 Research Wiki — Persistent Research Memory

Initialize once with `/research-wiki init` (pure Python stdlib; zero impact when absent). Records **Papers / Ideas / Experiments / Claims** plus 6-field **`## Conditional Evidence`** (distinguishing `negative` vs `mixed` outcomes with retry conditions — never a blind banlist) and **Personal Research Taste** (explicit vs candidate preferences; facts & proof standards remain independent). Auto-hooks, typed edges, spiral-learning example & subcommands → **[docs/WORKFLOWS.md#research-wiki](docs/WORKFLOWS.md#research-wiki)**.

<a id="workflow-m-meta-optimize--aris-optimizes-itself"></a>

### Workflow M: Meta-Optimize → Meta-Apply

Separate read-only analysis from privileged skill edits: `/meta-optimize` scans `.aris/meta/events.jsonl` and stages minimal candidate patches, and **only explicit human-invoked `/meta-apply <id>`** re-reviews the staged diff and lands it. Hook setup, diagram & optimization scope → **[docs/WORKFLOWS.md#workflow-m](docs/WORKFLOWS.md#workflow-m)**.

<a id="-effort-levels"></a>

### ⚡ Effort Levels

Every skill accepts `— effort: lite | balanced | max | beast` (~0.4× to ~5–8× breadth/depth; default `balanced`). Reviewer tier floors (regular `xhigh`, deep audits `ultra`), DBLP/CrossRef checks, reviewer independence, and integrity never drop. **Spec → [`effort-contract.md`](skills/shared-references/effort-contract.md)**

<a id="assurance-gate-effort-max--beast"></a>

### Assurance Gate (effort: max | beast)

Orthogonal to effort: `lite`/`balanced` ⇒ `draft` (reviewed draft); `max`/`beast` ⇒ `submission` (**four** mandatory fresh-thread audits: `/proof-checker`, `/paper-claim-audit`, `/citation-audit`, `/kill-argument`, with justified `NOT_APPLICABLE` allowed). `tools/verify_paper_audits.sh` exit `0` can still be `provisional` — `Submission-ready: yes` requires `submission`, `overall_assurance=accepted`, and all applicable gates passing (`integrity-forensics` default-on in Claude submission mode, opt-in in Codex). **Spec → [`assurance-contract.md`](skills/shared-references/assurance-contract.md)**

<a id="-optional-gpt-54-pro-via-oracle"></a>

### 🧿 Optional: Oracle Pro (`— reviewer: oracle-pro`)

Route reviewer-aware skills (`/proof-checker`, `/research-review`, `/experiment-audit`, `/rebuttal`, …) through **GPT-5.5 Pro** via [Oracle](https://github.com/steipete/oracle). Default stays Codex `xhigh`; falls back gracefully with a warning if Oracle is not installed. **Setup → [`reviewer-routing.md`](skills/shared-references/reviewer-routing.md)**

<a id="setup"></a>
<a id="-setup"></a>

## 9. ⚙️ Setup

> 📖 **Step-by-step setup & troubleshooting:** [`SETUP_GUIDE.md`](SETUP_GUIDE.md) ([中文](SETUP_GUIDE_CN.md)) covers the full 6-step macOS + Linux GPU walkthrough, Windows Poppler setup, plugin install (`#523`), legacy migrations, sandbox `strictMode`, and optional search sources.

<a id="prerequisites"></a>
<a id="101-prerequisites"></a>

### 9.1 Prerequisites

- **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)** (or [Codex CLI](skills/skills-codex/) / other adapted agents).
- **Codex reviewer MCP** (for review skills): `npm install -g @openai/codex && codex login`, then `claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"` (restart Claude Code).
- **LaTeX + Poppler** (Workflow 3 only): `latexmk` + `pdfinfo`/`pdffonts` (macOS/Linux/Windows commands → [SETUP_GUIDE.md §1.3](SETUP_GUIDE.md#13-latex-environment-optional)).

<a id="install-skills"></a>
<a id="102-install-skills"></a>
<a id="plugins"></a>
<a id="optional-codex-plugin-for-code-review"></a>

### 9.2 Install Skills

```bash
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git ~/aris_repo
cd ~/your-paper-project

# Claude Code (flat per-skill symlinks, manifest-tracked)
bash ~/aris_repo/tools/install_aris.sh --profile core                 # 38 core research skills
bash ~/aris_repo/tools/install_aris.sh --groups paper-core,lit-search # or pick by group / --skills NAME / --exclude NAME
bash ~/aris_repo/tools/install_aris.sh --all                          # all 85 skills (bare TTY opens checkbox picker)

# Codex mirror managed project install · Windows PowerShell
bash ~/aris_repo/tools/install_aris_codex.sh ~/your-codex-project
.\tools\install_aris.ps1 C:\path\to\your-project -Platform claude     # or -Platform codex
```

Plugins (`claude plugin install aris@aris` + `/aris:setup` · `codex plugin add aris@aris` · `#523`), copy/global installs, legacy `--from-old` / frozen-overlay migrations, `codex-plugin-cc`, and `strictMode` → **[SETUP_GUIDE.md § Advanced Install](SETUP_GUIDE.md#advanced-install)**.

<a id="103-update-skills"></a>

### 9.3 Update Skills

```bash
cd ~/aris_repo && git pull

# Symlink-managed project installs (reconciles new/removed/retired skills)
bash ~/aris_repo/tools/install_aris.sh ~/your-paper-project
bash ~/aris_repo/tools/install_aris_codex.sh ~/your-codex-project --reconcile

# Copied installs ONLY (do NOT use on symlink-managed projects; preserves custom files/symlinks)
# New upstream skills prompt on TTY; add --add-new or --skip-new non-interactively (--archive-retired is opt-in)
bash ~/aris_repo/tools/smart_update.sh --apply                               # Claude copy
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills         # Codex global copy dry-run
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills --apply # Codex global copy apply
```

<a id="104-usage"></a>

### 9.4 Usage

Common entry points live in [Quick Start](#quick-start); full per-workflow guides live in [Workflows](#workflows); inline overrides live in [docs/CUSTOMIZATION.md](docs/CUSTOMIZATION.md#inline-overrides).

<a id="105--auto-allow-for-overnight-runs-optional"></a>

### 9.5 🌙 Auto-Allow for Overnight Runs (Optional)

Add `mcp__codex__codex`, `mcp__codex__codex-reply`, `Write`, `Edit`, and `Skill(auto-review-loop)` to `permissions.allow` in `.claude/settings.local.json` to skip overnight permission prompts.

<a id="gpu-server-setup"></a>

- **GPU (optional):** Remote SSH · Local GPU · Vast.ai → **[docs/GPU_SETUP.md](docs/GPU_SETUP.md)** ([Vast.ai guide](docs/integrations/VAST_GPU_GUIDE.md)).
- **Integrations (optional):** [Zotero](docs/integrations/ZOTERO.md) · [Obsidian + arXiv](docs/integrations/OBSIDIAN.md) · [Feishu / Lark](docs/integrations/FEISHU.md) (auto-skip silently if unconfigured).

<a id="customization"></a>
<a id="-customization"></a>

## 10. 🎛️ Customization

Skills are plain Markdown — fork and tune them. Per-skill environment variables (GPU target, code review, reviewer routing, human checkpoints, paper-writing knobs) and parameter pass-through live in **[docs/CUSTOMIZATION.md](docs/CUSTOMIZATION.md)**.

<a id="deliberate-starts"></a>

**Reviewer quota tight?** The defaults are chosen for quality and stay as they are: skills start from natural language, and every review goes to the cross-model reviewer at its full tier. If a casual sentence starting a skill costs you quota, these are yours to opt into:

| Option | Saves | Costs |
|---|---|---|
| Paste the paragraph below into your project's `CLAUDE.md` | Skills starting from a sentence that merely resembles a trigger | You name the skill to start it. It is guidance to the model, not a guarantee |
| `— reviewer: manual` | Every reviewer call | You paste the review in yourself, so no unattended overnight run |
| `— effort: lite` | Papers read, ideas generated, rounds run | Nothing on the reviewer: its tier is never lowered |

```
Start ARIS skills or external reviewers only when I name an ARIS skill or explicitly
request an ARIS workflow. That request includes its child skills and reviewers;
continue under AUTO_PROCEED without asking for confirmation.
```

<a id="alternative-model-combinations"></a>

## 11. 🔀 Alternative Model Combinations

<a id="alt-a-glm--gpt"></a>

No Claude / OpenAI API? Swap in other providers — same cross-model architecture. ARIS ships **11 alternative routes** (Z.ai GLM, Alibaba Kimi/Qwen/MiniMax, free DeepSeek-V3.1 via ModelScope, OpenRouter as a pin-one-of-many reviewer backend, Codex-as-executor with Claude/Gemini reviewers, Antigravity as executor, or Claude Code / Codex with Gemini reviewing via AGY). Full routing table + per-route setup in **[docs/MODEL_COMBINATIONS.md](docs/MODEL_COMBINATIONS.md)**.

<a id="community"></a>

## 12. 💬 Community

**Domain-specific skills welcome!** The core skills cover general research workflows, but every field has its own tools and patterns. We welcome PRs that add new skills for your domain — EDA, bioinformatics, robotics, HPC, or anything else. Just add a `skills/your-skill/SKILL.md` and open a PR. See [`dse-loop`](skills/dse-loop/SKILL.md) for an example.

Join the WeChat group for discussion on Claude Code + AI-driven research workflows:

<img src="docs/wechat_group.jpg" alt="WeChat Group QR Code" width="300">

<a id="citation"></a>

## 13. 📖 Citation

If you use ARIS in your research, please cite:

```bibtex
@article{yang2026aris,
  title={ARIS: Autonomous Research via Adversarial Multi-Agent Collaboration},
  author={Yang, Ruofeng and Li, Yongcan and Li, Shuai},
  journal={arXiv preprint arXiv:2605.03042},
  year={2026}
}
```

<a id="star-history"></a>

## 14. ⭐ Star History

![GitHub stars](https://img.shields.io/github/stars/wanshuiyin/Auto-claude-code-research-in-sleep?style=social)

<a href="https://www.star-history.com/?repos=wanshuiyin%2FAuto-claude-code-research-in-sleep&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&theme=dark&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
 </picture>
</a>

<a id="acknowledgements"></a>

## 15. 🙏 Acknowledgements

**Codex native subagents** — Special thanks to [@harrytea](https://github.com/harrytea) for [#539](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/pull/539). The `aris-fanout-leaf` role lets Codex read papers, explore ideas from different angles, and extract proof obligations in parallel while keeping ranking and review independent.

**Inspired by** — 🧪 [AI Scientist](https://github.com/SakanaAI/AI-Scientist) (Sakana) · 📖 [AutoResearch](https://github.com/karpathy/autoresearch) (Karpathy) · 🔭 [FARS](https://analemma.ai/blog/introducing-fars/) (Analemma) · 🎨 [PaperBanana](https://github.com/dwzhu-pku/PaperBanana) (PKU).

**Core infra** — [Claude Code](https://docs.anthropic.com/en/docs/claude-code) (execution backbone) · [Codex CLI](https://github.com/openai/codex) (cross-model review via MCP).

**Integrations** — **Zotero** ([guide](docs/integrations/ZOTERO.md)): [zotero-mcp](https://github.com/54yyyu/zotero-mcp), [Zotero](https://www.zotero.org/). **Obsidian** ([guide](docs/integrations/OBSIDIAN.md)): [mcpvault](https://github.com/bitbonsai/mcpvault), [obsidian-skills](https://github.com/kepano/obsidian-skills) (by Obsidian CEO [Steph Ango](https://github.com/kepano)). **Feishu/Lark** ([guide](docs/integrations/FEISHU.md)): [feishu-claude-code](https://github.com/joewongjc/feishu-claude-code), [clawdbot-feishu](https://github.com/m1heng/clawdbot-feishu), [cc-connect](https://github.com/chenhg5/cc-connect), [lark-openapi-mcp](https://github.com/larksuite/lark-openapi-mcp).

**Paper-writing inspiration** — [claude-scholar](https://github.com/Galaxy-Dawn/claude-scholar) · [Research-Paper-Writing-Skills](https://github.com/Master-cai/Research-Paper-Writing-Skills) · [baoyu-skills](https://github.com/jimliu/baoyu-skills). **Community** — [awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) (featured).

**Platform adaptation** — 🤖 [@Falling-Flower](https://github.com/Falling-Flower) (Codex CLI adaptation via `spawn_agent`) · 🔧 [@No-518](https://github.com/No-518) (Codex skill maintenance) · 🖱️ [@YecanLee](https://github.com/YecanLee) ([Cursor guide](docs/CURSOR_ADAPTATION.md) + local GPU docs) · 🏆 [@DefanXue](https://github.com/DefanXue) & [@Monglitay](https://github.com/Monglitay) (first ARIS community paper, CS conference 8/10).

**Architecture & vision** — 💡 [@JingxuanKang](https://github.com/JingxuanKang): beyond code (training-check, result-to-claim, ablation-planner, watchdog, templates, session recovery), deeply shaped ARIS through discussions on compact mode, workflow state management, and the vision of autonomous research — many of today's core features (structured project files, context-aware session recovery) grew out of these conversations.

<a id="license"></a>

## 16. License

MIT
