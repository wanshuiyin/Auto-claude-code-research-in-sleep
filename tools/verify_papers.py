#!/usr/bin/env python3
"""
verify_papers.py — Pre-search paper-existence verification helper.

Verifies that candidate papers found by literature-search skills actually exist
via 3-layer fallback (arXiv API → CrossRef DOI lookup → Semantic Scholar fuzzy
title match). Designed to catch LLM hallucination at search time, before
fabricated references propagate through downstream skills.

Used by `/research-lit` (Step 1.5, mandatory), `/idea-creator`, `/novelty-check`.

Helper resolution chain: `.aris/tools/verify_papers.py` →
`tools/verify_papers.py` → `$ARIS_REPO/tools/verify_papers.py` →
`$ARIS_REPO/tools/verify_papers.py` via the global pointer file
`~/.aris/repo` (#366). See
`skills/shared-references/wiki-helper-resolution.md` for the canonical pattern.

CLI:

  python3 verify_papers.py --input papers.json --output verified.json
      [--arxiv-batch-size 40]
      [--s2-fuzzy-threshold 0.6]
      [--cache-scope project|user]
      [--cache-dir PATH]
      [--cache-ttl-days 30]
      [--no-cache]
      [--hallucination-warn-threshold 0.2]
      [--check-title-consistency]

Convenience entries (normalized to the same input schema internally):

  python3 verify_papers.py --arxiv-ids 2307.03172,2401.12345
  python3 verify_papers.py --titles-file titles.txt

Stdin/stdout supported via `-`:

  cat papers.json | python3 verify_papers.py --input - --output -

Input schema (papers.json):

  [
    {"id": "p1", "arxiv_id": "2307.03172", "doi": null, "title": "Lost in the Middle"},
    {"id": "p2", "arxiv_id": null, "doi": "10.1016/...", "title": "AgentAI"},
    {"id": "p3", "arxiv_id": null, "doi": null, "title": "Some Paper"}
  ]

  `arxiv_id` may be a bare ID (`2307.03172`, `cs/0601001`), `arXiv:<id>`, or
  an arxiv.org abs/pdf/html link.

Output schema (verified.json):

  {
    "verdict": "PASS | WARN | BLOCKED | ERROR",
    "hallucination_rate": 0.33,
    "pending_rate": 0.0,
    "warnings": ["high_hallucination_rate"],
    "papers": [
      {"id": "p1", "status": "verified",       "method": "arxiv",    "confidence": "high"},
      {"id": "p2", "status": "verified",       "method": "crossref", "confidence": "high"},
      {"id": "p3", "status": "unverified",     "method": null,       "reason": "no_arxiv_no_doi_no_s2_match"},
      {"id": "p4", "status": "verify_pending", "method": null,       "reason": "transient_api_failure"}
    ]
  }

Status semantics:

  verified        — at least one layer confirmed existence
  unverified      — all applicable layers ran cleanly and found no match
  verify_pending  — any layer hit transient failure (5xx, timeout, rate-limit) and
                    no earlier layer verified; do NOT count against hallucination rate
  error           — input malformed for this entry; rare

Top-level verdict:

  PASS    — hallucination_rate <= threshold AND no pending
  WARN    — hallucination_rate >  threshold OR any pending
  BLOCKED — input/output/cache prerequisites missing
  ERROR   — tool itself crashed or output cannot be written

Cache key priority: arxiv > doi > title-hash. Cache value retains all identifiers.

Email for CrossRef User-Agent: reads `ARIS_VERIFY_EMAIL` env, falls back to
`aris-research@anonymous.local` (placeholder, not a real address). Set the env
to reduce CrossRef rate-limit risk:

  export ARIS_VERIFY_EMAIL="you@institution.edu"
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# ──────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────

ARXIV_API = "https://export.arxiv.org/api/query"
CROSSREF_API = "https://api.crossref.org/works"
S2_API = "https://api.semanticscholar.org/graph/v1/paper/search"
# Semantic Scholar's documented limit for an issued key is 1 request/second,
# cumulative across all endpoints; unauthenticated callers share one pool and get
# 429 under any load. Pace ourselves and send the key when the env var is set.
S2_MIN_INTERVAL_SEC = 1.05
# 429 is the expected answer under that ceiling, not a terminal failure.
S2_ATTEMPTS = 3
_s2_last_call = 0.0

DEFAULT_BATCH_SIZE = 40
DEFAULT_FUZZY_THRESHOLD = 0.6
DEFAULT_CACHE_TTL_DAYS = 30
DEFAULT_HALLUCINATION_WARN_THRESHOLD = 0.2

def _arxiv_user_agent() -> str:
    contact = os.environ.get("ARIS_VERIFY_EMAIL", "").strip()
    base = "verify-papers/1.0 (+https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)"
    return f"{base} (mailto:{contact})" if contact else base


ARXIV_VERSION_RE = re.compile(r"v\d+$")
# What surrounds an ID that is cited or linked rather than given bare: an
# `arXiv:` prefix or an arxiv.org abs/pdf/html link before it, and a `.pdf`
# suffix, a trailing slash, a query or fragment, or a `[cs.CL]` stamp after it.
ARXIV_PREFIX_RE = re.compile(
    r"^(?:arxiv:\s*|(?:https?://)?(?:www\.|export\.)?arxiv\.org/(?:abs|pdf|html)/)", re.IGNORECASE
)
ARXIV_SUFFIX_RE = re.compile(r"(?:\.pdf)?/?(?:[?#]\S*)?(?:\s*\[[^\]]*\])?$", re.IGNORECASE)
TITLE_NORMALIZE_RE = re.compile(r"[^\w\s]", re.UNICODE)
WHITESPACE_RE = re.compile(r"\s+")
HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9:_-]*(?:\s+[^<>]*)?/?>")
ARXIV_ENTRY_RE = re.compile(r"<entry\b[^>]*>(.*?)</entry>", re.DOTALL | re.IGNORECASE)
ARXIV_ABS_URL_RE = re.compile(r"^https?://arxiv\.org/abs/(\S+)$", re.IGNORECASE)
ARXIV_ID_RE = re.compile(r"<id>\s*https?://arxiv\.org/abs/([^<\s]+?)\s*</id>", re.IGNORECASE)
ARXIV_TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.DOTALL | re.IGNORECASE)


# ──────────────────────────────────────────────────────────────────────────
# Data shapes
# ──────────────────────────────────────────────────────────────────────────

@dataclass
class PaperInput:
    id: str
    arxiv_id: str | None = None
    doi: str | None = None
    title: str | None = None


@dataclass
class PaperResult:
    id: str
    status: str  # verified | unverified | verify_pending | error
    method: str | None = None  # arxiv | crossref | s2 | None
    confidence: str | None = None  # high | medium | low
    reason: str | None = None
    identifiers: dict[str, str] = field(default_factory=dict)
    title_check: dict[str, Any] | None = None


# ──────────────────────────────────────────────────────────────────────────
# Normalization & cache keys
# ──────────────────────────────────────────────────────────────────────────

def normalize_arxiv_id(raw: str) -> tuple[str, str | None]:
    """Return (id_without_version, original_version_or_none).

    Strips an `arXiv:` prefix or an arxiv.org link and what follows the ID,
    then splits off the version.
    """
    raw = ARXIV_SUFFIX_RE.sub("", ARXIV_PREFIX_RE.sub("", raw.strip()))
    m = ARXIV_VERSION_RE.search(raw)
    if m:
        return raw[: m.start()], m.group(0)
    return raw, None


def normalize_doi(raw: str) -> str:
    return raw.strip().lower().lstrip("https://doi.org/").lstrip("doi.org/")


def normalize_title(raw: str) -> str:
    """Lowercase + Unicode NFKD + strip punctuation + collapse whitespace."""
    t = unicodedata.normalize("NFKD", raw).lower()
    t = TITLE_NORMALIZE_RE.sub(" ", t)
    t = WHITESPACE_RE.sub(" ", t).strip()
    return t


def _clean_title(raw: str) -> str:
    """Strip inline HTML/XML tags, unescape entities, and collapse whitespace."""
    return WHITESPACE_RE.sub(" ", html.unescape(HTML_TAG_RE.sub("", raw))).strip()


def _normalize_consistency_title(raw: str) -> str:
    """Fold diacritics, drop BibTeX braces, casefold, and normalize punctuation."""
    decomposed = unicodedata.normalize("NFKD", _clean_title(raw))
    folded = "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()
    folded = folded.replace("{", "").replace("}", "")
    return WHITESPACE_RE.sub(" ", TITLE_NORMALIZE_RE.sub(" ", folded)).strip()


def evaluate_title_consistency(
    input_title: str | None,
    registered_titles: list[str],
    *,
    verified_by_id: bool,
) -> dict[str, Any]:
    """Compare an input title against titles registered for an arXiv ID or DOI."""
    if not verified_by_id:
        return {"status": "unknown", "registered_titles": [], "reason": "not_verified_by_id"}
    in_norm = _normalize_consistency_title(input_title) if input_title else ""
    if not in_norm:
        return {"status": "unknown", "registered_titles": registered_titles, "reason": "no_input_title"}
    comparable = [norm for reg in registered_titles if (norm := _normalize_consistency_title(reg))]
    if not comparable:
        return {"status": "unknown", "registered_titles": [], "reason": "no_registered_title"}

    in_words = set(in_norm.split())
    best_overlap = 0.0
    for reg_norm in comparable:
        if in_norm == reg_norm:
            return {
                "status": "match",
                "registered_titles": registered_titles,
                "token_overlap": 1.0,
            }
        reg_words = set(reg_norm.split())
        overlap = len(in_words & reg_words) / max(len(in_words), len(reg_words))
        if overlap > best_overlap:
            best_overlap = overlap

    return {
        "status": "differs",
        "registered_titles": registered_titles,
        "token_overlap": round(best_overlap, 4),
    }


def title_hash(normalized: str) -> str:
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:16]


def cache_key_for(paper: PaperInput) -> str | None:
    """Priority: arxiv > doi > title hash. None if no identifier."""
    if paper.arxiv_id:
        base, _ = normalize_arxiv_id(paper.arxiv_id)
        return f"arxiv:{base}"
    if paper.doi:
        return f"doi:{normalize_doi(paper.doi)}"
    if paper.title:
        return f"title:{title_hash(normalize_title(paper.title))}"
    return None


# ──────────────────────────────────────────────────────────────────────────
# Cache I/O
# ──────────────────────────────────────────────────────────────────────────

def resolve_cache_path(scope: str, cache_dir: str | None) -> Path | None:
    """Return cache file path, or None if caching disabled."""
    if cache_dir:
        return Path(cache_dir) / "verify_papers.json"
    if scope == "user":
        return Path.home() / ".aris-cache" / "verify_papers.json"
    if scope == "project":
        return Path(".aris/cache/verify_papers.json")
    return None


def load_cache(path: Path, ttl_days: int) -> dict[str, dict[str, Any]]:
    if not path or not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return {}
    now = time.time()
    cutoff = now - ttl_days * 86400
    return {k: v for k, v in raw.items() if v.get("ts", 0) >= cutoff}


def save_cache(path: Path, cache: dict[str, dict[str, Any]]) -> None:
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


# ──────────────────────────────────────────────────────────────────────────
# Retry helpers
# ──────────────────────────────────────────────────────────────────────────

def _curl_get(url: str, headers: dict, timeout: float) -> bytes | None:
    """Re-issue a GET through ``curl`` after urllib was answered HTTP 406.

    export.arxiv.org refuses urllib from some networks for minutes at a time
    while curl gets 200 on the same URL, so retrying urllib cannot recover.
    Returns the body, or None when curl is missing or the request fails.
    """
    curl = shutil.which("curl")
    if curl is None:
        return None
    cmd = [curl, "-sf", "--max-time", str(int(timeout))]
    for key, value in headers.items():
        cmd += ["-H", f"{key}: {value}"]
    proc = subprocess.run(cmd + [url], capture_output=True)
    return proc.stdout if proc.returncode == 0 else None


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 30) -> tuple[int, str | None]:
    """Return (status_code, body) or (status_code, None) on error. Status -1 = network error.

    An HTTP 406 is re-issued once through curl before it is reported.
    """
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 406:
            rescued = _curl_get(url, headers or {}, timeout)
            if rescued is not None:
                return 200, rescued.decode("utf-8", errors="replace")
        return e.code, None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return -1, None


def is_transient(status: int) -> bool:
    # export.arxiv.org returns 406 Not Acceptable intermittently: the same URL
    # alternates between 200 and 406 seconds apart, for IDs that exist and IDs
    # that do not alike (a missing ID is 200 + 0 results, never 406). Whatever
    # the cause, it is not a permanent client error — treating it as one marks a
    # whole batch of real papers "unverified", a false fabrication signal.
    return status == -1 or status in (406, 408, 429) or 500 <= status < 600


def is_refusal(status: int) -> bool:
    """The service declined to answer (bad or missing key, access denied).

    That says nothing about whether the paper exists, so it is never
    ``unverified`` — only ``verify_pending``.
    """
    return status in (401, 403)


def backoff(attempt: int) -> float:
    return min(2 ** attempt + random.uniform(0, 1), 30)


# ──────────────────────────────────────────────────────────────────────────
# Layer 1: arXiv batch verification
# ──────────────────────────────────────────────────────────────────────────

def _xml_localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _parse_arxiv_entries(body: str) -> dict[str, list[str]]:
    """Map normalized base arXiv ID -> cleaned entry titles from an Atom feed."""
    found: dict[str, list[str]] = {}
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        for entry in ARXIV_ENTRY_RE.findall(body):
            id_match = ARXIV_ID_RE.search(entry)
            if not id_match:
                continue
            base_id, _ = normalize_arxiv_id(id_match.group(1))
            titles = found.setdefault(base_id, [])
            title_match = ARXIV_TITLE_RE.search(entry)
            if title_match:
                cleaned = _clean_title(title_match.group(1))
                if cleaned and cleaned not in titles:
                    titles.append(cleaned)
        return found

    for elem in root:
        if _xml_localname(elem.tag) != "entry":
            continue
        raw_id = ""
        raw_title = ""
        for child in elem:
            name = _xml_localname(child.tag)
            if name == "id" and child.text and not raw_id:
                raw_id = child.text.strip()
            elif name == "title" and not raw_title:
                raw_title = "".join(child.itertext())
        id_match = ARXIV_ABS_URL_RE.match(raw_id)
        if not id_match:
            continue
        base_id, _ = normalize_arxiv_id(id_match.group(1))
        titles = found.setdefault(base_id, [])
        cleaned = _clean_title(raw_title) if raw_title else ""
        if cleaned and cleaned not in titles:
            titles.append(cleaned)
    return found


def verify_arxiv_batch(ids: list[str], batch_size: int = DEFAULT_BATCH_SIZE) -> dict[str, str]:
    """Return {arxiv_id: status} where status in {verified, unverified, verify_pending}."""
    return {
        orig: status
        for orig, (status, _) in _verify_arxiv_batch_with_metadata(ids, batch_size).items()
    }


def _verify_arxiv_batch_with_metadata(
    ids: list[str], batch_size: int = DEFAULT_BATCH_SIZE
) -> dict[str, tuple[str, list[str]]]:
    """Return {arxiv_id: (status, registered_titles)}."""
    if not ids:
        return {}
    result: dict[str, tuple[str, list[str]]] = {}
    for i in range(0, len(ids), batch_size):
        batch = ids[i : i + batch_size]
        result.update(_verify_arxiv_batch_with_retry_metadata(batch))
    return result


def _verify_arxiv_batch_with_retry(batch: list[str]) -> dict[str, str]:
    """3 retries with exponential backoff. On persistent failure split batch in half."""
    return {
        orig: status
        for orig, (status, _) in _verify_arxiv_batch_with_retry_metadata(batch).items()
    }


def _verify_arxiv_batch_with_retry_metadata(batch: list[str]) -> dict[str, tuple[str, list[str]]]:
    """3 retries with exponential backoff. On persistent failure split batch in half."""
    base_ids = [normalize_arxiv_id(x)[0] for x in batch]
    url = f"{ARXIV_API}?id_list={','.join(base_ids)}&max_results={len(base_ids)}"
    for attempt in range(3):
        status, body = http_get(url, headers={"User-Agent": _arxiv_user_agent()}, timeout=30)
        if status == 200 and body is not None:
            found = _parse_arxiv_entries(body)
            return {
                orig: ("verified", found[bid]) if (bid := normalize_arxiv_id(orig)[0]) in found else ("unverified", [])
                for orig in batch
            }
        if is_refusal(status):
            return {orig: ("verify_pending", []) for orig in batch}
        if not is_transient(status):
            # 4xx (non-transient) — likely malformed query; mark whole batch unverified
            return {orig: ("unverified", []) for orig in batch}
        time.sleep(backoff(attempt))
    if status == 406:
        # arXiv is refusing this client, not this batch: smaller batches get the
        # same answer, so splitting only multiplies the requests.
        return {orig: ("verify_pending", []) for orig in batch}
    # Persistent failure — split & retry
    if len(batch) > 1:
        mid = len(batch) // 2
        left = _verify_arxiv_batch_with_retry_metadata(batch[:mid])
        right = _verify_arxiv_batch_with_retry_metadata(batch[mid:])
        return {**left, **right}
    return {batch[0]: ("verify_pending", [])}


# ──────────────────────────────────────────────────────────────────────────
# Layer 2: CrossRef DOI verification
# ──────────────────────────────────────────────────────────────────────────

def _extract_crossref_titles(body: str | None) -> list[str] | None:
    """Extract registered titles from CrossRef JSON, or None if body is unparseable."""
    if not body:
        return None
    try:
        msg = json.loads(body).get("message")
    except (json.JSONDecodeError, AttributeError):
        return None
    if not isinstance(msg, dict):
        return None

    def _strings(val: Any) -> list[str]:
        if not isinstance(val, list):
            return []
        return [c for item in val if isinstance(item, str) and (c := _clean_title(item))]

    primary = _strings(msg.get("title"))
    subtitles = _strings(msg.get("subtitle"))
    originals = _strings(msg.get("original-title"))

    candidates: list[str] = []
    for item in primary:
        if item not in candidates:
            candidates.append(item)
    if len(primary) == len(subtitles):
        pairs = list(zip(primary, subtitles))
    elif len(primary) == 1:
        pairs = [(primary[0], sub) for sub in subtitles]
    elif len(subtitles) == 1:
        pairs = [(main_title, subtitles[0]) for main_title in primary]
    else:
        pairs = []
    for main_title, sub in pairs:
        combined = f"{main_title}: {sub}"
        if combined not in candidates:
            candidates.append(combined)
    for item in originals:
        if item not in candidates:
            candidates.append(item)
    return candidates


def verify_doi_with_metadata(doi: str, user_email: str) -> tuple[str, list[str] | None]:
    """Return (status, registered_titles_or_None) where status in {verified, unverified, verify_pending}."""
    encoded = urllib.parse.quote(normalize_doi(doi), safe="/")
    url = f"{CROSSREF_API}/{encoded}"
    headers = {"User-Agent": f"ARIS-verify-papers/1.0 (mailto:{user_email})"}
    for attempt in range(2):
        status, body = http_get(url, headers=headers, timeout=15)
        if status == 200:
            return "verified", _extract_crossref_titles(body)
        if status == 404:
            return "unverified", []
        if is_refusal(status):
            return "verify_pending", None
        if not is_transient(status):
            return "unverified", []
        time.sleep(backoff(attempt))
    return "verify_pending", None


def verify_doi(doi: str, user_email: str) -> str:
    """Return verified | unverified | verify_pending."""
    return verify_doi_with_metadata(doi, user_email)[0]


# ──────────────────────────────────────────────────────────────────────────
# Layer 3: Semantic Scholar fuzzy title match
# ──────────────────────────────────────────────────────────────────────────

def _s2_headers() -> dict[str, str]:
    """Send the API key when SEMANTIC_SCHOLAR_API_KEY is set; anonymous otherwise."""
    key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "").strip()
    return {"x-api-key": key} if key else {}


def _s2_throttle() -> None:
    """Keep successive S2 calls at least S2_MIN_INTERVAL_SEC apart."""
    global _s2_last_call
    wait = S2_MIN_INTERVAL_SEC - (time.monotonic() - _s2_last_call)
    if wait > 0:
        time.sleep(wait)
    _s2_last_call = time.monotonic()


def verify_title_s2(title: str, fuzzy_threshold: float) -> tuple[str, dict[str, str] | None]:
    """Return (status, identifiers_dict_or_None)."""
    normalized = normalize_title(title)
    if not normalized:
        return "unverified", None
    q = urllib.parse.quote(normalized[:200])
    url = f"{S2_API}?query={q}&limit=3&fields=title,year,externalIds"
    for attempt in range(S2_ATTEMPTS):
        _s2_throttle()
        status, body = http_get(url, headers=_s2_headers(), timeout=15)
        if status == 200 and body is not None:
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                return "verify_pending", None
            user_words = set(normalized.split())
            if not user_words:
                return "unverified", None
            for p in data.get("data", []):
                p_norm = normalize_title(p.get("title", ""))
                p_words = set(p_norm.split())
                if not p_words:
                    continue
                overlap = len(user_words & p_words) / max(len(user_words), len(p_words))
                if overlap >= fuzzy_threshold:
                    ext = p.get("externalIds", {}) or {}
                    return "verified", {
                        "s2_title": p.get("title", ""),
                        "arxiv_id": ext.get("ArXiv", ""),
                        "doi": ext.get("DOI", ""),
                    }
            return "unverified", None
        if is_refusal(status):
            return "verify_pending", None
        if status != 429 and not is_transient(status):
            return "unverified", None
        # 429 included: the 1 req/s ceiling is shared across every endpoint, so a
        # single nearby call earns one. Observed empirically: 429, then 200 on the
        # next try. Giving up on the first 429 turns "rate limited" into "cannot
        # tell" for a paper S2 knows, so retry within the attempt budget.
        if attempt < S2_ATTEMPTS - 1:
            time.sleep(max(backoff(attempt), S2_MIN_INTERVAL_SEC))
    return "verify_pending", None


# ──────────────────────────────────────────────────────────────────────────
# Orchestration
# ──────────────────────────────────────────────────────────────────────────

def _result_from_cache(
    p: PaperInput, cached: dict[str, Any], title_check: dict[str, Any] | None
) -> PaperResult:
    return PaperResult(
        id=p.id,
        status=cached["status"],
        method=cached.get("method"),
        confidence=cached.get("confidence"),
        reason=cached.get("reason"),
        identifiers=cached.get("identifiers", {}),
        title_check=title_check,
    )


def verify_papers(
    papers: list[PaperInput],
    *,
    arxiv_batch_size: int,
    fuzzy_threshold: float,
    user_email: str,
    cache: dict[str, dict[str, Any]] | None,
    check_title_consistency: bool = False,
) -> list[PaperResult]:
    """Run 3-layer verification. Mutates cache if provided."""
    now = time.time()

    # Cache lookup — short-circuit (indexed by input position so duplicate IDs stay isolated)
    results: list[PaperResult | None] = [None] * len(papers)
    legacy_fallback: dict[int, dict[str, Any]] = {}
    to_verify_arxiv: dict[str, list[tuple[int, PaperInput]]] = {}  # base arxiv_id -> [(idx, PaperInput)]
    to_verify_doi: list[tuple[int, PaperInput]] = []
    to_verify_title: list[tuple[int, PaperInput]] = []

    for idx, p in enumerate(papers):
        key = cache_key_for(p)
        cached = cache.get(key) if (cache is not None and key) else None
        needs_title_refresh = (
            check_title_consistency
            and cached is not None
            and cached.get("status") == "verified"
            and cached.get("method") in ("arxiv", "crossref")
            and "registered_titles" not in cached
        )
        # a cached verify_pending is a past outage, not an answer — ask again
        if cached is not None and cached.get("status") != "verify_pending" and not needs_title_refresh:
            title_check = None
            if check_title_consistency:
                title_check = evaluate_title_consistency(
                    p.title,
                    cached.get("registered_titles", []),
                    verified_by_id=cached.get("status") == "verified"
                    and cached.get("method") in ("arxiv", "crossref"),
                )
            results[idx] = _result_from_cache(p, cached, title_check)
            continue
        if needs_title_refresh and cached is not None:
            legacy_fallback[idx] = cached
        if p.arxiv_id:
            base, _ = normalize_arxiv_id(p.arxiv_id)
            to_verify_arxiv.setdefault(base, []).append((idx, p))
        elif p.doi:
            to_verify_doi.append((idx, p))
        elif p.title:
            to_verify_title.append((idx, p))
        else:
            results[idx] = PaperResult(
                id=p.id,
                status="error",
                reason="no_identifier_no_title",
                title_check=(
                    evaluate_title_consistency(None, [], verified_by_id=False)
                    if check_title_consistency
                    else None
                ),
            )

    # Layer 1: arXiv batch
    if to_verify_arxiv:
        arxiv_results = _verify_arxiv_batch_with_metadata(
            list(to_verify_arxiv.keys()), arxiv_batch_size
        )
        for base_id, batch_items in to_verify_arxiv.items():
            status, reg_titles = arxiv_results.get(base_id, ("verify_pending", []))
            had_legacy = False
            for idx, p in batch_items:
                if status == "verify_pending" and idx in legacy_fallback:
                    had_legacy = True
                    results[idx] = _result_from_cache(
                        p,
                        legacy_fallback[idx],
                        {"status": "unknown", "registered_titles": [], "reason": "metadata_refresh_pending"},
                    )
                    continue
                title_check = (
                    evaluate_title_consistency(
                        p.title, reg_titles, verified_by_id=(status == "verified")
                    )
                    if check_title_consistency
                    else None
                )
                results[idx] = PaperResult(
                    id=p.id,
                    status=status,
                    method="arxiv" if status == "verified" else None,
                    confidence="high" if status == "verified" else None,
                    reason=None if status == "verified" else f"arxiv_{status}",
                    identifiers={"arxiv_id": base_id},
                    title_check=title_check,
                )
            if cache is not None and not (status == "verify_pending" and had_legacy):
                cache[f"arxiv:{base_id}"] = {
                    "status": status,
                    "method": "arxiv" if status == "verified" else None,
                    "confidence": "high" if status == "verified" else None,
                    "reason": None if status == "verified" else f"arxiv_{status}",
                    "identifiers": {"arxiv_id": base_id},
                    "registered_titles": reg_titles,
                    "ts": now,
                }

    # Layer 2: CrossRef
    seen_dois: dict[str, tuple[str, list[str] | None]] = {}
    for idx, p in to_verify_doi:
        norm_doi = normalize_doi(p.doi or "")
        if norm_doi in seen_dois:
            status, reg_titles = seen_dois[norm_doi]
        else:
            status, reg_titles = verify_doi_with_metadata(p.doi or "", user_email)
            if status in ("verified", "unverified"):
                seen_dois[norm_doi] = (status, reg_titles)

        if status == "verify_pending" and idx in legacy_fallback:
            results[idx] = _result_from_cache(
                p,
                legacy_fallback[idx],
                {"status": "unknown", "registered_titles": [], "reason": "metadata_refresh_pending"},
            )
            continue

        result = PaperResult(
            id=p.id,
            status=status,
            method="crossref" if status == "verified" else None,
            confidence="high" if status == "verified" else None,
            reason=None if status == "verified" else f"crossref_{status}",
            identifiers={"doi": norm_doi},
        )
        # If unverified by CrossRef and we have a title, fall through to S2
        if status == "unverified" and p.title:
            s2_status, s2_ids = verify_title_s2(p.title, fuzzy_threshold)
            if s2_status == "verified":
                result = PaperResult(
                    id=p.id,
                    status="verified",
                    method="s2_fallback_from_doi",
                    confidence="medium",
                    identifiers={"doi": norm_doi, **(s2_ids or {})},
                )
            elif s2_status == "verify_pending":
                result.status = "verify_pending"
                result.reason = "crossref_unverified_s2_pending"
        if check_title_consistency:
            result.title_check = evaluate_title_consistency(
                p.title,
                reg_titles or [],
                verified_by_id=(result.status == "verified" and result.method == "crossref"),
            )
        results[idx] = result
        if cache is not None:
            entry: dict[str, Any] = {
                "status": result.status,
                "method": result.method,
                "confidence": result.confidence,
                "reason": result.reason,
                "identifiers": result.identifiers,
                "ts": now,
            }
            if result.method == "crossref" and reg_titles is not None:
                entry["registered_titles"] = reg_titles
            elif result.method != "crossref":
                entry["registered_titles"] = []
            cache[f"doi:{norm_doi}"] = entry

    # Layer 3: S2 title only
    for idx, p in to_verify_title:
        s2_status, s2_ids = verify_title_s2(p.title or "", fuzzy_threshold)
        result = PaperResult(
            id=p.id,
            status=s2_status,
            method="s2" if s2_status == "verified" else None,
            confidence="medium" if s2_status == "verified" else None,
            reason=None if s2_status == "verified" else f"s2_{s2_status}",
            identifiers=s2_ids or {},
            title_check=(
                evaluate_title_consistency(p.title, [], verified_by_id=False)
                if check_title_consistency
                else None
            ),
        )
        results[idx] = result
        if cache is not None:
            cache[f"title:{title_hash(normalize_title(p.title or ''))}"] = {
                "status": result.status,
                "method": result.method,
                "confidence": result.confidence,
                "reason": result.reason,
                "identifiers": result.identifiers,
                "ts": now,
            }

    return [r for r in results if r is not None]


# ──────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────

def parse_input(args: argparse.Namespace) -> list[PaperInput]:
    if args.input:
        if args.input == "-":
            raw = sys.stdin.read()
        else:
            raw = Path(args.input).read_text(encoding="utf-8")
        data = json.loads(raw)
        return [PaperInput(**d) for d in data]
    if args.arxiv_ids:
        ids = [x.strip() for x in args.arxiv_ids.split(",") if x.strip()]
        return [PaperInput(id=f"arxiv-{i}", arxiv_id=x) for i, x in enumerate(ids)]
    if args.titles_file:
        path = sys.stdin if args.titles_file == "-" else open(args.titles_file, encoding="utf-8")
        try:
            titles = [line.strip() for line in path if line.strip()]
        finally:
            if path is not sys.stdin:
                path.close()
        return [PaperInput(id=f"title-{i}", title=t) for i, t in enumerate(titles)]
    raise SystemExit("error: provide --input, --arxiv-ids, or --titles-file")


def compute_verdict(results: list[PaperResult], threshold: float) -> tuple[str, dict[str, Any]]:
    terminal = [r for r in results if r.status in ("verified", "unverified")]
    pending = [r for r in results if r.status == "verify_pending"]
    errors = [r for r in results if r.status == "error"]
    unverified = [r for r in results if r.status == "unverified"]

    h_rate = (len(unverified) / len(terminal)) if terminal else 0.0
    p_rate = (len(pending) / len(results)) if results else 0.0

    warnings: list[str] = []
    if h_rate > threshold:
        warnings.append("high_hallucination_rate")
    if pending:
        warnings.append("transient_failures_present")
    if errors:
        warnings.append("malformed_inputs_present")
    if any(r.title_check and r.title_check.get("status") == "differs" for r in results):
        warnings.append("title_mismatch_present")

    if not results:
        verdict = "BLOCKED"
    elif errors and not terminal and not pending:
        verdict = "ERROR"
    elif warnings:
        verdict = "WARN"
    else:
        verdict = "PASS"

    return verdict, {
        "hallucination_rate": round(h_rate, 4),
        "pending_rate": round(p_rate, 4),
        "warnings": warnings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", help="Path to papers.json, or - for stdin")
    ap.add_argument("--output", help="Path to verified.json, or - for stdout (default)")
    ap.add_argument("--arxiv-ids", help="Convenience: comma-separated arXiv IDs")
    ap.add_argument("--titles-file", help="Convenience: file with one title per line, or -")
    ap.add_argument("--arxiv-batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    ap.add_argument("--s2-fuzzy-threshold", type=float, default=DEFAULT_FUZZY_THRESHOLD)
    ap.add_argument("--cache-scope", choices=["project", "user", "none"], default="project")
    ap.add_argument("--cache-dir", help="Explicit cache directory (overrides --cache-scope)")
    ap.add_argument("--cache-ttl-days", type=int, default=DEFAULT_CACHE_TTL_DAYS)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument(
        "--hallucination-warn-threshold",
        type=float,
        default=DEFAULT_HALLUCINATION_WARN_THRESHOLD,
    )
    ap.add_argument(
        "--check-title-consistency",
        action="store_true",
        help="Compare input titles against arXiv/CrossRef registered titles",
    )
    args = ap.parse_args()

    try:
        papers = parse_input(args)
    except Exception as e:
        out = {
            "verdict": "BLOCKED",
            "hallucination_rate": 0.0,
            "pending_rate": 0.0,
            "warnings": ["input_unreadable"],
            "papers": [],
            "error": str(e),
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 2

    user_email = os.environ.get("ARIS_VERIFY_EMAIL", "aris-research@anonymous.local").strip()

    cache: dict[str, dict[str, Any]] | None = None
    cache_path: Path | None = None
    if not args.no_cache and args.cache_scope != "none":
        cache_path = resolve_cache_path(args.cache_scope, args.cache_dir)
        if cache_path:
            cache = load_cache(cache_path, args.cache_ttl_days)

    results = verify_papers(
        papers,
        arxiv_batch_size=args.arxiv_batch_size,
        fuzzy_threshold=args.s2_fuzzy_threshold,
        user_email=user_email,
        cache=cache,
        check_title_consistency=args.check_title_consistency,
    )

    if cache is not None and cache_path:
        save_cache(cache_path, cache)

    verdict, metrics = compute_verdict(results, args.hallucination_warn_threshold)
    serialized = []
    for r in results:
        item = asdict(r)
        if item["title_check"] is None:
            del item["title_check"]
        serialized.append(item)
    output = {
        "verdict": verdict,
        **metrics,
        "papers": serialized,
    }

    payload = json.dumps(output, indent=2, ensure_ascii=False)
    if args.output and args.output != "-":
        Path(args.output).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
