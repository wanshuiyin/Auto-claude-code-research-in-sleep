"""Ingest must not identify a paper by three shared title words alone."""

import subprocess
import sys
from pathlib import Path

import pytest

from tools import research_wiki as rw


@pytest.mark.parametrize("update", [False, True])
def test_two_arxiv_ids_sharing_a_slug_keep_their_own_pages(tmp_path, update):
    rw.init_wiki(str(tmp_path))
    meta = dict(title="Learning Efficient Models", authors=["Alice Lee"], year=2026)
    first = rw.ingest_paper(str(tmp_path), arxiv_id="2601.00101", prefetched_meta=meta)
    with first.open("a", encoding="utf-8") as f:
        f.write("Manual note for paper A\n")
    original = first.read_bytes()

    other = rw.ingest_paper(str(tmp_path), arxiv_id="2601.00102", prefetched_meta=meta,
                            update_on_exist=update)
    assert first.read_bytes() == original
    assert first != other
    assert rw.ingest_paper(str(tmp_path), arxiv_id="2601.00102v2", prefetched_meta=meta) == other
    assert rw._find_existing_page_by_arxiv(tmp_path, "2601.00101") == first
    assert rw._find_existing_page_by_arxiv(tmp_path, "2601.00102") == other


@pytest.mark.parametrize("with_doi", [False, True])
def test_cli_collision_and_repeated_update_preserve_the_first_paper(tmp_path, with_doi):
    def cli(command, *args):
        subprocess.run([sys.executable, rw.__file__, command, str(tmp_path), *args],
                       check=True, capture_output=True, text=True)

    def ingest(part, *args):
        title = "Learning Efficient Models" + ("" if with_doi else f" Part {part}")
        ids = ["--external-id-doi", f"10.0000/example-{part}"] if with_doi else []
        cli("ingest_paper", "--title", title, "--authors", "Alice Lee", "--year", "2026",
            *ids, *args)

    cli("init")
    ingest("A", "--thesis", "First thesis")
    first, = (tmp_path / "papers").glob("*.md")
    original = first.read_bytes()
    ingest("B", "--thesis", "Second thesis")
    pages = set((tmp_path / "papers").glob("*.md"))
    assert len(pages) == 2
    second, = pages - {first}
    ingest("B", "--update-on-exist", "--thesis", "Revised thesis")
    assert set((tmp_path / "papers").glob("*.md")) == pages
    assert first.read_bytes() == original
    assert "Revised thesis" in second.read_text(encoding="utf-8")
    for name in ("index.md", "query_pack.md"):
        text = (tmp_path / name).read_text(encoding="utf-8")
        for page in pages:
            assert f"paper:{page.stem}" in text


def test_doi_match_survives_a_vacant_base_slug(tmp_path):
    rw.init_wiki(str(tmp_path))
    fields = dict(authors=["Alice Lee"], year=2026, title="Learning Efficient Models")
    first = rw.ingest_paper(str(tmp_path), doi="10.0000/example-a", **fields)
    second = rw.ingest_paper(str(tmp_path), doi="10.0000/example-b", **fields)
    assert second != first
    first.unlink()
    fields["title"] += " Revised"
    updated = rw.ingest_paper(str(tmp_path), doi="10.0000/EXAMPLE-B",
                              update_on_exist=True, **fields)
    assert updated == second
    assert not first.exists()
    assert fields["title"] in second.read_text(encoding="utf-8")


@pytest.mark.parametrize("update", [False, True])
def test_identical_titles_need_a_tiebreaker_when_two_pages_match(tmp_path, update):
    rw.init_wiki(str(tmp_path))
    fields = dict(authors=["Alice Lee"], year=2026, title="Learning Efficient Models")
    pages = [rw.ingest_paper(str(tmp_path), doi=f"10.0000/part-{part}", **fields)
             for part in ("a", "b")]
    snapshots = {page: page.read_bytes() for page in pages}
    assert len(snapshots) == 2
    with pytest.raises(RuntimeError, match="Multiple papers"):
        rw.ingest_paper(str(tmp_path), update_on_exist=update, **fields)
    assert {p: p.read_bytes() for p in (tmp_path / "papers").glob("*.md")} == snapshots
