from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "scoop_scan.py"


def load_module():
    spec = importlib.util.spec_from_file_location("scoop_scan", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_inputs(tmp_path: Path, config: dict | None = None) -> tuple[Path, Path]:
    bib = tmp_path / "refs.bib"
    bib.write_text(
        dedent(
            """
            @article{domain2020,
              title = {Domain Anchor Study},
              doi = {10.1000/domain},
              year = {2020}
            }
            @article{method2021,
              title = {Method Baseline},
              arxiv_id = {2101.00001v2},
              year = {2021}
            }
            @article{existing2022,
              title = {Existing Candidate},
              doi = {10.1000/existing},
              year = {2022}
            }
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    config_path = tmp_path / "scoop_config.json"
    config_path.write_text(
        json.dumps(
            config
            or {
                "domain_seeds": ["domain2020"],
                "method_seeds": ["method2021"],
                "exclude_seed_keys": [],
                "queries": ["domain method"],
                "core_terms": ["domain", "method"],
                "red_flag_terms": ["survey"],
                "exclude_terms": ["withdrawn"],
                "domain_anchor_terms": ["domain"],
            }
        ),
        encoding="utf-8",
    )
    return bib, config_path


def work(
    title: str,
    *,
    doi: str | None = None,
    arxiv_id: str | None = None,
    date: str = "2024-01-01",
    abstract: str | None = None,
    openalex_id: str | None = None,
    referenced_works: list[str] | None = None,
) -> dict:
    result = {
        "id": openalex_id or "https://openalex.org/WNEW",
        "display_name": title,
        "doi": f"https://doi.org/{doi}" if doi else None,
        "publication_date": date,
        "publication_year": int(date[:4]),
        "abstract_inverted_index": None,
        "referenced_works": referenced_works or [],
        "cited_by_count": 7,
        "authorships": [],
    }
    if abstract:
        result["abstract_inverted_index"] = {
            token: [index] for index, token in enumerate(abstract.split())
        }
    if arxiv_id:
        result["ids"] = {"arxiv": f"https://arxiv.org/abs/{arxiv_id}"}
    return result


def openalex_search_payload(*works: dict) -> str:
    return json.dumps({"results": list(works)})


def test_parse_bib_entries_and_explicit_seed_split(tmp_path: Path):
    module = load_module()
    bib, config_path = write_inputs(tmp_path)
    entries = module.parse_bib(bib.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))

    assert [entry["key"] for entry in entries] == [
        "domain2020",
        "method2021",
        "existing2022",
    ]
    assert entries[1]["arxiv_id"] == "2101.00001v2"
    domain, method = module.split_seeds(entries, config)
    assert [entry["key"] for entry in domain] == ["domain2020"]
    assert [entry["key"] for entry in method] == ["method2021"]


def test_domain_seed_defaults_to_non_method_identifiable_entries(tmp_path: Path):
    module = load_module()
    bib, _ = write_inputs(tmp_path)
    entries = module.parse_bib(bib.read_text(encoding="utf-8"))
    domain, method = module.split_seeds(
        entries,
        {"method_seeds": ["method2021"], "exclude_seed_keys": []},
    )
    assert [entry["key"] for entry in domain] == ["domain2020", "existing2022"]
    assert [entry["key"] for entry in method] == ["method2021"]


def test_openalex_forward_backward_and_abstract_reconstruction(tmp_path: Path):
    module = load_module()
    bib, config_path = write_inputs(tmp_path)
    seed = work(
        "Domain Anchor Study",
        doi="10.1000/domain",
        openalex_id="https://openalex.org/WSEED",
        referenced_works=["https://openalex.org/WBACK"],
    )
    forward = work(
        "Domain Method Forward",
        doi="10.1000/forward",
        abstract="domain method evidence",
        openalex_id="https://openalex.org/WFORWARD",
    )
    backward = work(
        "Domain Method Backward",
        doi="10.1000/backward",
        abstract="method domain context",
        openalex_id="https://openalex.org/WBACK",
    )
    calls: list[str] = []

    def fake_http_get(url: str, **kwargs):
        calls.append(url)
        if "/works/doi:10.1000/domain" in url:
            return 200, json.dumps(seed)
        if "filter=cites:WSEED" in url:
            return 200, openalex_search_payload(forward)
        if url.endswith("/works/WBACK"):
            return 200, json.dumps(backward)
        if "filter=cites" in url:
            return 200, openalex_search_payload()
        return 200, json.dumps({"results": []})

    report, code = module.run_scan(
        bib_path=bib,
        config_path=config_path,
        out_dir=tmp_path / "out",
        http_get_fn=fake_http_get,
    )
    titles = {item["title"] for item in report["candidates"]}
    assert code == 0
    assert "Domain Method Forward" in titles
    assert "Domain Method Backward" in titles
    forward_item = next(
        item for item in report["candidates"] if item["title"] == "Domain Method Forward"
    )
    assert forward_item["abstract"] == "domain method evidence"
    assert any("filter=cites:WSEED" in url for url in calls)
    assert report["channel_statuses"]["openalex_snowball"] == "ok"


def test_crossref_and_arxiv_atom_parsers(tmp_path: Path):
    module = load_module()
    crossref = {
        "message": {
            "items": [
                {
                    "title": ["Crossref Domain Method"],
                    "DOI": "10.1000/crossref",
                    "published": {"date-parts": [[2023, 4, 2]]},
                    "abstract": "<jats:p>domain method abstract</jats:p>",
                }
            ]
        }
    }
    atom = dedent(
        """
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2301.12345v2</id>
            <title>Arxiv Domain Method</title>
            <summary>domain method summary</summary>
            <published>2023-01-02T00:00:00Z</published>
          </entry>
        </feed>
        """
    ).strip()
    crossref_items = module.parse_crossref(json.dumps(crossref))
    arxiv_items = module.parse_arxiv(atom)
    assert crossref_items[0]["doi"] == "10.1000/crossref"
    assert crossref_items[0]["abstract"] == "domain method abstract"
    assert arxiv_items[0]["arxiv_id"] == "2301.12345v2"
    assert arxiv_items[0]["title"] == "Arxiv Domain Method"
    assert arxiv_items[0]["first_public_date"] == "2023-01-02"


def test_deduplication_bib_exclusion_and_earliest_date(tmp_path: Path):
    module = load_module()
    bib, config_path = write_inputs(tmp_path)
    candidates = [
        {
            "title": "Merged Work",
            "doi": "https://doi.org/10.1000/MERGED",
            "first_public_date": "2024-03-01",
            "abstract": "later abstract",
            "source_channel": "crossref_search",
        },
        {
            "title": "Merged Work Version",
            "arxiv_id": "2401.11111v2",
            "doi": "10.1000/merged",
            "first_public_date": "2023-12-20",
            "abstract": "earlier abstract",
            "source_channel": "arxiv_search",
        },
        {
            "title": "Merged Work",
            "first_public_date": "2024-01-01",
            "source_channel": "openalex_search",
        },
        {
            "title": "Existing Candidate",
            "doi": "10.1000/existing",
            "first_public_date": "2021-01-01",
            "source_channel": "crossref_search",
        },
    ]
    merged = module.merge_candidates(candidates, module.parse_bib(bib.read_text()))
    assert len(merged) == 1
    assert merged[0]["doi"] == "10.1000/merged"
    assert merged[0]["arxiv_id"] == "2401.11111"
    assert merged[0]["first_public_date"] == "2023-12-20"
    assert merged[0]["abstract"] == "earlier abstract"


def test_tiering_is_deterministic_and_marks_missing_abstract(tmp_path: Path):
    module = load_module()
    config = {
        "core_terms": ["domain", "method"],
        "red_flag_terms": ["direct-scoop"],
        "exclude_terms": ["withdrawn"],
        "domain_anchor_terms": ["domain"],
    }
    raw = [
        {"title": "Direct-scoop method study", "abstract": "domain direct-scoop result"},
        {"title": "Method domain study", "abstract": "method domain result"},
        {"title": "Withdrawn domain method", "abstract": "withdrawn"},
        {"title": "Method only", "abstract": None},
    ]
    first = module.score_candidates(raw, config)
    second = module.score_candidates(list(reversed(raw)), config)
    assert first == second
    assert first[0]["title"] == "Direct-scoop method study"
    assert first[0]["tier"] == "A"
    assert first[0]["score"] > first[1]["score"]
    assert next(item for item in first if item["title"] == "Method only")["needs_fulltext_check"] is True
    assert next(item for item in first if item["title"].startswith("Withdrawn"))["tier"] == "C"
    assert [item["title"] for item in first] == [item["title"] for item in second]


def test_openalex_snowball_resolves_arxiv_only_seed_via_datacite_doi(tmp_path: Path):
    module = load_module()
    calls: list[str] = []
    seed = {"key": "arx2024", "doi": None, "arxiv_id": "2401.12345v2"}

    def fake_http_get(url: str, **kwargs):
        calls.append(url)
        if "/works/doi:10.48550/arXiv.2401.12345" in url:
            return 200, json.dumps({"id": "https://openalex.org/WARX", "referenced_works": []})
        if "filter=cites:WARX" in url:
            return 200, openalex_search_payload(work("Citing Paper", doi="10.1000/cite"))
        return 200, json.dumps({"results": []})

    found = module.discover_openalex_snowball([seed], fake_http_get)
    assert len(found) == 1
    assert any("/works/doi:10.48550/arXiv.2401.12345" in url for url in calls)


def test_date_window_keeps_year_only_entries_within_year_bounds(tmp_path: Path):
    module = load_module()
    assert module._date_in_window("2025", "2025-01-01", "2025-12-31") is True
    assert module._date_in_window("2024", "2025-01-01", "2025-12-31") is False
    assert module._date_in_window("2026", "2025-01-01", "2025-12-31") is False


def test_all_enabled_channels_fail_returns_d2_exit_code(tmp_path: Path):
    module = load_module()
    bib, config_path = write_inputs(tmp_path)

    def fail_http_get(url: str, **kwargs):
        return -1, None

    report, code = module.run_scan(
        bib_path=bib,
        config_path=config_path,
        out_dir=tmp_path / "out",
        http_get_fn=fail_http_get,
    )
    assert code == 2
    assert report["channel_statuses"] == {
        "openalex_snowball": "failed",
        "openalex_search": "failed",
        "crossref_search": "failed",
        "arxiv_search": "failed",
    }
    assert (tmp_path / "out" / "SCOOP_REPORT.json").is_file()


def test_verify_script_integration_and_d1_fallback(tmp_path: Path):
    module = load_module()
    candidate = {"id": "candidate-1", "title": "A candidate", "doi": "10.1000/a"}
    verify = tmp_path / "verify_ok.py"
    verify.write_text(
        """import json, sys\ndata = json.load(open(sys.argv[sys.argv.index('--input') + 1]))\njson.dump({'papers': [{'id': item['id'], 'status': 'verified', 'method': 'fixture'} for item in data]}, open(sys.argv[sys.argv.index('--output') + 1], 'w'))\n""",
        encoding="utf-8",
    )
    result = module.verify_candidates([candidate], verify)
    assert result[0]["verification"] == "verified"
    assert result[0]["verification_method"] == "fixture"

    missing = module.verify_candidates([candidate], tmp_path / "missing.py")
    assert missing[0]["verification"] == "unverified"
    assert "missing" in missing[0]["verify_reason"]

    failing = tmp_path / "verify_fail.py"
    failing.write_text("raise SystemExit(3)\n", encoding="utf-8")
    fallback = module.verify_candidates([candidate], failing)
    assert fallback[0]["verification"] == "unverified"
    assert "exit code 3" in fallback[0]["verify_reason"]


def test_render_only_extra_candidates_reverifies_and_renders(tmp_path: Path):
    module = load_module()
    bib, config_path = write_inputs(tmp_path)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    existing = {
        "version": 1,
        "candidates": [{"title": "Existing scan", "doi": "10.1000/scan", "tier": "B", "score": 2, "source_channels": ["openalex_forward"]}],
        "channel_statuses": {"openalex_search": "ok"},
        "verification_summary": {},
    }
    (out_dir / "SCOOP_REPORT.json").write_text(json.dumps(existing), encoding="utf-8")
    extra = tmp_path / "gap_fill.json"
    extra.write_text(
        json.dumps({"candidates": [{"title": "Gap fill", "doi": "10.1000/gap", "abstract": "domain method"}]}),
        encoding="utf-8",
    )
    verify = tmp_path / "verify.py"
    verify.write_text(
        """import json, sys\ninp = sys.argv[sys.argv.index('--input') + 1]\nout = sys.argv[sys.argv.index('--output') + 1]\ndata = json.load(open(inp))\njson.dump({'papers': [{'id': p['id'], 'status': 'verified'} for p in data]}, open(out, 'w'))\n""",
        encoding="utf-8",
    )
    report, code = module.run_scan(
        bib_path=bib,
        config_path=config_path,
        out_dir=out_dir,
        verify_script=verify,
        extra_candidates=extra,
        render_only=True,
    )
    assert code == 0
    assert {item["title"] for item in report["candidates"]} == {"Existing scan", "Gap fill"}
    existing_out = next(item for item in report["candidates"] if item["title"] == "Existing scan")
    assert existing_out["source_channels"] == ["openalex_forward"]
    assert all(item["verification"] == "verified" for item in report["candidates"])
    assert "Gap fill" in (out_dir / "SCOOP_REPORT.md").read_text(encoding="utf-8")


def test_report_markdown_contains_required_sections(tmp_path: Path):
    module = load_module()
    report = {
        "version": 1,
        "candidates": [
            {"title": "A", "tier": "A", "score": 6, "verification": "verified"},
            {"title": "B", "tier": "B", "score": 2, "verification": "unverified", "needs_fulltext_check": True},
            {"title": "C", "tier": "C", "score": 0, "verification": "unverified"},
        ],
        "channel_statuses": {"openalex_search": "ok"},
    }
    markdown = module.render_markdown(report)
    for heading in (
        "# Scoop and Citation-Graph Report",
        "## Summary",
        "## Channel telemetry",
        "## Verification summary",
        "## Tier A",
        "## Tier B",
        "## Tier C",
        "## Unverified candidates",
        "## Needs full-text check",
    ):
        assert heading in markdown


def test_cli_end_to_end_with_fully_offline_fixture(tmp_path: Path):
    bib, config_path = write_inputs(tmp_path)
    out_dir = tmp_path / "cli-out"
    config_path.write_text(json.dumps({"queries": [], "domain_seeds": []}), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--bib", str(bib), "--config", str(config_path), "--out-dir", str(out_dir)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0
    report = json.loads((out_dir / "SCOOP_REPORT.json").read_text(encoding="utf-8"))
    assert report["version"] == 1
    assert (out_dir / "SCOOP_REPORT.md").is_file()
