"""The two installed skill packs must agree on the experimental handoff."""

from pathlib import Path

import pytest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


@pytest.fixture(params=[SKILLS, SKILLS / "skills-codex"], ids=["claude", "codex"])
def read_skill(request):
    def read(name):
        return (request.param / name / "SKILL.md").read_text(encoding="utf-8")

    return read


def test_direction_precedes_review_and_preserves_budget(read_skill):
    pipeline = read_skill("research-pipeline")
    handoff = pipeline.split("### Stage 2:")[1].split("### Stage 3:")[0]
    assert handoff.index("EXPERIMENT_RESULTS.md") < handoff.index("../result-to-claim/SKILL.md")
    assert "Once initial results are in, start" not in pipeline
    assert "MAX_PIVOTS = 1" in pipeline
    for rule in (
        "**Continue**", "**Supplement**", "**Pivot**", "REVIEW_UNAVAILABLE",
        "one supplement per idea", "user fixed the method", "replication",
        "remaining budget", "pivot count", "findings.md", "pending work",
    ):
        assert rule in handoff


def test_assessment_only_does_not_replace_final_review(read_skill):
    claim = read_skill("result-to-claim")
    assert claim.index("### Step 3.5") < claim.index("Pipeline checkpoint returns here") < claim.index("### Step 4")
    assert "Skip downstream actions and wiki updates" in claim
    review = read_skill("auto-review-loop")
    prompt = review.split("#### Phase A: Review")[1].split("#### Phase B:")[0]
    assert "strongest credible alternative" in prompt
    assert "independent evidence" in prompt
    assert "would you still pursue" in prompt
    assert "Prefer reframing/analysis" not in review
    assert "full workflow even if a pipeline checkpoint ran earlier" in review
