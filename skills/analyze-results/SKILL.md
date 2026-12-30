---
name: analyze-results
description: Analyze ML experiment results, compute statistics, generate comparison tables and insights. Use when user says "analyze results", "compare", or needs to interpret experimental data.
argument-hint: "[results-path-or-description]"
allowed-tools: Bash(*), Read, Grep, Glob, Write, Edit
---

# Analyze Experiment Results

Analyze: $ARGUMENTS

## Workflow

### Step 1: Locate Results
Find all relevant JSON/CSV result files:
- Check `figures/`, `results/`, or project-specific output directories
- Parse JSON results into structured data

### Step 2: Read the measurements in context
Identify the metric, units and run conditions. For comparisons, align the dataset and settings and show both values. Report a difference in the metric’s units (percentage points for rates). Use relative change when the baseline and metric make the ratio meaningful.

### Step 3: Statistical Analysis
- If multiple seeds: report mean +/- std, check reproducibility
- If sweeping a parameter: identify trends (monotonic, U-shaped, plateau)
- Flag outliers or suspicious results

### Step 3.5: Unexpected Discovery & Anomaly Triage (3 steps)

When a result runs systematically counter to expectation (e.g., longer reasoning lowers accuracy consistently, a simpler subset dominates, or a curve flips sign), do **not** discard it as noise or chase it blindly — run this 3-step triage:

1. **Rule out artifacts first**: check bugs, train/eval leakage, mismatched budgets or hyperparameters, wrong checkpoint, metric/unit mismatch, and single-seed variance (especially in RL, diffusion, or low-data regimes).
2. **Write competing explanations**: if the pattern survives Step 1, propose at least 2 competing explanations that make **opposite testable predictions**.
3. **Design one minimal discriminating check**: pick the cheapest controlled experiment that separates the explanations before committing broader compute.

**Hard boundary**: Keep the original hypothesis verdict separate. Never overwrite a failed or inconclusive primary claim with a post-hoc subgroup win or anomaly lead; record the lead separately and ask for user approval before changing the research question.

### Step 4: Answer the research question
Lead with the measured result and identify the file or run it came from. Use a table when comparing configurations or seeds. Distinguish a measured trend from a proposed explanation. When an anomaly passes Step 3.5, state what we learned and suggest one discriminating follow-up experiment — otherwise suggest a follow-up only when it changes a concrete decision.

If the finding changes a conclusion in the project notes or experiment report, propose the corresponding update (and, when `research-wiki/` is active, record conditional outcomes via `research_wiki.py record-evidence`).
