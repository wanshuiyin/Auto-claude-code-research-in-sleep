---
name: scoop-check
description: Run a manuscript-aware citation-graph and literature snowballing scan.
argument-hint: "[bib-file] [config-json] [--since-date YYYY-MM-DD] [--cutoff-date YYYY-MM-DD]"
allowed-tools: Bash(*), Read, Grep, Glob, Write
---
# Scoop Check

Run a manuscript-aware citation-graph and literature snowballing scan for the
current bibliography. This workflow complements `/novelty-check` at the idea
stage and `/citation-audit` for existing bibliography hygiene.

## Contract

- Input is a `.bib` file and a JSON configuration with explicit domain seeds,
  optional method seeds, optional seed exclusions, search queries, and scoring
  terms.
- Discovery uses OpenAlex forward citations and references, OpenAlex search,
  Crossref search, and arXiv Atom search. Every enabled channel is recorded as
  `ok`, `failed`, or `skipped` in the JSON report.
- A run with no successful enabled discovery channel exits with status `2`.
  A partial run keeps successful results and exposes failed channels.
- Candidates are deduplicated by normalized DOI, normalized arXiv ID, then
  normalized title. Existing `.bib` works are excluded. Dates are preserved at
  the earliest observed public version.
- Missing abstracts are retained and marked `needs_fulltext_check: true`.
  Scores and tiers are deterministic. No `.bib` file is edited.
- Verification is evidence-preserving. A missing or failing verifier keeps every
  candidate and marks it `unverified` with a concrete reason.

## Resolve helpers

Resolve both helpers before running the workflow. The four layers are project
`.aris/tools`, project `tools`, `$ARIS_REPO/tools`, and the global repository
pointer. The variables must contain a usable path or an empty string.

```bash
if [ -z "${ARIS_REPO:-}" ] && [ -f .aris/installed-skills-codex.txt ]; then
    ARIS_REPO=$(awk -F'\t' '$1=="repo_root"{print $2; exit}' .aris/installed-skills-codex.txt 2>/dev/null) || true
fi
if [ -z "${ARIS_REPO:-}" ] && [ -f "$HOME/.aris/repo" ]; then
    ARIS_REPO=$(cat "$HOME/.aris/repo" 2>/dev/null) || true
fi
SCOOP_SCAN=""
[ -f ".agents/skills/scoop-check/tools/scoop_scan.py" ] && SCOOP_SCAN=".agents/skills/scoop-check/tools/scoop_scan.py"
[ -z "$SCOOP_SCAN" ] && [ -f tools/scoop_scan.py ] && SCOOP_SCAN="tools/scoop_scan.py"
[ -z "$SCOOP_SCAN" ] && [ -n "${ARIS_REPO:-}" ] && [ -f "$ARIS_REPO/tools/scoop_scan.py" ] && SCOOP_SCAN="$ARIS_REPO/tools/scoop_scan.py"
[ -z "$SCOOP_SCAN" ] && [ -f "$HOME/.codex/skills/scoop-check/scoop_scan.py" ] && SCOOP_SCAN="$HOME/.codex/skills/scoop-check/scoop_scan.py"
VERIFY_PAPERS=""
[ -f ".agents/skills/scoop-check/tools/verify_papers.py" ] && VERIFY_PAPERS=".agents/skills/scoop-check/tools/verify_papers.py"
[ -z "$VERIFY_PAPERS" ] && [ -f tools/verify_papers.py ] && VERIFY_PAPERS="tools/verify_papers.py"
[ -z "$VERIFY_PAPERS" ] && [ -n "${ARIS_REPO:-}" ] && [ -f "$ARIS_REPO/tools/verify_papers.py" ] && VERIFY_PAPERS="$ARIS_REPO/tools/verify_papers.py"
[ -z "$VERIFY_PAPERS" ] && [ -f "$HOME/.codex/skills/scoop-check/verify_papers.py" ] && VERIFY_PAPERS="$HOME/.codex/skills/scoop-check/verify_papers.py"
ROUTE_HELPER=""
[ -f ".agents/skills/scoop-check/tools/reviewer_route.py" ] && ROUTE_HELPER=".agents/skills/scoop-check/tools/reviewer_route.py"
[ -z "$ROUTE_HELPER" ] && [ -f tools/reviewer_route.py ] && ROUTE_HELPER="tools/reviewer_route.py"
[ -z "$ROUTE_HELPER" ] && [ -n "${ARIS_REPO:-}" ] && [ -f "$ARIS_REPO/tools/reviewer_route.py" ] && ROUTE_HELPER="$ARIS_REPO/tools/reviewer_route.py"
[ -z "$ROUTE_HELPER" ] && [ -f "$HOME/.codex/skills/scoop-check/reviewer_route.py" ] && ROUTE_HELPER="$HOME/.codex/skills/scoop-check/reviewer_route.py"
```

The Codex mirror uses the same four-layer contract with
`.aris/installed-skills-codex.txt` as its project manifest and
`~/.codex/skills/scoop-check/` as its final install location.

## Workflow

### 1. Prepare the scan

Use the manuscript directory's bibliography and a project-local configuration.
A minimal configuration can be:

```json
{
  "domain_seeds": ["seed-key"],
  "method_seeds": ["method-key"],
  "exclude_seed_keys": [],
  "queries": ["core research phrase"],
  "core_terms": ["core", "method"],
  "red_flag_terms": ["novel-architecture"],
  "exclude_terms": ["withdrawn"],
  "domain_anchor_terms": ["domain"]
}
```

If `domain_seeds` is omitted, the scanner uses every identifiable non-method,
non-excluded entry. Keep method seeds separate so method-only precedent does not
silently become a domain citation-graph root.

### 2. Run discovery and verification

If `$SCOOP_SCAN` is empty, stop and report the unresolved helper. If
`$VERIFY_PAPERS` is empty, run without `--verify-script` and state that
verification was not requested. Otherwise run:

```bash
[ -n "$SCOOP_SCAN" ] || { echo "ERROR: scoop_scan.py not resolved" >&2; exit 1; }
VERIFY_ARGS=()
[ -n "$VERIFY_PAPERS" ] && VERIFY_ARGS=(--verify-script "$VERIFY_PAPERS")
python3 "$SCOOP_SCAN" \
  --bib references.bib \
  --config scoop_config.json \
  --out-dir .aris/scoop-check \
  ${VERIFY_ARGS[@]+"${VERIFY_ARGS[@]}"}
```

Apply `--since-date YYYY-MM-DD` or `--cutoff-date YYYY-MM-DD` when the review
window requires it. Read both `SCOOP_REPORT.json` and `SCOOP_REPORT.md`. A status
`2` is a discovery telemetry failure and requires the report to say which
channels failed. It is not permission to invent candidates.

### 3. Route reviewer work

Before any reviewer slot, resolve the route helper and record its JSON result.
Use the selected route's backend and tier for the manuscript-level review. Do
not claim a review when the selected backend is unavailable or when the report
was not returned.

```bash
[ -n "$ROUTE_HELPER" ] || { echo "ERROR: reviewer_route.py not resolved" >&2; exit 1; }
python3 "$ROUTE_HELPER" --project "$PWD" --host codex --tier deep
```

The reviewer checks whether Tier A and Tier B candidates are plausible related
work, whether seed choices cover the manuscript's actual contribution, and
whether red flags or missing full text change the ranking. The reviewer may
recommend gap-fill candidates, but those candidates remain unverified until
included in the closed loop.

### 4. Close the gap-fill loop

Put manually supplied candidates in a JSON file with a top-level `candidates`
array. Preserve the original scan directory and rerun the renderer and
verifier:

```bash
python3 "$SCOOP_SCAN" \
  --bib references.bib \
  --config scoop_config.json \
  --out-dir .aris/scoop-check \
  --render-only \
  --extra-candidates gap_fill.json \
  ${VERIFY_ARGS[@]+"${VERIFY_ARGS[@]}"}
```

Treat `SCOOP_REPORT.json` as the machine-readable artifact and the Markdown
file as its human-readable view. Never auto-edit the bibliography from this
workflow. Carry `unverified`, `verify_pending`, and `needs_fulltext_check`
labels into any related-work draft.
