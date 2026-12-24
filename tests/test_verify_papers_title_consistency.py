"""Tests for optional identifier-to-title consistency checking in tools/verify_papers.py."""

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "verify_papers.py"


def load_module():
    spec = importlib.util.spec_from_file_location("verify_papers", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _patch_http_get(monkeypatch, mod, responses):
    queue = list(responses)
    calls = {"n": 0, "urls": []}

    def fake_http_get(url, headers=None, timeout=30):
        calls["n"] += 1
        calls["urls"].append(url)
        return queue.pop(0)

    monkeypatch.setattr(mod, "http_get", fake_http_get)
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    return calls


CROSSREF_ATTENTION = json.dumps({
    "status": "ok",
    "message": {
        "DOI": "10.1000/attention",
        "title": ["Attention Is All You Need"],
    },
})

CROSSREF_SUBTITLE_AND_HTML = json.dumps({
    "status": "ok",
    "message": {
        "DOI": "10.1000/muller",
        "title": ["<i>M\u00fcller</i> &amp; Co.: Deep Residual Learning"],
        "subtitle": ["For Image Recognition"],
        "original-title": ["Deep Residual Learning for Image Recognition"],
    },
})

CROSSREF_COMBINED_SUBTITLE = json.dumps({
    "status": "ok",
    "message": {
        "DOI": "10.1000/lost",
        "title": ["Lost in the Middle: How Language Models Use Long Contexts"],
    },
})

ARXIV_ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title type="html">ArXiv Query: id_list=1706.03762</title>
  <entry>
    <id>http://arxiv.org/abs/1706.03762v7</id>
    <title>Attention Is All You
  Need &amp; More</title>
  </entry>
</feed>
"""


# ── CrossRef DOI title consistency ──────────────────────────────────────────

def test_crossref_matching_and_mismatched_title_cold_and_warm_cache(monkeypatch):
    mod = load_module()
    calls = _patch_http_get(monkeypatch, mod, [(200, CROSSREF_ATTENTION)])
    cache = {}

    # Cold cache: matching title
    p_good = mod.PaperInput(id="p1", doi="10.1000/attention", title="Attention Is All You Need")
    (r_good,) = mod.verify_papers(
        [p_good],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )
    assert calls["n"] == 1
    assert r_good.status == "verified"
    assert r_good.method == "crossref"
    assert r_good.title_check == {
        "status": "match",
        "registered_titles": ["Attention Is All You Need"],
        "token_overlap": 1.0,
    }
    verdict_good, metrics_good = mod.compute_verdict([r_good], 0.2)
    assert verdict_good == "PASS"
    assert metrics_good["warnings"] == []

    # Warm cache: same DOI with a fabricated title must still be flagged as differs
    p_bad = mod.PaperInput(id="p2", doi="10.1000/attention", title="Quantum Gravity in Flatland")
    (r_bad,) = mod.verify_papers(
        [p_bad],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )
    assert calls["n"] == 1  # served from cache
    assert r_bad.status == "verified"
    assert r_bad.method == "crossref"
    assert r_bad.title_check["status"] == "differs"
    assert r_bad.title_check["registered_titles"] == ["Attention Is All You Need"]
    assert r_bad.title_check["token_overlap"] == 0.0

    verdict_bad, metrics_bad = mod.compute_verdict([r_bad], 0.2)
    assert verdict_bad == "WARN"
    assert "title_mismatch_present" in metrics_bad["warnings"]
    assert metrics_bad["hallucination_rate"] == 0.0


def test_crossref_same_batch_duplicate_doi_evaluates_each_title_independently(monkeypatch):
    mod = load_module()
    calls = _patch_http_get(monkeypatch, mod, [(200, CROSSREF_ATTENTION)])

    papers = [
        mod.PaperInput(id="p1", doi="10.1000/attention", title="Attention Is All You Need"),
        mod.PaperInput(id="p2", doi="10.1000/attention", title="Unrelated Paper Title"),
    ]
    r1, r2 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )

    assert calls["n"] == 1
    assert r1.title_check["status"] == "match"
    assert r2.title_check["status"] == "differs"


def test_crossref_normalizes_html_diacritics_braces_and_matches_all_registered_titles(monkeypatch):
    mod = load_module()
    cache = {}
    _patch_http_get(monkeypatch, mod, [(200, CROSSREF_SUBTITLE_AND_HTML)])

    variants = [
        "{Muller} & Co.: Deep Residual Learning",
        "Müller & Co. — Deep Residual Learning: For Image Recognition",
        "Deep Residual Learning for Image Recognition.",
    ]
    for idx, title in enumerate(variants):
        p = mod.PaperInput(id=f"p{idx}", doi="10.1000/muller", title=title)
        (res,) = mod.verify_papers(
            [p],
            arxiv_batch_size=40,
            fuzzy_threshold=0.6,
            user_email="a@b.c",
            cache=cache,
            check_title_consistency=True,
        )
        assert res.title_check["status"] == "match", f"expected match for {title!r}, got {res.title_check}"


def test_crossref_subtitle_omission_is_flagged_differs_with_partial_overlap(monkeypatch):
    mod = load_module()
    _patch_http_get(monkeypatch, mod, [(200, CROSSREF_COMBINED_SUBTITLE)])

    p = mod.PaperInput(id="p1", doi="10.1000/lost", title="Lost in the Middle")
    (res,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert res.status == "verified"
    assert res.title_check["status"] == "differs"
    assert 0.0 < res.title_check["token_overlap"] < 1.0


def test_crossref_404_s2_fallback_and_rate_limit_report_unknown(monkeypatch):
    mod = load_module()
    s2_hit = json.dumps({
        "data": [{"title": "Attention Is All You Need", "year": 2017, "externalIds": {"ArXiv": "1706.03762"}}]
    })
    _patch_http_get(monkeypatch, mod, [(404, None), (200, s2_hit), (429, None), (429, None)])
    monkeypatch.setattr(mod, "_s2_throttle", lambda: None)

    p_fallback = mod.PaperInput(id="p1", doi="10.1000/missing", title="Attention Is All You Need")
    p_pending = mod.PaperInput(id="p2", doi="10.1000/ratelimited", title="Some Title")
    r_fb, r_pend = mod.verify_papers(
        [p_fallback, p_pending],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )

    assert r_fb.status == "verified"
    assert r_fb.method == "s2_fallback_from_doi"
    assert r_fb.title_check == {
        "status": "unknown",
        "registered_titles": [],
        "reason": "not_verified_by_id",
    }

    assert r_pend.status == "verify_pending"
    assert r_pend.title_check == {
        "status": "unknown",
        "registered_titles": [],
        "reason": "not_verified_by_id",
    }


# ── arXiv ID title consistency ──────────────────────────────────────────────

def test_arxiv_title_consistency_cold_warm_and_same_batch(monkeypatch):
    mod = load_module()
    calls = _patch_http_get(monkeypatch, mod, [(200, ARXIV_ATOM_FEED)])
    cache = {}

    papers = [
        mod.PaperInput(id="p1", arxiv_id="1706.03762", title="Attention Is All You Need & More"),
        mod.PaperInput(id="p2", arxiv_id="1706.03762v7", title="Fabricated Transformer Paper"),
        mod.PaperInput(id="p3", arxiv_id="1706.03762", title="ArXiv Query: id_list=1706.03762"),
    ]
    r1, r2, r3 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )

    assert calls["n"] == 1
    assert r1.title_check["status"] == "match"
    assert r1.title_check["registered_titles"] == ["Attention Is All You Need & More"]
    assert r2.title_check["status"] == "differs"
    # Feed-level <title> must never be mistaken for an entry's <title>
    assert r3.title_check["status"] == "differs"

    # Warm cache serves without a second HTTP call and still detects mismatch
    p4 = mod.PaperInput(id="p4", arxiv_id="1706.03762", title="Completely Different Title")
    (r4,) = mod.verify_papers(
        [p4],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )
    assert calls["n"] == 1
    assert r4.title_check["status"] == "differs"


def test_arxiv_entry_without_title_reports_unknown(monkeypatch):
    mod = load_module()
    feed_no_title = "<feed><entry><id>http://arxiv.org/abs/1706.03762v7</id></entry></feed>"
    _patch_http_get(monkeypatch, mod, [(200, feed_no_title)])

    p = mod.PaperInput(id="p1", arxiv_id="1706.03762", title="Attention Is All You Need")
    (res,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert res.status == "verified"
    assert res.title_check == {
        "status": "unknown",
        "registered_titles": [],
        "reason": "no_registered_title",
    }


# ── Legacy cache, missing title, and CLI compatibility ──────────────────────

def test_legacy_cache_without_registered_titles_refreshes_when_checking_titles(monkeypatch):
    mod = load_module()
    # Layer 1 (arXiv) executes before Layer 2 (CrossRef).
    calls = _patch_http_get(monkeypatch, mod, [(200, ARXIV_ATOM_FEED), (200, CROSSREF_ATTENTION)])
    legacy_cache = {
        "doi:10.1000/attention": {
            "status": "verified",
            "method": "crossref",
            "confidence": "high",
            "reason": None,
            "identifiers": {"doi": "10.1000/attention"},
            "ts": 10**12,
        },
        "arxiv:1706.03762": {
            "status": "verified",
            "method": "arxiv",
            "confidence": "high",
            "reason": None,
            "identifiers": {"arxiv_id": "1706.03762"},
            "ts": 10**12,
        },
    }

    papers = [
        mod.PaperInput(id="p1", doi="10.1000/attention", title="Wrong DOI Title"),
        mod.PaperInput(id="p2", arxiv_id="1706.03762", title="Wrong arXiv Title"),
    ]
    r1, r2 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=legacy_cache,
        check_title_consistency=True,
    )

    assert calls["n"] == 2
    assert r1.title_check["status"] == "differs"
    assert r2.title_check["status"] == "differs"
    assert legacy_cache["doi:10.1000/attention"]["registered_titles"] == ["Attention Is All You Need"]
    assert legacy_cache["arxiv:1706.03762"]["registered_titles"] == ["Attention Is All You Need & More"]


def test_missing_input_title_reports_unknown_without_warning(monkeypatch):
    mod = load_module()
    _patch_http_get(monkeypatch, mod, [(200, CROSSREF_ATTENTION)])

    p = mod.PaperInput(id="p1", doi="10.1000/attention", title=None)
    (res,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert res.status == "verified"
    assert res.title_check == {
        "status": "unknown",
        "registered_titles": ["Attention Is All You Need"],
        "reason": "no_input_title",
    }
    verdict, metrics = mod.compute_verdict([res], 0.2)
    assert verdict == "PASS"
    assert metrics["warnings"] == []


def test_cli_flag_off_keeps_legacy_schema_and_flag_on_emits_title_check(monkeypatch, tmp_path):
    mod = load_module()
    input_path = tmp_path / "papers.json"
    out_off = tmp_path / "out_off.json"
    out_on = tmp_path / "out_on.json"
    cache_dir = tmp_path / "cache"

    input_path.write_text(json.dumps([
        {"id": "p1", "doi": "10.1000/attention", "title": "Wrong Title"},
    ]), encoding="utf-8")

    # First run with flag OFF populates cache (including registered_titles) but emits legacy schema
    calls = _patch_http_get(monkeypatch, mod, [(200, CROSSREF_ATTENTION)])
    monkeypatch.setattr(
        sys,
        "argv",
        ["verify_papers.py", "--input", str(input_path), "--output", str(out_off), "--cache-dir", str(cache_dir)],
    )
    assert mod.main() == 0
    data_off = json.loads(out_off.read_text(encoding="utf-8"))
    assert data_off["verdict"] == "PASS"
    assert "title_check" not in data_off["papers"][0]
    assert calls["n"] == 1

    # Second run with flag ON hits the populated cache and flags the mismatch
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_papers.py",
            "--input", str(input_path),
            "--output", str(out_on),
            "--cache-dir", str(cache_dir),
            "--check-title-consistency",
        ],
    )
    assert mod.main() == 0
    data_on = json.loads(out_on.read_text(encoding="utf-8"))
    assert calls["n"] == 1
    assert data_on["verdict"] == "WARN"
    assert "title_mismatch_present" in data_on["warnings"]
    assert data_on["papers"][0]["title_check"]["status"] == "differs"


# ── Regression tests from independent review ────────────────────────────────

def test_duplicate_input_ids_do_not_mask_title_mismatch(monkeypatch):
    mod = load_module()
    _patch_http_get(monkeypatch, mod, [(200, CROSSREF_ATTENTION)])

    papers = [
        mod.PaperInput(id="dup", doi="10.1000/attention", title="Fabricated Title"),
        mod.PaperInput(id="dup", doi="10.1000/attention", title="Attention Is All You Need"),
    ]
    r1, r2 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert r1.title_check["status"] == "differs"
    assert r2.title_check["status"] == "match"
    verdict, metrics = mod.compute_verdict([r1, r2], 0.2)
    assert verdict == "WARN"
    assert "title_mismatch_present" in metrics["warnings"]


def test_legacy_cache_refresh_failure_preserves_verified_status_and_cache(monkeypatch):
    mod = load_module()
    _patch_http_get(
        monkeypatch,
        mod,
        [(429, None), (429, None), (429, None), (429, None), (429, None)],
    )
    legacy_cache = {
        "arxiv:1706.03762": {
            "status": "verified",
            "method": "arxiv",
            "confidence": "high",
            "reason": None,
            "identifiers": {"arxiv_id": "1706.03762"},
            "ts": 10**12,
        },
        "doi:10.1000/attention": {
            "status": "verified",
            "method": "crossref",
            "confidence": "high",
            "reason": None,
            "identifiers": {"doi": "10.1000/attention"},
            "ts": 10**12,
        },
    }

    papers = [
        mod.PaperInput(id="p1", arxiv_id="1706.03762", title="Wrong Title"),
        mod.PaperInput(id="p2", doi="10.1000/attention", title="Wrong Title"),
    ]
    r1, r2 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=legacy_cache,
        check_title_consistency=True,
    )

    assert r1.status == "verified"
    assert r1.title_check == {
        "status": "unknown",
        "registered_titles": [],
        "reason": "metadata_refresh_pending",
    }
    assert r2.status == "verified"
    assert r2.title_check == {
        "status": "unknown",
        "registered_titles": [],
        "reason": "metadata_refresh_pending",
    }
    # Legacy cache stays verified and without registered_titles so a later run retries.
    assert legacy_cache["arxiv:1706.03762"]["status"] == "verified"
    assert "registered_titles" not in legacy_cache["arxiv:1706.03762"]
    assert legacy_cache["doi:10.1000/attention"]["status"] == "verified"
    assert "registered_titles" not in legacy_cache["doi:10.1000/attention"]


def test_arxiv_prefixed_namespace_and_cdata_title(monkeypatch):
    mod = load_module()
    feed = """<?xml version="1.0" encoding="UTF-8"?>
    <atom:feed xmlns:atom="http://www.w3.org/2005/Atom">
      <atom:entry>
        <atom:id>https://arxiv.org/abs/1706.03762v7</atom:id>
        <atom:title><![CDATA[Attention Is All You Need]]></atom:title>
      </atom:entry>
    </atom:feed>
    """
    _patch_http_get(monkeypatch, mod, [(200, feed)])

    p = mod.PaperInput(id="p1", arxiv_id="1706.03762", title="Attention Is All You Need")
    (res,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert res.status == "verified"
    assert res.title_check["status"] == "match"


def test_crossref_corrupt_json_does_not_poison_cache_metadata(monkeypatch):
    mod = load_module()
    calls = _patch_http_get(monkeypatch, mod, [(200, "{corrupt json"), (200, CROSSREF_ATTENTION)])
    cache = {}

    p = mod.PaperInput(id="p1", doi="10.1000/attention", title="Wrong Title")
    (r1,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )
    assert r1.status == "verified"
    assert r1.title_check["status"] == "unknown"
    assert "registered_titles" not in cache["doi:10.1000/attention"]

    # Next run refreshes metadata and catches the mismatch
    (r2,) = mod.verify_papers(
        [p],
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=cache,
        check_title_consistency=True,
    )
    assert calls["n"] == 2
    assert r2.title_check["status"] == "differs"


def test_crossref_bilingual_titles_and_subtitles_pair_positionally(monkeypatch):
    mod = load_module()
    bilingual = json.dumps({
        "status": "ok",
        "message": {
            "DOI": "10.1000/bilingual",
            "title": ["English Main", "Titre Francais"],
            "subtitle": ["English Sub", "Sous-titre Francais"],
        },
    })
    _patch_http_get(monkeypatch, mod, [(200, bilingual)])

    papers = [
        mod.PaperInput(id="p1", doi="10.1000/bilingual", title="English Main: English Sub"),
        mod.PaperInput(id="p2", doi="10.1000/bilingual", title="Titre Francais: Sous-titre Francais"),
        mod.PaperInput(id="p3", doi="10.1000/bilingual", title="English Main: Sous-titre Francais"),
    ]
    r1, r2, r3 = mod.verify_papers(
        papers,
        arxiv_batch_size=40,
        fuzzy_threshold=0.6,
        user_email="a@b.c",
        cache=None,
        check_title_consistency=True,
    )
    assert r1.title_check["status"] == "match"
    assert r2.title_check["status"] == "match"
    assert r3.title_check["status"] == "differs"

