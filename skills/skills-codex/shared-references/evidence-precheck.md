# Evidence Pre-check

> **Codex mirror adaptation (normative).** Resolve `evidence_check.py` through
> `.aris/installed-skills-codex.txt` and `$ARIS_REPO/tools/`. The deterministic
> existence check may be accepted only for evidence existence. The default
> fresh Codex semantic review remains same-family/provisional. Select reviewers
> via [Selectable Reviewers](reviewer-backends.md); accepted semantic assurance
> needs a completed positive in-scope review with known different actual model
> families. Neither selecting a transport nor passing this pre-check supplies it.

ARIS's claim audits (`/result-to-claim`, `/experiment-audit`, `/paper-claim-audit`)
spend a semantic reviewer call to judge whether a claim is supported. In the base
Codex mirror that call is same-family/provisional. A completed positive review
with known different actual executor/reviewer families and full scope can
support accepted semantic assurance. The cheapest, most common integrity failure is *hallucinated evidence*: a claim cites
a number + a source file, and the file doesn't exist or the number isn't in it.
You should not need a model call to catch that.

## Two stages — and `verified` ≠ `correct`

```
stage 1  tools/evidence_check.py   deterministic · no model · fail-closed
         catches HALLUCINATION — cited path missing, or cited value not in source.
stage 2  semantic review           same-family (provisional) / completed positive cross-family review
         catches WRONG-BUT-REAL — the number IS in the file, but it doesn't
         support the claim.
```

A `verified` from stage 1 means **only that the cited evidence exists** — never
that the claim holds. Existence is execution-completeness (deterministic / safe
same-model); *support* is a quality verdict that stays with the recorded reviewer
route (`acceptance-gate.md`: the pre-check DRIVES a gate, it cannot ACQUIT a claim).
This is the reconcile pattern — a model's self-report cross-checked against
mechanical ground-truth (adapted from Hermes's curator reconcile-classifier),
made into a cheap pre-gate that catches hallucination *before* the jury runs and
spares the codex call on fabricated evidence.

## Conservative by design

The pre-check favors **false-negative over false-positive**: when in doubt it
returns `value_not_found` and lets recomputation or the jury decide — it must never emit a false
`verified` (and `value_not_found` by itself does NOT prove fabrication for derived means or converted units). A pure number is matched by **numeric-token equality** (or structured JSON `Decimal` equality, skipping booleans; so `73.2`
matches `73.20` and `{"acc":73.2}`, while `73` does NOT match `73.5` and `[1,234]` does NOT match `1234`); a non-numeric value by
normalized substring.

For numeric queries, each matched `.csv` file is parsed as comma-separated records
with double-quoted fields and doubled quotes for escaping. ASCII spaces before a field
are skipped. A tab or other unexpected text before an opening quote leaves the file
unverified. The checker does not infer other delimiters or quoting conventions.
Only complete numeric cells without CR or LF match. Values must be equal as exact
decimals and agree on the percent unit. For example, `27,418` is two cells, while `"27,418"` matches `27418`. A CSV parse
error, inconsistent row widths or a Unicode replacement character leaves that file
unverified. Mixed string queries retain the existing matching behavior.

## Where ARIS uses it

- **`/result-to-claim`** Step 1.5: parse each claim's cited `(value, source)`,
  run the batch pre-check, treat `path_missing` as a broken source and
  `value_not_found` as **unverified** (route derived means, unit conversions, or
  rounding to recomputation or the jury — do not assume fabrication), and pass
  the per-claim pre-check status into the Step-2 reviewer prompt.
- **To extend:** `/experiment-audit` (the "phantom results" check is exactly
  this) and `/paper-claim-audit` (every reported number → its result file).

## API / CLI

```
from evidence_check import check_claim, check_batch
check_claim(value, source, root=".")   # -> {status: verified|path_missing|value_not_found, ...}
check_batch([{value, source, id?}, ...], root)  # -> {results:[...], summary:{status: n}}
```
```
python3 tools/evidence_check.py <root> --value 73.2 --source results/eval.json   # exit 0 verified
python3 tools/evidence_check.py <root> --batch claims.json   # exit 1 on path_missing or value_not_found
```

## Cross-references
- `acceptance-gate.md` — the pre-check is the deterministic DRIVE; the jury is the
  ACQUIT. `verified` is existence (execution-completeness), not correctness.
- `reviewer-independence.md` — the jury still reads the artifacts itself; the
  pre-check only flags which claims have evidence to read, never pre-digests the
  verdict.
- `experiment-integrity.md` — fabricated/phantom results are exactly what stage 1
  catches deterministically before stage 2.
