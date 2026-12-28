import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "citation_source_precheck.py"


def run_precheck(root, citations):
    manifest = root / "sources.json"
    manifest.write_text(json.dumps(citations), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root), str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_audits_source_identity_and_preserves_contexts(tmp_path):
    texts = {
        "correct.txt": "Journal (DOI: 10.0000/expected)\nField Observations\nAbstract\nMain text.",
        "title.txt": "Magnetic reconnection\nin planetary plasmas\nAbstract\nBody text.",
        "wrong.txt": "DOI: 10.0000/unrelated\nField Observations\nSmith, 2024",
        "same-author.txt": "An Unrelated Survey\nSmith, 2024",
        "references.txt": "An Unrelated Survey\n**Abstract**\nDOI: 10.0000/expected",
        "blank.txt": "\n\t\n",
        "second-copy.txt": "Field Observations\nDOI: 10.0000/expected\nEdition 2.",
    }
    for name, text in texts.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "duplicate.txt").write_bytes((tmp_path / "correct.txt").read_bytes())
    contexts = [{"file": "intro.tex", "line": 4, "sentence": "A cited observation."}]
    citations = [
        {"key": "valid", "doi": "https://doi.org/10.0000/EXPECTED",
         "title": "Field Observations", "contexts": contexts,
         "sources": ["wrong.txt", "correct.txt", "duplicate.txt"]},
        {"key": "title", "title": "Magnetic Reconnection in Planetary Plasmas",
         "sources": ["title.txt"]},
        {"key": "wrong", "doi": "10.0000/expected", "title": "Field Observations",
         "sources": ["wrong.txt", "same-author.txt", "references.txt"]},
        {"key": "unreadable", "title": "Field Observations", "sources": ["blank.txt"]},
        {"key": "missing", "title": "Field Observations", "sources": ["absent.txt"]},
        {"key": "ambiguous", "doi": "10.0000/expected", "title": "Field Observations",
         "sources": ["correct.txt", "second-copy.txt"]},
    ]

    cli = run_precheck(tmp_path, citations)

    assert cli.returncode == 0, cli.stderr
    report = json.loads(cli.stdout)
    assert report["version"] == 1
    entries = {row["key"]: row for row in report["citations"]}
    assert {key: row["status"] for key, row in entries.items()} == {
        "valid": "confirmed", "title": "confirmed", "wrong": "mismatch",
        "unreadable": "unreadable", "missing": "missing", "ambiguous": "ambiguous",
    }
    assert entries["valid"]["contexts"] == contexts
    assert entries["valid"]["source"] == "correct.txt"
    assert [row["status"] for row in entries["wrong"]["candidates"]] == ["mismatch"] * 3
    matched = entries["valid"]["candidates"][1]
    assert matched["sha256"] == hashlib.sha256((tmp_path / "correct.txt").read_bytes()).hexdigest()
    assert matched["matched_by"] == "doi"
    assert entries["title"]["candidates"][0]["matched_by"] == "title"
    assert entries["ambiguous"].get("source") is None


def test_cli_rejects_a_source_outside_the_paper_root(tmp_path):
    root = tmp_path / "paper"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("Field Observations", encoding="utf-8")
    (root / "link.txt").symlink_to(outside)
    for path in ("../outside.txt", str(outside), "link.txt"):
        cli = run_precheck(root, [{"key": "claim", "title": "Field Observations", "sources": [path]}])
        assert cli.returncode == 2
        assert not cli.stdout
        assert "within the paper directory" in cli.stderr


def test_cli_keeps_other_citations_when_bibliography_metadata_is_incomplete(tmp_path):
    (tmp_path / "paper.txt").write_text("Field Observations\nAbstract\nExample.", encoding="utf-8")
    citations = [
        {"key": "unknown", "doi": "citation-needed", "sources": ["paper.txt", "missing.txt"]},
        {"key": "title-only", "doi": "not-a-doi", "title": "Field Observations", "sources": ["paper.txt"]},
        {"key": "ordinary", "doi": None, "title": "Field Observations", "sources": ["paper.txt"]},
    ]

    cli = run_precheck(tmp_path, citations)

    assert cli.returncode == 0, cli.stderr
    unknown, title_only, ordinary = json.loads(cli.stdout)["citations"]
    assert unknown["status"] == "unreadable"
    assert unknown["source"] is None
    assert [row["status"] for row in unknown["candidates"]] == ["unreadable", "missing"]
    assert unknown["candidates"][0]["sha256"] == hashlib.sha256((tmp_path / "paper.txt").read_bytes()).hexdigest()
    assert title_only["status"] == ordinary["status"] == "confirmed"
    assert title_only["candidates"][0]["matched_by"] == "title"
    assert "input_warning" in title_only


def test_cli_preserves_distinct_unicode_titles(tmp_path):
    (tmp_path / "paper.txt").write_text("\u0926\u0940\u0928\nAbstract\nExample.", encoding="utf-8")
    cli = run_precheck(tmp_path, [
        {"key": "other-spelling", "title": "\u0926\u093f\u0928", "sources": ["paper.txt"]},
        {"key": "same-spelling", "title": "\u0926\u0940\u0928", "sources": ["paper.txt"]},
    ])

    assert cli.returncode == 0, cli.stderr
    assert [entry["status"] for entry in json.loads(cli.stdout)["citations"]] == ["mismatch", "confirmed"]


def test_cli_reads_pdf_front_matter_without_using_body_dois(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    examples = {
        "conflict.pdf": ("Field Observations", "Journal DOI: https://doi.org/10.0000/other"),
        "body-only.pdf": ("Unrelated Article", "Abstract This article cites other work.", "DOI: 10.0000/expected"),
        "wrapped.pdf": ("Field", "Observations Across", "Regions", "Abstract"),
    }
    for name, lines in examples.items():
        writer = pypdf.PdfWriter()
        page = writer.add_blank_page(width=400, height=400)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        content = DecodedStreamObject()
        text = " T* ".join(f"({line}) Tj" for line in lines)
        content.set_data(f"BT /F1 12 Tf 20 TL 40 360 Td {text} ET".encode("ascii"))
        page.replace_contents(content)
        writer.write(tmp_path / name)
    cli = run_precheck(tmp_path, [
        {"key": "conflict", "doi": "10.0000/expected", "title": "Field Observations", "sources": ["conflict.pdf"]},
        {"key": "body-only", "doi": "10.0000/expected", "sources": ["body-only.pdf"]},
        {"key": "wrapped", "title": "Field Observations Across Regions", "sources": ["wrapped.pdf"]},
    ])

    assert cli.returncode == 0, cli.stderr
    rows = json.loads(cli.stdout)["citations"]
    assert [entry["status"] for entry in rows] == ["mismatch", "mismatch", "confirmed"]
    assert rows[0]["candidates"][0]["observed_dois"] == ["10.0000/other"]


@pytest.mark.parametrize("heading", [
    "1 Introduction", "1. Introduction", "# 1 Introduction", "## 2.1 References",
    "**3. Bibliography**", "1. Abstract",
    "一、引言", "1、引言", "（一）引言", "第一章 引言", "第一部分 引言", "引言：", "摘要", "【摘要】",
    "参考文献", "(1) Introduction", "1) Introduction", "## Introduction ##", "Ⅰ. Introduction",
])
def test_numbered_body_heading_excludes_cited_doi(tmp_path, heading):
    (tmp_path / "other.md").write_text(
        f"An Unrelated Survey\n{heading}\nDOI: 10.0000/expected\n", encoding="utf-8"
    )
    cli = run_precheck(tmp_path, [{
        "key": "wrong", "doi": "10.0000/expected", "title": "Field Observations",
        "sources": ["other.md"],
    }])
    assert cli.returncode == 0, cli.stderr
    assert json.loads(cli.stdout)["citations"][0]["status"] == "mismatch"


@pytest.mark.parametrize("heading", ["I. INTRODUCTION", "1. 引言"])
def test_only_front_matter_doi_identifies_paper(tmp_path, heading):
    (tmp_path / "other.txt").write_text(
        f"An Unrelated Survey\n{heading}\nPrior work (DOI: 10.1234/expected) found this.",
        encoding="utf-8",
    )
    (tmp_path / "target.txt").write_text(
        f"Field Observations\nDOI: 10.1234/expected\n{heading}\nPrior work (DOI: 10.1234/other).",
        encoding="utf-8",
    )
    cli = run_precheck(tmp_path, [{
        "key": "paper", "doi": "10.1234/expected", "title": "Field Observations",
        "sources": ["other.txt", "target.txt"],
    }])
    assert cli.returncode == 0, cli.stderr
    entry = json.loads(cli.stdout)["citations"][0]
    other, target = entry["candidates"]
    assert other["status"] == "mismatch"
    assert target["matched_by"] == "doi"
    assert target["observed_dois"] == ["10.1234/expected"]
    assert entry["source"] == "target.txt"
