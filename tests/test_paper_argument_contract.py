"""Contract checks for Batch 4 Launch Mindset prose, pdffonts emb check, and figure routing."""

from __future__ import annotations

from pathlib import Path
import subprocess


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_writing_principles_and_abstract_length_aligned() -> None:
    for rel in (
        "skills/shared-references/writing-principles.md",
        "skills/skills-codex/shared-references/writing-principles.md",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "five-sentence formula" not in text
        assert "120–180 words" in text
        assert "Before / After Worked Examples" in text

    for rel in (
        "skills/paper-plan/SKILL.md",
        "skills/skills-codex/paper-plan/SKILL.md",
        "skills/paper-write/SKILL.md",
        "skills/skills-codex/paper-write/SKILL.md",
    ):
        assert "120–180 words" in (REPO_ROOT / rel).read_text(encoding="utf-8")


def test_paper_writing_and_figure_pack_parity() -> None:
    for rel in ("skills/paper-writing/SKILL.md", "skills/skills-codex/paper-writing/SKILL.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "illustration: html" in text
        assert "illustration: codex-image2" in text
        assert "pdf_verified: false" in text

    for rel in (
        "skills/paper-figure/references/open-source-plotting.md",
        "skills/skills-codex/paper-figure/references/open-source-plotting.md",
        "skills/figure-spec/references/html-illustration.md",
        "skills/skills-codex/figure-spec/references/html-illustration.md",
    ):
        assert (REPO_ROOT / rel).is_file()

    for rel in ("skills/paper-figure/SKILL.md", "skills/skills-codex/paper-figure/SKILL.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "'pdf.fonttype': 42" in text
        assert "okabe-ito" in text


def test_pdffonts_emb_awk_expression_catches_emb_no_even_with_sub_yes() -> None:
    fake_pdffonts = (
        "name                                 type              encoding         emb sub uni object ID\n"
        "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
        "FooFont                              Type 1            Standard         no  yes yes      4  0\n"
    )
    proc = subprocess.run(
        ["awk", 'NR>2 && (tolower($0) ~ /type 3/ || $(NF-4) == "no") {print; bad=1} END {exit bad}'],
        input=fake_pdffonts,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert "FooFont" in proc.stdout

    good_pdffonts = (
        "name                                 type              encoding         emb sub uni object ID\n"
        "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
        "FooFont                              CID TrueType      Identity-H       yes yes yes      4  0\n"
    )
    ok_proc = subprocess.run(
        ["awk", 'NR>2 && (tolower($0) ~ /type 3/ || $(NF-4) == "no") {print; bad=1} END {exit bad}'],
        input=good_pdffonts,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok_proc.returncode == 0
