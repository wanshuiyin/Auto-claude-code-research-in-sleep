# ARIS Workflows Deep Guide

> Detailed step-by-step guides, diagrams, parameter tables, case studies, and safety gates for ARIS workflows — kept out of the main [README](../README.md) so the homepage stays scannable.
>
> English | [中文版](WORKFLOWS_CN.md)

## Contents

- [Full Pipeline](#full-pipeline)
- [Workflow 1: Idea Discovery & Method Refinement](#workflow-1)
- [Workflow 1.5: Experiment Bridge](#workflow-1-5)
- [Workflow 2: Auto Research Loop](#workflow-2)
- [Workflow 3: Paper Writing Pipeline](#workflow-3) · [Auto Paper Improvement Loop](#auto-paper-improvement-loop)
- [Workflow 4: Rebuttal](#workflow-4)
- [Workflow 5: Resubmit Pipeline](#workflow-5) · [Workflow 6: Conference Talk Pipeline](#workflow-6)
- [Workflow 7: Proof Orchestrator](#workflow-7)
- [Research Wiki — Persistent Research Memory](#research-wiki)
- [Workflow M: Meta-Optimize & Meta-Apply](#workflow-m)
- [Effort Levels, Assurance Gate & Oracle Pro](#effort-and-assurance)

> **Important:** These tools accelerate research, but they do not replace your own critical thinking. Always inspect generated ideas, verify assumptions with domain expertise, and make the final research call yourself.

---

<a id="full-pipeline"></a>

## Full Pipeline

`/research-pipeline` chains W1 → W1.5 → Direction Check → W2 and delivers `NARRATIVE_REPORT.md` by default (`AUTO_WRITE=false`). Add `— auto_write: true, venue: <VENUE>` to continue directly into Workflow 3 (`/paper-writing`). W4 (`/rebuttal`) starts only after real external reviews arrive; W5 (`/resubmit-pipeline`) and W6 (`/paper-talk`) are standalone optional follow-ups.

```text
/research-pipeline  |  Stages 1-4
|
+-- W1    Idea Discovery  /idea-discovery
|         Survey -> ideas & pilots -> novelty check & review -> refine & plan
v
+-- W1.5  Experiment Bridge  /experiment-bridge
|         Build & review code -> M0 sanity -> M1 fair comparison
|         Scale up to M2 automatically only if M0 passes and M1 says GO
v
+-- Direction Check  /result-to-claim (checkpoint)
|   +-- Supplement -> W1.5 for one test per idea, then reassess
|   +-- Pivot      -> if a fair test refutes the idea, reselect in W1 or stop
|   `-- Stop       -> report the blocker or evidence gap
v   Continue only with evidence for the original objective
+-- W2    Auto Review Loop  /auto-review-loop
|         Review -> fix -> re-review (up to 4 rounds by default)
v   Proceed only if score >= 6/10 AND verdict is (ready or almost)
`-- Handoff  /result-to-claim (full check of the main claims)
    If supported -> NARRATIVE_REPORT.md  [default stop, AUTO_WRITE=false]

W3  Paper Writing  /paper-writing
    Run manually or enable Stage 5 with auto_write: true and a venue
    Plan -> figures -> write -> compile -> polish (2 rounds by default)
    Defaults   lite/balanced -> draft     max/beast -> submission
    Explicit assurance takes priority. Only submission needs 4 audit verdicts.

Independent workflows
    W4  External reviews after submission -> /rebuttal
    W5  Paper + prior reviews + new venue -> /resubmit-pipeline (text only)
    W6  Conference talk -> /paper-talk  |  Poster -> /paper-poster-html
    W7  Proofs -> /proof-orchestrator -> optional /lean-formalize
    WM  /meta-optimize -> human invokes /meta-apply <id> -> fresh review

Shared context (optional)
    Research Wiki   Conditional Evidence (negative vs mixed, when to retry)
    Research brief  Personal Research Taste guides topic selection
```

- **Key pipeline defaults:** `AUTO_WRITE=false` (stops at `NARRATIVE_REPORT.md`), `MAX_PIVOTS=1` (automatic direction changes across restarts), `RESUMABLE=true` (`.aris/runs/<run_id>.json`), `RENDER_HTML=true` (non-blocking HTML preview of `NARRATIVE_REPORT.md`).
- **Base-repo & subtraction discipline:** When `base repo:` is provided, `/research-pipeline` inspects the actual execution path first and prefers reusing existing modules, fixing configs, and making minimal incremental edits before writing new code.

---

<a id="workflow-1"></a>

## Workflow 1: Idea Discovery & Method Refinement

> **"What is the state of the art? Where are the gaps? How do we solve them?"**

Give a research direction — `/idea-discovery` runs the end-to-end discovery and refinement chain:

1. **Survey** the landscape (recent papers, open problems, recurring limitations)
2. **Brainstorm** 8–12 concrete ideas via cross-model review (GPT-6-Astra `xhigh` by default)
3. **Filter** by feasibility, compute cost, base-repo fit, and quick novelty check
4. **Validate** top ideas with deep **Novelty / Necessity / Insight** analysis (is it new, why is it necessary, what do we learn?) + devil's advocate review
5. **Pilot** top 2–3 ideas in parallel (30 min – 2 hr each). Negative pilots are **not** blindly erased: distinguish *hypothesis falsified*, *informative negative result*, and *inconclusive / retryable under changed conditions*, and record diagnostic evidence in the Wiki
6. **Rank** by empirical signal — favoring minimal `Baseline + X` subtraction wins over stacked complexity
7. **Refine** the top idea into a problem-anchored proposal via iterative cross-model review (`/research-refine`)
8. **Plan** claim-driven experiments with VoI gating, ablations, budgets, and run order (`/experiment-plan`)

Outputs: `IDEA_REPORT.md`, `refine-logs/FINAL_PROPOSAL.md`, and `refine-logs/EXPERIMENT_PLAN.md`.

```text
┌─────────────────────────────────────────────────────────────────┐
│              Idea Discovery & Method Refinement                  │
│                                                                  │
│   /research-lit    /idea-creator    /novelty-check               │
│   (find papers)    (brainstorm)     (Novelty/Necessity/Insight)  │
│         │               │                │                       │
│         ▼               ▼                ▼                       │
│   ┌──────────┐    ┌──────────┐     ┌──────────┐                │
│   │ Scan     │───▶│ Generate │────▶│ Check    │                │
│   │ local    │    │ 8-12     │     │ prior    │                │
│   │ papers + │    │ ideas    │     │ work +   │                │
│   │ search   │    │ + rank   │     │ insight  │                │
│   └──────────┘    └──────────┘     └──────────┘                │
│                         │                │                       │
│                         ▼                ▼                       │
│                   ┌──────────┐     ┌──────────┐                │
│                   │ Filter   │────▶│ External │                │
│                   │ by cost, │     │ LLM      │                │
│                   │ base repo│     │ evaluates│                │
│                   └──────────┘     └──────────┘                │
│                                          │                       │
│                   /research-refine       ▼                       │
│                   (refine method)   ┌──────────┐                │
│                         │          │ Freeze   │                │
│                         ▼          │ problem  │                │
│                   ┌──────────┐     │ anchor + │                │
│                   │ Baseline │◀───▶│ minimal  │                │
│                   │ + X /    │     │ method   │                │
│                   │ subtract │     └──────────┘                │
│                   └──────────┘          │                       │
│                         │               ▼                       │
│                   /experiment-plan  ┌──────────┐                │
│                         │          │ Claim +  │                │
│                         ▼          │ VoI      │                │
│                   ┌──────────┐     │ roadmap  │                │
│                   │ Plan     │────▶│          │                │
│                   │ runs     │     └──────────┘                │
│                   └──────────┘                                  │
│                                                                  │
│   Typical manual flow:                                           │
│   1. /research-lit "discrete diffusion models"                   │
│   2. /idea-creator "DLLMs post training"                         │
│   3. Review ranked ideas, pick top 2-3                           │
│   4. /novelty-check "top idea" (Novelty / Necessity / Insight)   │
│   5. /research-review "top idea" (critical feedback)             │
│   6. /research-refine "top idea" (problem anchor + method)       │
│   7. /experiment-plan (claim-driven VoI roadmap)                 │
│   8. /experiment-bridge → /auto-review-loop                      │
└─────────────────────────────────────────────────────────────────┘
```

- **Skills involved:** `research-lit` + `idea-creator` + `novelty-check` + `research-review` + `research-refine-pipeline`
- **One-command shortcut:** `/idea-discovery "your research direction"`
- **Human-in-the-loop:** At each `AUTO_PROCEED`-controlled selection checkpoint, `true` reports results and continues in the same turn; `false` asks for confirmation before continuing. Explicit gates such as Feishu interactive approval remain user-controlled.
- **Configuration:** Pilot budgets (max hours, timeout, GPU budget) live in [CUSTOMIZATION.md](CUSTOMIZATION.md).
- **Field notes:** [Claude Code 两月 NeurIPS 指北](http://xhslink.com/o/7IvAJQ41IBA)

---

<a id="workflow-1-5"></a>

## Workflow 1.5: Experiment Bridge

> **"I have a plan. Implement it, verify it cheaply, deploy it, and collect initial results."**

1. **Parse** `refine-logs/EXPERIMENT_PLAN.md`
2. **Implement** experiment scripts (base-repo-first; reuse existing code, add argparse/logging/seeds)
3. **Cross-model code review** — catches logic bugs before burning GPU hours (`CODE_REVIEW=true` by default)
4. **M0 — Sanity Check** — syntax/dry-run plus a minimal runnable check confirming code execution, shapes, and metrics
5. **M1 — Directional Smoke** — fair baseline comparison (or reuse an equivalent Pilot). Record high-variance single-seed drops as `UNCERTAIN`, not dead. Require explicit `GO` before autonomously expanding to M2
6. **M2 — Main Runs & Collection** — deploy full suite via `/run-experiment` (for large batched/dependent sweeps, use `/experiment-queue` so stuck upstream jobs cleanly mark dependents `blocked` instead of burning GPUs), monitor, and collect results for `/result-to-claim`

```text
┌─────────────────────────────────────────────────────────────────┐
│                Workflow 1.5: Experiment Bridge                    │
│                                                                  │
│   EXPERIMENT_PLAN.md                                             │
│         │                                                        │
│         ▼                                                        │
│   ┌──────────┐     ┌──────────┐     ┌────────────────────────┐  │
│   │ Executor │────▶│ Cross-   │────▶│ M0 Sanity Check        │  │
│   │ writes   │     │ model    │     │ (runnable + metrics)   │  │
│   │ code     │     │ code rev │     └───────────┬────────────┘  │
│   └──────────┘     └──────────┘                 │               │
│                                     AUTO_DEPLOY=false pauses     │
│                                     before first remote run      │
│                                                 ▼               │
│                                     ┌────────────────────────┐  │
│                                     │ M1 Directional Smoke   │  │
│                                     │ (fair baseline/pilot;  │  │
│                                     │  explicit GO required) │  │
│                                     └───────────┬────────────┘  │
│                                                 ▼               │
│   ┌──────────┐     ┌──────────┐     ┌────────────────────────┐  │
│   │ Collect  │◀────│ Monitor  │◀────│ M2 Main Experiment     │  │
│   │ results  │     │ progress │     │ (deploy via GPUs)      │  │
│   │          │     │ (+ W&B)  │     │                        │  │
│   └──────────┘     └──────────┘     └────────────────────────┘  │
│         │                                                        │
│         ▼                                                        │
│   /result-to-claim → Direction Check (Pivot / Continue / Supp.)  │
└─────────────────────────────────────────────────────────────────┘
```

- **Skills involved:** `experiment-bridge` + `run-experiment` + `monitor-experiment`
- **One-command shortcut:** `/experiment-bridge` (or `/experiment-bridge "my_plan.md"`)
- **Configuration:** `CODE_REVIEW`, `AUTO_DEPLOY` (when `false`, pauses before the first remote run), `SANITY_FIRST`, `MAX_PARALLEL_RUNS` → [CUSTOMIZATION.md](CUSTOMIZATION.md).

---

<a id="workflow-2"></a>

## Workflow 2: Auto Research Loop

> **"Review my paper, fix what's wrong, repeat until the evidence supports stopping."**

1. **Deep review** — GPT-6-Astra `xhigh` reviews the current draft / claims / experiments and identifies weaknesses
2. **Fix** — implement fixes (rewrite sections, add baselines, or run new experiments via `/run-experiment`); cost-prohibitive fixes are skipped and flagged for manual follow-up (no hardcoded hour threshold)
3. **Re-evaluate** — collect results via `/monitor-experiment`, update draft, feed back to the reviewer
4. **Repeat** — stops positively only when **`score ≥ 6 AND verdict ∈ {ready, almost}`**. Default `MAX_ROUNDS = 4` is a safety cap (hitting the cap does **not** mean passed). Auto-resumes from `REVIEW_STATE.json` after context compaction

```text
┌─────────────────────────────────────────────────────────────┐
│                    Auto Review Loop                          │
│                                                              │
│   /research-review          /auto-review-loop                │
│   (single deep review)      (autonomous loop)                │
│         │                         │                          │
│         ▼                         ▼                          │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐               │
│   │ External │──▶│ Implement│──▶│ Monitor  │──▶ repeat     │
│   │ LLM      │   │ fixes    │   │ results  │    until       │
│   │ reviews  │   │ & run    │   │          │  score≥6 AND   │
│   └──────────┘   │ exprs    │   └──────────┘  ready/almost  │
│                  └──────────┘                                │
│                                                              │
│   When reviewer suggests a new method direction:             │
│   /novelty-check — verify novelty, necessity & insight       │
│                                                              │
│   Supporting skills:                                         │
│   /run-experiment    — deploy to local/remote/vast.ai GPU     │
│   /analyze-results   — stats + 3-step anomaly triage          │
│   /monitor-experiment — check progress, collect results      │
└─────────────────────────────────────────────────────────────┘
```

**What to pass as argument?**
- `/auto-review-loop "factorized gap in discrete diffusion LMs"` — broad topic; skill gathers project docs
- `/auto-review-loop "focus on Section 3-5, our CRF results are weak"` — targeted scope
- `/auto-review-loop` — reads project files and infers the topic

**Reviewer difficulty levels:**

| Level | What changes | Use when |
|-------|-------------|----------|
| `medium` (default) | Standard cross-model review | Daily iteration |
| `hard` | + Debate Protocol (executor rebuts, reviewer rules); compact `review-stage/REVIEWER_MEMORY.md` is active across all difficulty levels | Tougher feedback |
| `nightmare` | + reviewer reads the repo directly via `codex exec` + adversarial verification | Top-venue stress test |

```bash
/auto-review-loop "topic" — difficulty: nightmare
```

**Memory & trace hygiene:**
- Under default `trace: full`, raw reviewer critiques are archived under `.aris/traces/`, keeping `review-stage/REVIEWER_MEMORY.md` compact (unresolved-issue index + pointers).
- Under `trace: meta` or `trace: off`, full feedback stays inline inside `REVIEWER_MEMORY.md` so no critique is lost.

**Key safety features:**
- **MAX_ROUNDS = 4** — prevents runaway loops (cap hit ≠ positive verdict)
- **Cost-prohibitive experiments skipped** — flagged for manual follow-up
- **Prefer reframing over unnecessary new experiments** — lower-cost path when both resolve the weakness
- **No hiding weaknesses** — explicit rule against gaming scores
- **Fix before re-review** — implement actual fixes before resubmitting
- **Compact recovery** — persists `REVIEW_STATE.json` every round for automatic resumption

- **Skills involved:** `auto-review-loop` + `research-review` + `novelty-check` + `run-experiment` + `analyze-results` + `monitor-experiment`
- **Field notes:** [开源 | 睡觉 Claude 自动跑实验改文](http://xhslink.com/o/5cBMTDigNXz)

---

<a id="workflow-3"></a>

## Workflow 3: Paper Writing Pipeline

> **"Turn my research narrative into a compiled, audited LaTeX PDF."** Requires local LaTeX + Poppler — see [SETUP_GUIDE.md §1.3](../SETUP_GUIDE.md#13-latex-environment-optional).

1. **Narrate** — write `NARRATIVE_REPORT.md` using [`templates/NARRATIVE_REPORT_TEMPLATE.md`](../templates/NARRATIVE_REPORT_TEMPLATE.md)
2. **Plan** — `/paper-plan` builds the claims-evidence matrix + section plan (Launch Mindset narrative structure; ~120–180-word abstract by default, adjusted to venue rules)
3. **Figures** — `/paper-figure` generates data-driven plots (Okabe-Ito / NPG palettes, TrueType `pdf.fonttype=42`, `pdffonts` check to prevent Type 3 rejections) and LaTeX tables
4. **Illustrations** — choose via `— illustration: <mode>` (default **`figurespec`** deterministic JSON → SVG; also `html` offline HTML/CSS+SVG → vector PDF, `codex-image2`, `gemini`, `mermaid`, `false`)
5. **Write** — `/paper-write` drafts section-by-section LaTeX with real DBLP/CrossRef BibTeX and de-AI polish
6. **Compile** — `/paper-compile` builds the PDF, fixes errors, checks page limits and embedded fonts
7. **Improve** — `/auto-paper-improvement-loop` runs 2 rounds of content review + format compliance check

To review a paper against local source files, run [`/citation-audit --local-sources <manifest.json>`](../skills/citation-audit/SKILL.md#step-25-build-local-citation-evidence-packets-opt-in).

```text
┌─────────────────────────────────────────────────────────────┐
│                   Paper Writing Pipeline                      │
│                                                               │
│   /paper-plan      /paper-figure     /paper-write             │
│   (outline)        (plots & tables)  (LaTeX draft)            │
│        │                │                 │                   │
│        ▼                ▼                 ▼                   │
│   ┌──────────┐    ┌──────────┐     ┌──────────┐              │
│   │ Claims-  │───▶│ Plots +  │────▶│ Section  │──┐           │
│   │ Evidence │    │ vectors  │     │ by       │  │           │
│   │ Matrix + │    │ (Okabe-  │     │ section  │  │           │
│   │ Launch   │    │ Ito,     │     │ LaTeX    │  │           │
│   │ Plan     │    │ Type-42) │     │ draft    │  │           │
│   └──────────┘    └──────────┘     └──────────┘  │           │
│        │                                          │           │
│        │         /paper-compile                   │           │
│        │         (PDF + pdffonts check)           │           │
│        │              │                           │           │
│        ▼              ▼                           ▼           │
│   ┌──────────────────────────────────────────────────┐       │
│   │ NARRATIVE_REPORT.md ──► PAPER_PLAN.md ──► paper/ │       │
│   │    (input)             (outline)      (LaTeX+PDF)│       │
│   └──────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

**Figure & illustration modes:**
- **`illustration: figurespec` (default):** Deterministic FigureSpec JSON → clean editable SVG via `/figure-spec`.
- **`illustration: html`:** Offline HTML/CSS + SVG → vector PDF (+ PNG preview) in a sandboxed headless Chromium run (`offline=True`, no ServiceWorker/WebSocket). If Playwright/Chromium is unavailable, it keeps the HTML source and marks PDF verification as unverified rather than crashing.
- **`illustration: codex-image2`:** Codex-native image generation via ChatGPT Plus/Pro quota (no Gemini key).
- **`illustration: gemini`:** AI-generated architecture diagrams via `GEMINI_API_KEY` (Google AI Studio).
- **`illustration: mermaid`:** Free text-to-diagram SVG via `/mermaid-diagram`.
- **`illustration: false`:** Skip architecture illustrations entirely.

**Other key features:**
- **Claims-Evidence Matrix** — every claim maps to evidence, every experiment has an argumentative duty
- **Clean `.bib`** — automated pruning of uncited entries (948 → 215 lines in testing) with verified [DBLP](https://dblp.org) / [CrossRef](https://www.crossref.org) entries
- **Launch Mindset prose** — crisp ~120–180-word abstract by default (venue limits take priority), flexible sections (5–8 depending on paper type), and de-AI polish
- **Font & page verification** — `pdffonts` embedded-font / no-Type-3 check + `pdftotext` main-body page-limit check

**Output & `submission-ready` honesty:**
- At default `effort: balanced` (`assurance: draft`), `/paper-writing` produces a **reviewed draft** inside `paper/` (LaTeX source, clean `.bib`, compiled PDF).
- It may be marked `Submission-ready: yes` **only** when run at `effort: max | beast` (or explicit `assurance: submission`), `tools/verify_paper_audits.sh` passes all **four** mandatory audits (`proof-checker`, `paper-claim-audit`, `citation-audit`, `kill-argument`) with `overall_assurance=accepted`, and all other applicable gates pass. See [Effort Levels & Assurance Gate](#effort-and-assurance).

**Tested end-to-end:** Generated a 9-page ICLR 2026 theory paper (7 sections, 29 citations, 4 figures, 2 comparison tables) from a single `NARRATIVE_REPORT.md` — zero compilation errors, zero undefined references.

<a id="auto-paper-improvement-loop"></a>

### Auto Paper Improvement Loop

After drafting, `/auto-paper-improvement-loop` runs 2 rounds of GPT-6-Astra `xhigh` content review → fix → recompile, plus a final format compliance pass.

**Score progression (real test — ICLR 2026 theory paper):**

| Round | Score | Key Changes |
|-------|-------|-------------|
| Round 0 | 4/10 (content) | Baseline generated paper |
| Round 1 | 6/10 (content) | Fixed assumptions, softened claims, renamed notation |
| Round 2 | 7/10 (content) | Added synthetic validation, stronger limitations |
| Round 3 | 5 → 8.5/10 (format) | Removed hero fig, split appendix, compressed conclusion, float spacing |

Final: 8 pages main body (ICLR limit: 9), 0 overfull hbox, ICLR-compliant (content 4 → 7/10; format 5 → 8.5/10).

<details>
<summary>Round 1 fixes (6 items)</summary>

1. **CRITICAL — Assumption-model mismatch**: Replaced a boundedness assumption that contradicted the distributional family with a tail-compatible assumption and formal truncation bridge.
2. **CRITICAL — Theory-practice gap**: Softened "validate" → "demonstrate practical relevance" between idealized theory encoders and learned nonlinear encoders, with explicit disclaimer.
3. **MAJOR — Missing quantitative metrics**: Added parameter count table (latent vs total) with honest system-cost accounting.
4. **MAJOR — Theorem not self-contained**: Added "Interpretation" paragraph listing all dependencies explicitly.
5. **MAJOR — Overclaim in novelty statement**: Scoped broad "first convergence guarantee" to precise conditions.
6. **MAJOR — Notation confusion**: Renamed a clashing symbol and added a Notation paragraph.

</details>

<details>
<summary>Round 2 fixes (4 items)</summary>

1. **MAJOR — Missing theory-aligned experiments**: Added a synthetic validation subsection testing the two main theoretical predictions under controlled conditions.
2. **MAJOR — Overclaim softening**: Replaced strong equivalence claims with appropriately hedged language across all files.
3. **MAJOR — Informal theoretical argument**: Formalized an informal justification into a proposition with explicit error bounds.
4. **MINOR — Weak limitations**: Expanded to list all assumptions and acknowledge missing standard evaluations.

</details>

<details>
<summary>Round 3 format fixes (8 items)</summary>

1. Removed hero figure block (saved ~0.7 pages)
2. Compressed conclusion from 15 → 9 lines
3. Moved synthetic validation to Appendix A
4. Moved comparison tables to Appendix B
5. Fixed overfull hbox (85pt) with `\resizebox`
6. Added compact float spacing (`\captionsetup`, `\textfloatsep`)
7. Inlined centered question block in introduction
8. Tightened `itemize` environments

</details>

---

<a id="workflow-4"></a>

## Workflow 4: Rebuttal

> **"Reviews are in. Draft a safe, grounded rebuttal within the venue rules."**

1. **Parse** — normalize reviews and venue constraints (character limit, format, text-only rules)
2. **Atomize** — split each review into issue cards (type, severity, reviewer stance)
3. **Strategize** — global themes, per-reviewer priorities, character budget, blocked claims
4. **Evidence sprint** (optional) — if `auto experiment: true`, run supplementary experiments via `/experiment-bridge`
5. **Draft** — global opener + numbered per-reviewer responses + meta-reviewer closing
6. **Safety check** — 6 lints: coverage, provenance, commitment, tone, consistency, character limit
7. **Stress test** — internal skeptical cross-model review (Claude mainline: 1 base round + targeted escalation for critical reviewers, up to 5 total; Codex mirror: 1 round)
8. **Finalize** — controlled by `VENUE_MODE`: `single_document` emits `PASTE_READY.txt` (exact char count) + `REBUTTAL_DRAFT_rich.md`; `per_reviewer_thread` emits separate `Reviewer_<ID>_response.md` files (skipping `PASTE_READY.txt`)
9. **Follow-up rounds** — delta replies for reviewer discussions

```text
┌─────────────────────────────────────────────────────────────────┐
│                   Workflow 4: Rebuttal                            │
│                                                                  │
│   Reviews arrive                                                 │
│         │                                                        │
│         ▼                                                        │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ Parse &  │────▶│ Strategy │────▶│ Evidence │               │
│   │ atomize  │     │ plan     │     │ sprint   │               │
│   │ reviews  │     │          │     │(optional)│               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                                          │                       │
│                                          ▼                       │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ Finalize │◀────│ Cross-   │◀────│ Draft    │               │
│   │ PASTE +  │     │ model    │     │ rebuttal │               │
│   │ RICH     │     │ stress   │     │          │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│         │                                                        │
│         ▼                                                        │
│   Follow-up rounds (delta replies, per-reviewer threads)         │
└─────────────────────────────────────────────────────────────────┘
```

**Parameters:**

| Parameter | Default | What it does |
|-----------|---------|-------------|
| `venue` | `ICML` | Target venue (ICML/NeurIPS/ICLR/CVPR/ACL/AAAI/ACM) |
| `character limit` | — | **Required.** Hard character limit for rebuttal text |
| `quick mode` | `false` | Stop after parsing + strategy (Phase 0–3) before full drafting |
| `auto experiment` | `false` | Auto-run supplementary experiments via `/experiment-bridge` |
| `stress test rounds` | `1` (base) | Claude mainline escalates for critical reviewers up to 5 rounds total; Codex mirror runs 1 round |
| `VENUE_MODE` | `single_document` | `single_document` emits `PASTE_READY.txt` + `REBUTTAL_DRAFT_rich.md`; `per_reviewer_thread` emits `Reviewer_<ID>_response.md` files |
| `max followup rounds` | `3` | Per-reviewer follow-up round limit |

**Three safety gates — rebuttal will NOT finalize if any fails:**
- **Provenance** — every claim maps to paper / review / user-confirmed result. No fabrication.
- **Commitment** — every promise is user-approved. No overpromising.
- **Coverage** — every reviewer concern is tracked. Nothing disappears.

---

<a id="workflow-5"></a>

## Workflow 5: Resubmit Pipeline

Port a polished paper from venue A → B under **hard, non-overridable guardrails** (no new experiments, no bib edits, no framework changes, never overwrites prior submissions) via physical isolation, 5-layer anonymity checks, `--soft-only` audits, whitelist microedits, and `/kill-argument`.

→ **Full flow & constraints:** [docs/RESUBMIT_AND_TALK.md](RESUBMIT_AND_TALK.md)

<a id="workflow-6"></a>

## Workflow 6: Conference Talk Pipeline

`/paper-talk` turns an accepted paper into a talk: outline → `/paper-slides` (Beamer PDF + editable PPTX + speaker notes + Q&A) → `/slides-polish` (per-page Codex visual pass) → optional `assurance: conference-ready` audit gate.

→ **Full flow:** [docs/RESUBMIT_AND_TALK.md](RESUBMIT_AND_TALK.md)

---

<a id="workflow-7"></a>

## Workflow 7: Proof Orchestrator

> **"This proof will take a week and three tools. Keep every attempt, audit, and escalation on the record."**

Standalone theory track for multi-day theorem campaigns (`/proof-orchestrator`, distinct from single-pass drafting via `/proof-writer` and optional formal obligations via `/lean-formalize`):

1. **Freeze target** — exact theorem, assumptions, quantifiers, allowed sources; new run or continuation
2. **Maintain local evidence** — run directory with `task.md`, `materials.md`, stable source snapshots
3. **Attempt locally** — full proof, disproof, counterexample, or diagnosis; stall isolates the smallest hard obligation
4. **Audit correctness** — claims labeled proved / imported / conjectural / repaired / unsupported
5. **Edit for exposition** — 7-line notation scorecard + top-down acyclic derivation-structure gate
6. **GPT Pro handoff** — packages stalled proof into `browser-prompt.md`, `source-manifest.md`, `handoff.md`
7. **Re-audit returned proof** — format repair only, then full correctness audit + exposition gates → `final.md`

```text
┌─────────────────────────────────────────────────────────────────┐
│              Workflow 7: Proof Orchestrator                     │
│                                                                 │
│   Theorem arrives (new run, or continuation of a prior run)     │
│         │                                                       │
│         ▼                                                       │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ Freeze   │────▶│ Local    │────▶│ Correct- │               │
│   │ target + │     │ proof    │     │ ness     │               │
│   │ evidence │     │ attempt  │     │ audit    │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                         │                │                      │
│                  LOCAL_BLOCKED     ┌──────────┐                │
│                         │          │ Notation │                │
│                         │          │ + struct │──▶ final.md    │
│                         │          │ gates    │                │
│                         │          └──────────┘                │
│                         ▼                                       │
│   ┌───────────────────────────────────────────┐                │
│   │ GPT Pro handoff package                   │                │
│   │ browser-prompt.md · source-manifest.md ·  │                │
│   │ handoff.md — you drive the browser        │                │
│   └───────────────────────────────────────────┘                │
│                         │                                       │
│                         ▼                                       │
│   gpt-pro-output.md → format repair → re-audit → gates → final │
│                                                                 │
│   Optional: DeepSeek adversarial audit via llm-chat MCP         │
│   → validated locally → run-local provisional evidence          │
│   Optional: /lean-formalize for formal Lean obligations         │
│                                                                 │
│   State: prompts/<run-id>/ — completed runs are append-only;    │
│   new runs reuse only audited claims                            │
└─────────────────────────────────────────────────────────────────┘
```

- **Standalone by design:** No W1–W6 step invokes `/proof-orchestrator`; `/proof-checker` owns the submission audit gate in W3.
- **Continuation:** Point it at a prior run (`next.md` / `redo.md`) to open a fresh run directory reusing only audited claims.

---

<a id="research-wiki"></a>

## Research Wiki — Persistent Research Memory

> **"Stop re-deriving. Start compounding."** — inspired by [Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)

Initialize once with `/research-wiki init` (creates `research-wiki/`; pure Python stdlib, zero dependencies; all hooks guard on `if research-wiki/ exists`).

**Automatic hooks:**

| When | What happens | Wiki action |
|------|-------------|-------------|
| `/research-lit` finds papers | Papers auto-ingested | `papers/<slug>.md` created, edges added, `query_pack.md` rebuilt |
| `/idea-creator` runs | Reads wiki first | Failed/mixed ideas surface **conditions & retry rules**, gaps seed search, Taste steers ranking |
| `/idea-creator` finishes | ALL ideas written back | Recommended, mixed, and negative ideas → `ideas/<id>.md` |
| `/result-to-claim` (standalone) | Experiment linked | Adds experiment page & `supports`/`invalidates` edges (claim proof status stays owned by `/proof-checker`); inside `/research-pipeline`, Direction Check skips Wiki writes and the parent pipeline writes `## Conditional Evidence` on pivots |
| 3+ ideas fail | Re-ideation suggested | Prompts re-running `/idea-creator` with accumulated failure conditions |

**Four entities & typed edges (`graph/edges.jsonl`):**

| Entity | What it stores | Example |
|--------|---------------|---------|
| **Paper** | Thesis, method, limitations, reusable ingredients | `paper:chen2025_factorized_gap` |
| **Idea** | Hypothesis, status (`proposed` / `mixed` / `negative` / `positive`), retry conditions | `idea:001` |
| **Experiment** | Metrics, verdict, hardware, duration | `exp:001` |
| **Claim** | Testable statement + evidence status (`reported` / `supported` / `invalidated`) | `claim:C1` |

```text
paper --extends--> paper              idea --inspired_by--> paper
paper --contradicts--> paper          idea --tested_by--> experiment
paper --addresses_gap--> gap          experiment --supports--> claim
paper --supersedes--> paper           experiment --invalidates--> claim
```

**Conditional Evidence & Personal Research Taste:**
- **`## Conditional Evidence` (6 fields):** *prediction · conditions · observations · interpretation · retry conditions · evidence*. Mixed results are never lumped into a blind banlist.
- **Personal Research Taste:** Separates *explicit preferences* (recorded directly) from *candidate preferences* (inferred from choices, awaiting confirmation). Taste influences topic selection, simplicity, and exploration risk — **facts, negative results, and proof standards always remain independent**.
- **`query_pack.md` budget protection:** Reserves dedicated character budget for `negative` ideas and open gaps so long background text never truncates failure lessons (`Personal Research Taste` lives in the research brief).

**Spiral learning example:**
```text
Round 1: read 15 papers → idea A → experiment → negative
         wiki records: "A OOMs at batch>32; retry only with gradient checkpointing"

Round 2: /idea-creator reads wiki → idea D avoids A's trap → mixed result
         wiki records: "D helps small models, regresses on large"

Round 3: /idea-creator combines D's condition with a simpler design → idea F → supported
```

**Subcommands:**
```text
/research-wiki init                                # initialize wiki
/research-wiki ingest "paper title" — arxiv: xxx   # manually add a paper
/research-wiki query "topic"                       # rebuild query_pack.md
/research-wiki update idea:001 — outcome: mixed    # update entity (preserves notes)
/research-wiki lint                                # health check
/research-wiki stats                               # counts overview
```

---

<a id="workflow-m"></a>

## Workflow M: Meta-Optimize & Meta-Apply

> **"Analyze my usage patterns, stage candidate improvements, and apply only what I approve."**

Inspired by [Meta-Harness](https://arxiv.org/abs/2603.28052) (Lee et al., 2026). Read-only proposal generation (`/meta-optimize`) is strictly separated from privileged skill mutation (`/meta-apply`, explicit-only).

**One-time setup (normal terminal):**
```bash
mkdir -p .claude .aris/meta tools/meta_opt
# Only copy settings.json if it does not exist yet; otherwise merge the `hooks` block manually
[ -e .claude/settings.json ] || cp Auto-claude-code-research-in-sleep/templates/claude-hooks/meta_logging.json .claude/settings.json
cp -n Auto-claude-code-research-in-sleep/tools/meta_opt/*.sh tools/meta_opt/ || true
chmod +x tools/meta_opt/*.sh
claude   # hooks active immediately
```

**Usage (after 5+ runs):**
```text
> /meta-optimize                        # analyze current project, stage candidate patches
> /meta-optimize "auto-review-loop"     # focus on one skill
> /meta-optimize --global               # analyze trends across all projects
> /meta-apply 1                         # explicitly review diff & apply staged patch #1
```

```text
┌─────────────────────────────────────────────────────────────────┐
│             Workflow M: Meta-Optimize → Meta-Apply              │
│                                                                  │
│   Normal ARIS usage (W1–W4)                                      │
│         │ (hooks log events passively)                           │
│         ▼                                                        │
│   .aris/meta/events.jsonl  (+ ~/.aris/meta/events.jsonl)         │
│         │                                                        │
│         ▼                                                        │
│   /meta-optimize (read-only producer)                            │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ Analyze  │────▶│ Stage    │────▶│ Reviewer │               │
│   │ patterns │     │ minimal  │     │ checks   │               │
│   │          │     │ patches  │     │ proposal │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                                          │                       │
│                                          ▼                       │
│                                    Human invokes:                │
│                                    /meta-apply <id>              │
│                                    (re-reviews actual diff       │
│                                     before landing)              │
└─────────────────────────────────────────────────────────────────┘
```

**What gets optimized:** skill prompts, default parameters (`difficulty`, `MAX_ROUNDS`, `threshold`), convergence rules, and error-handling recovery patterns. Research artifacts (papers, code, experiments) are untouched.

---

<a id="effort-and-assurance"></a>

## Effort Levels, Assurance Gate & Oracle Pro

### Effort Levels

Every skill accepts `— effort: lite | balanced | max | beast`, scaling breadth/depth from ~0.4× to ~5–8× (`balanced` is default). What never drops at any level: reviewer reasoning tier floor (regular `xhigh`; deep audits `ultra`), DBLP/CrossRef citation checks, reviewer independence, and experiment integrity. Full spec → [`effort-contract.md`](../skills/shared-references/effort-contract.md).

### Assurance Gate

Orthogonal to effort (explicit `— assurance:` always wins):
- `lite` / `balanced` ⇒ `draft` (audits non-blocking — output is a reviewed draft).
- `max` / `beast` ⇒ `submission` (Phase 6 aggregates and verifies **four** mandatory fresh-thread audits: `/proof-checker`, `/paper-claim-audit`, `/citation-audit`, plus Phase 5.6 `/kill-argument`, with justified `NOT_APPLICABLE` allowed).
- **Important (`tools/verify_paper_audits.sh`):** Exit code `0` alone can still represent a `provisional` verdict (e.g., same-family or legacy artifacts). `Submission-ready: yes` requires `assurance: submission`, verifier exit `0`, **`overall_assurance=accepted`**, and all other applicable gates passing. Pre-submission `integrity-forensics` is enabled by default on Claude submission mode and opt-in on Codex.
- Escape hatch: `— effort: beast, assurance: draft`. Full spec → [`assurance-contract.md`](../skills/shared-references/assurance-contract.md).

<a id="oracle-pro"></a>

### Optional: Oracle Pro (`— reviewer: oracle-pro`)

Add `— reviewer: oracle-pro` to reviewer-aware skills (`/proof-checker`, `/research-review`, `/experiment-audit`, `/rebuttal`, …) to route review through **GPT-5.5 Pro** via [Oracle](https://github.com/steipete/oracle). Default stays Codex `xhigh`; if Oracle is not installed, it falls back gracefully with a warning. Setup & examples → [`reviewer-routing.md`](../skills/shared-references/reviewer-routing.md).
