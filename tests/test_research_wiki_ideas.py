"""Tests for the research-wiki idea layer — upsert_idea (idea-creator Phase 7 write-back).

Locks the fix for "re-generated ideas not recorded": idea recording is now a
deterministic helper (not a freehand step). Covers page creation with the `outcome`
field (the one the re-ideation banlist + stats read), slug honored verbatim, outcome
validation, dedup vs --update-on-exist (so a re-gen records NEW ideas without clobbering
an enriched one), edge wiring, and that a `negative` idea lands in the query_pack banlist.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import research_wiki as rw  # noqa: E402


class TestIdeaLayer(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        rw.init_wiki(self.root)

    def _page(self, slug):
        return Path(self.root) / "ideas" / f"{slug}.md"

    def _edges(self):
        p = Path(self.root) / "graph" / "edges.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []

    def test_creates_page_with_outcome_field(self):
        rw.upsert_idea(self.root, "distill-executor", "Distill executor into Qwen",
                       outcome="pending", thesis="train via OPD", stage="proposed")
        fm = self._page("distill-executor").read_text()
        self.assertIn("type: idea", fm)
        self.assertIn("node_id: idea:distill-executor", fm)
        self.assertIn("outcome: pending", fm)   # `outcome`, NOT `status` — banlist/stats read this
        self.assertIn("stage: proposed", fm)

    def test_slug_honored_verbatim(self):
        rw.upsert_idea(self.root, "my-idea-7", "Some idea")
        self.assertTrue(self._page("my-idea-7").is_file())

    def test_invalid_outcome_rejected(self):
        # claim/empirical words and typos must be rejected (outcome drives the banlist)
        for bad in ("verified", "supported", "done", "good"):
            with self.assertRaises(RuntimeError):
                rw.upsert_idea(self.root, f"i-{bad}", f"I {bad}", outcome=bad)

    def test_all_outcomes_accepted(self):
        for i, oc in enumerate(sorted(rw._IDEA_OUTCOMES)):
            rw.upsert_idea(self.root, f"o{i}", f"Idea {oc}", outcome=oc)
            self.assertIn(f"outcome: {oc}", self._page(f"o{i}").read_text())

    def test_dedup_skips_without_update_flag(self):
        rw.upsert_idea(self.root, "x", "X", outcome="pending")
        rw.upsert_idea(self.root, "x", "X", outcome="positive")  # should skip
        self.assertIn("outcome: pending", self._page("x").read_text())

    def test_update_on_exist_refreshes(self):
        rw.upsert_idea(self.root, "x", "X", outcome="pending")
        rw.upsert_idea(self.root, "x", "X", outcome="positive", update_on_exist=True)
        self.assertIn("outcome: positive", self._page("x").read_text())

    def test_edges_wired(self):
        rw.upsert_idea(self.root, "y", "Y", based_on=["chen2026foo"], target_gaps=["G2"])
        kinds = {(e["from"], e["type"], e["to"]) for e in self._edges()}
        self.assertIn(("idea:y", "inspired_by", "paper:chen2026foo"), kinds)
        self.assertIn(("idea:y", "addresses_gap", "gap:G2"), kinds)

    def test_uninitialized_wiki_raises(self):
        bare = tempfile.mkdtemp()  # no init → no ideas/ dir
        with self.assertRaises(RuntimeError):
            rw.upsert_idea(bare, "x", "X")

    def test_negative_idea_enters_banlist(self):
        # the user-facing point: a recorded failed idea feeds the re-ideation banlist
        rw.upsert_idea(self.root, "flop", "A flop idea", outcome="negative",
                       risks="failed because the assumption breaks")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertIn("Failed Ideas", qp)
        self.assertIn("A flop idea", qp)

    def test_appears_in_index(self):
        rw.upsert_idea(self.root, "idx-idea", "Indexed idea")
        self.assertIn("idx-idea", (Path(self.root) / "index.md").read_text())

    def test_body_outcome_text_not_banlisted(self):
        # A PENDING idea whose body discusses an "outcome: negative" failure mode
        # must NOT be banlisted (the reader parses frontmatter, not full text).
        rw.upsert_idea(self.root, "live-idea", "A live idea", outcome="pending",
                       risks="a risk is that outcome: negative could happen if X")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertNotIn("A live idea", qp.split("## Failed Ideas")[-1] if "## Failed Ideas" in qp else "")
        rw.get_stats(self.root)  # must not raise; pending idea not counted as negative

    def test_invalid_stage_rejected(self):
        with self.assertRaises(RuntimeError):
            rw.upsert_idea(self.root, "bad-stage", "X", stage="proposed\noutcome: negative")

    def test_frontmatter_injection_neutralized(self):
        # A based_on id carrying a newline + a fake outcome line must not flip the
        # parsed frontmatter outcome (quoting neutralizes the newline).
        rw.upsert_idea(self.root, "inj", "Injection probe", outcome="pending",
                       based_on=["paper:foo\noutcome: negative"])
        meta = rw._load_paper_frontmatter(self._page("inj"))
        self.assertEqual(meta.get("outcome"), "pending")

    def test_mixed_idea_not_banlisted(self):
        rw.upsert_idea(self.root, "mix", "A mixed idea", outcome="mixed",
                       risks="worked on small batch only")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertNotIn("A mixed idea", qp.split("## Failed Ideas")[-1] if "## Failed Ideas" in qp else "")

    def test_negative_idea_without_reason_notes_unrecorded_conditions(self):
        rw.upsert_idea(self.root, "bare-neg", "Bare negative", outcome="negative")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertIn("Bare negative", qp)
        self.assertIn("conditions unrecorded", qp)

    def test_record_conditional_evidence_and_in_place_update_preserve_body(self):
        rw.upsert_idea(self.root, "cond", "Conditional idea", outcome="pending",
                       thesis="Original enriched thesis", risks="Original risk")
        rw.record_conditional_evidence(
            self.root, "cond",
            prediction="improves acc on long context",
            tested_conditions="batch=8, lr=1e-4, 1 seed",
            observation="-0.4% at 4k context",
            interpretation="under-trained",
            retry_when="batch >= 32 or matched cosine schedule",
            evidence="logs/cond_m1.json",
            outcome="negative",
            stage="piloted",
        )
        # Re-running upsert_idea with --update-on-exist must keep enriched thesis,
        # risks, and Conditional Evidence intact when those fields aren't replaced.
        rw.upsert_idea(self.root, "cond", "Conditional idea v2", outcome="mixed",
                       stage="archived", update_on_exist=True)
        text = self._page("cond").read_text()
        self.assertIn("outcome: mixed", text)
        self.assertIn("stage: archived", text)
        self.assertIn("Original enriched thesis", text)
        self.assertIn("Original risk", text)
        self.assertIn("## Conditional Evidence", text)
        self.assertIn("batch >= 32 or matched cosine schedule", text)

        # When outcome is negative, query_pack surfaces the conditional fields.
        rw.record_conditional_evidence(
            self.root, "cond",
            tested_conditions="batch=8, lr=1e-4",
            observation="-0.4%",
            retry_when="batch >= 32",
            outcome="negative",
        )
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertIn("Conditional idea v2", qp)
        self.assertIn("Tested conditions", qp)
        self.assertIn("batch >= 32", qp)

    def test_long_brief_cannot_crowd_out_gaps_or_failed_ideas(self):
        brief = Path(self.root).parent / "RESEARCH_BRIEF.md"
        brief.write_text(
            "## Problem Statement\n" + ("Long context problem detail. " * 260) + "\n\n"
            "## Research Taste\n- Prefer simple baselines over stacked modules.\n",
            encoding="utf-8",
        )
        (Path(self.root) / "gap_map.md").write_text("# Gap Map\n\n- G1: sample efficiency\n", encoding="utf-8")
        rw.upsert_idea(self.root, "neg1", "Crowding probe flop", outcome="negative",
                       risks="failure: diverged at high lr")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertLessEqual(len(qp), 8100)
        self.assertIn("## Open Gaps", qp)
        self.assertIn("G1: sample efficiency", qp)
        self.assertIn("## Failed Ideas", qp)
        self.assertIn("Crowding probe flop", qp)
        self.assertIn("Research Taste", qp)

    def test_latex_safe_in_place_update_and_partial_conditional_evidence(self):
        rw.upsert_idea(self.root, "tex", "Idea \\alpha", outcome="pending",
                       description="Base \\theta")
        rw.upsert_idea(self.root, "tex", "Idea \\underline{\\theta}",
                       description="Updated \\underline{\\theta} rule",
                       outcome="pending", update_on_exist=True)
        text = self._page("tex").read_text()
        self.assertIn("# Idea \\underline{\\theta}", text)
        self.assertIn("Updated \\underline{\\theta} rule", text)

        # Accepts optional "idea:" prefix and rejects traversal slugs.
        rw.record_conditional_evidence(
            self.root, "idea:tex",
            prediction="improves PPL",
            tested_conditions="seq=4k, 1 seed",
            evidence="logs/tex.json",
        )
        # Partial update preserves earlier non-unrecorded fields.
        rw.record_conditional_evidence(
            self.root, "tex",
            observation="-0.2 PPL",
            outcome="mixed",
        )
        updated = self._page("tex").read_text()
        self.assertIn("improves PPL", updated)
        self.assertIn("seq=4k, 1 seed", updated)
        self.assertIn("logs/tex.json", updated)
        self.assertIn("-0.2 PPL", updated)
        self.assertIn("outcome: mixed", updated)

        for bad_slug in ("", "../evil", "a/b", "..", "."):
            with self.assertRaises(RuntimeError):
                rw.record_conditional_evidence(self.root, bad_slug, observation="x")

    def test_in_place_update_refuses_frontmatterless_page_and_preserves_stage_outcome(self):
        # Legacy prose without frontmatter must not be clobbered into `idea:idea`.
        raw_page = self._page("legacy")
        raw_page.write_text("# Legacy Notes\n\nImportant hand-written analysis.\n", encoding="utf-8")
        with self.assertRaises(RuntimeError):
            rw.upsert_idea(self.root, "legacy", "Legacy Notes", update_on_exist=True)
        self.assertIn("Important hand-written analysis.", raw_page.read_text())

        # Omitting stage/outcome on update preserves archived/negative, replaces only
        # the first description paragraph, and keeps subsequent hand-written prose/subheadings.
        rw.upsert_idea(self.root, "keep", "Keep", description="Old desc", stage="archived", outcome="negative")
        kp = self._page("keep")
        kp.write_text(
            kp.read_text().replace(
                "Old desc\n\n## Thesis",
                "Old desc\n\nHand-written background paragraph.\n\n### Follow-up\nKeep this note.\n\n## Thesis",
            ),
            encoding="utf-8",
        )
        rw.upsert_idea(self.root, "keep", "Keep v2", description="New desc", update_on_exist=True)
        text = kp.read_text()
        self.assertIn("stage: archived", text)
        self.assertIn("outcome: negative", text)
        self.assertIn("New desc", text)
        self.assertNotIn("Old desc", text)
        self.assertIn("Hand-written background paragraph.", text)
        self.assertIn("### Follow-up", text)
        self.assertIn("Keep this note.", text)

        # Also preserve a heading directly following the summary paragraph with NO blank line.
        kp.write_text(
            kp.read_text().replace("New desc\n\nHand-written", "Tight desc\n### TightHeading\nKeep tight\n\nHand-written"),
            encoding="utf-8",
        )
        rw.upsert_idea(self.root, "keep", "Keep v3", description="Tight desc v2", update_on_exist=True)
        tight_text = kp.read_text()
        self.assertIn("Tight desc v2", tight_text)
        self.assertNotIn("Tight desc\n", tight_text)
        self.assertIn("### TightHeading", tight_text)
        self.assertIn("Keep tight", tight_text)

    def test_record_evidence_preserves_manual_notes_and_subheadings(self):
        rw.upsert_idea(self.root, "notes", "Notes idea", outcome="pending")
        rw.record_conditional_evidence(self.root, "notes", prediction="p1", evidence="e1")
        page = self._page("notes")
        txt = page.read_text()
        txt = txt.replace(
            "## Conditional Evidence\n",
            "## Conditional Evidence\n\nManual context note.\n\n### Follow-up\n- **Extra**: keep me\n\n",
        )
        page.write_text(txt, encoding="utf-8")
        rw.record_conditional_evidence(self.root, "notes", observation="obs2")
        after = page.read_text()
        self.assertIn("Manual context note.", after)
        self.assertIn("### Follow-up", after)
        self.assertIn("- **Extra**: keep me", after)
        self.assertIn("- **Prediction**: p1", after)
        self.assertIn("- **Observation**: obs2", after)

    def test_huge_brief_and_chinese_brief_preserve_sole_failed_idea(self):
        brief = Path(self.root).parent / "RESEARCH_BRIEF.md"
        brief.write_text(
            "## 问题陈述\n" + ("长上下文研究问题。" * 800) + "\n\n"
            "## 约束条件\n- 8x RTX 3090\n\n"
            "## 研究品味\n- 偏好简洁机制。\n",
            encoding="utf-8",
        )
        rw.upsert_idea(self.root, "sole-neg", "Sole failed idea", outcome="negative",
                       risks="failure: diverged under low warmup")
        qp = (Path(self.root) / "query_pack.md").read_text()
        self.assertLessEqual(len(qp), 8000)
        self.assertIn("**Problem**", qp)
        self.assertIn("**Constraints**", qp)
        self.assertIn("**Research Taste**", qp)
        self.assertIn("## Failed Ideas", qp)
        self.assertIn("Sole failed idea", qp)


if __name__ == "__main__":
    unittest.main()
