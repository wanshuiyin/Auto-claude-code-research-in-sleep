#!/usr/bin/env python3
"""Manuscript-aware citation-graph and literature snowballing scanner."""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

OPENALEX_API = "https://api.openalex.org"
CROSSREF_API = "https://api.crossref.org"
ARXIV_API = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 30) -> tuple[int, str | None]:
    request = urllib.request.Request(url, headers=headers or {"User-Agent": "aris-scoop-scan/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return -1, None


def normalize_doi(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip().lower()
    value = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", value)
    value = re.sub(r"^doi:\s*", "", value)
    value = value.rstrip(" .;,)")
    return value or None


def _clean_arxiv_id(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    value = re.sub(r"^https?://arxiv\.org/(?:abs|pdf)/", "", value, flags=re.I)
    value = re.sub(r"^arxiv:\s*", "", value, flags=re.I)
    value = re.sub(r"\.pdf$", "", value, flags=re.I)
    return value or None


def normalize_arxiv_id(value: str | None) -> str | None:
    value = _clean_arxiv_id(value)
    return re.sub(r"v\d+$", "", value, flags=re.I) if value else None


def normalize_title(value: str | None) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)).strip()


def _read_value(body: str, start: int) -> tuple[str, int]:
    while start < len(body) and body[start].isspace():
        start += 1
    if start >= len(body):
        return "", start
    if body[start] == "{":
        depth, index = 1, start + 1
        while index < len(body) and depth:
            if body[index] == "{":
                depth += 1
            elif body[index] == "}":
                depth -= 1
            index += 1
        return body[start + 1 : index - 1].strip(), index
    if body[start] == '"':
        index = start + 1
        while index < len(body) and body[index] != '"':
            index += 1
        return body[start + 1 : index].strip(), min(index + 1, len(body))
    index = start
    while index < len(body) and body[index] not in ",\n":
        index += 1
    return body[start:index].strip(), index


def parse_bib(text: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    cursor = 0
    while True:
        match = re.search(r"@\w+\s*[{(]", text[cursor:], re.I)
        if not match:
            break
        opening = cursor + match.end() - 1
        close = "}" if text[opening] == "{" else ")"
        depth, index = 1, opening + 1
        while index < len(text) and depth:
            if text[index] == text[opening]:
                depth += 1
            elif text[index] == close:
                depth -= 1
            index += 1
        block = text[opening + 1 : index - 1]
        comma = block.find(",")
        if comma < 0:
            cursor = index
            continue
        key = block[:comma].strip()
        fields: dict[str, str] = {}
        position = comma + 1
        while position < len(block):
            field = re.search(r"([A-Za-z][\w-]*)\s*=", block[position:])
            if not field:
                break
            name_start = position + field.start(1)
            value_start = position + field.end()
            value, next_position = _read_value(block, value_start)
            fields[block[name_start : position + field.end(1)].lower()] = value
            position = next_position
        entry = {
            "key": key,
            "doi": normalize_doi(fields.get("doi")),
            "arxiv_id": fields.get("arxiv_id") or fields.get("eprint"),
            "title": fields.get("title", "").strip(),
            "year": fields.get("year", "").strip(),
        }
        entries.append(entry)
        cursor = index
    return entries


def split_seeds(entries: list[dict[str, Any]], config: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    method_keys = set(config.get("method_seeds", []))
    excluded = set(config.get("exclude_seed_keys", []))
    by_key = {entry["key"]: entry for entry in entries}
    methods = [by_key[key] for key in config.get("method_seeds", []) if key in by_key and key not in excluded]
    if "domain_seeds" in config:
        domains = [by_key[key] for key in config.get("domain_seeds", []) if key in by_key and key not in excluded]
    else:
        domains = [
            entry for entry in entries
            if entry["key"] not in method_keys | excluded and (entry.get("doi") or entry.get("arxiv_id"))
        ]
    return domains, methods


def reconstruct_abstract(inverted: dict[str, list[int]] | None) -> str | None:
    if not inverted:
        return None
    words = [(position, word) for word, positions in inverted.items() for position in positions]
    return " ".join(word for _, word in sorted(words, key=lambda pair: pair[0]))


def _date_from_crossref(item: dict[str, Any]) -> str | None:
    for field in ("published", "published-print", "published-online", "issued", "created"):
        parts = (item.get(field) or {}).get("date-parts") or []
        if parts and parts[0]:
            return "-".join(f"{value:02d}" for value in parts[0])
    return None


def from_openalex(work: dict[str, Any], channel: str) -> dict[str, Any]:
    ids = work.get("ids") or {}
    return {
        "title": work.get("display_name") or work.get("title") or "",
        "doi": normalize_doi(work.get("doi")),
        "arxiv_id": normalize_arxiv_id(work.get("arxiv_id") or ids.get("arxiv")),
        "abstract": reconstruct_abstract(work.get("abstract_inverted_index")),
        "first_public_date": work.get("publication_date") or (str(work["publication_year"]) if work.get("publication_year") else None),
        "openalex_id": (work.get("id") or "").rstrip("/").split("/")[-1] or None,
        "source_channel": channel,
        "cited_by_count": work.get("cited_by_count", 0),
    }


def parse_crossref(text: str) -> list[dict[str, Any]]:
    message = json.loads(text).get("message", {})
    items = message.get("items", []) if isinstance(message, dict) else []
    result = []
    for item in items:
        abstract = item.get("abstract")
        result.append({
            "title": (item.get("title") or [""])[0],
            "doi": normalize_doi(item.get("DOI")),
            "arxiv_id": None,
            "abstract": re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", abstract or ""))).strip() or None,
            "first_public_date": _date_from_crossref(item),
            "source_channel": "crossref_search",
            "cited_by_count": item.get("is-referenced-by-count", 0),
        })
    return result


def parse_arxiv(text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(text)
    result = []
    for entry in root.findall(f"{ATOM}entry"):
        raw_id = (entry.findtext(f"{ATOM}id") or "").strip()
        published = (entry.findtext(f"{ATOM}published") or "").strip()
        result.append({
            "title": re.sub(r"\s+", " ", (entry.findtext(f"{ATOM}title") or "").strip()),
            "doi": None,
            "arxiv_id": _clean_arxiv_id(raw_id),
            "abstract": re.sub(r"\s+", " ", (entry.findtext(f"{ATOM}summary") or "").strip()) or None,
            "first_public_date": published[:10] or None,
            "source_channel": "arxiv_search",
        })
    return result


def _url(base: str, params: dict[str, Any]) -> str:
    return base + "?" + urllib.parse.urlencode(params, doseq=True, safe=":")


def _payload(http_get_fn: Callable[..., tuple[int, str | None]], url: str) -> Any:
    status, body = http_get_fn(url, headers={"Accept": "application/json"}, timeout=30)
    if status != 200 or body is None:
        raise RuntimeError(f"HTTP status {status}")
    return json.loads(body)


def discover_openalex_snowball(seeds: list[dict[str, Any]], http_get_fn: Callable[..., tuple[int, str | None]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for seed in seeds:
        doi = seed.get("doi")
        arxiv_id = normalize_arxiv_id(seed.get("arxiv_id"))
        if doi:
            lookup_doi = doi
        elif arxiv_id:
            lookup_doi = f"10.48550/arXiv.{arxiv_id}"
        else:
            continue
        seed_work = _payload(http_get_fn, f"{OPENALEX_API}/works/doi:{urllib.parse.quote(lookup_doi, safe='/')}")
        seed_id = (seed_work.get("id") or "").rstrip("/").split("/")[-1]
        if not seed_id:
            continue
        forward = _payload(http_get_fn, _url(f"{OPENALEX_API}/works", {"filter": f"cites:{seed_id}", "per-page": 50}))
        for item in forward.get("results", []):
            candidates.append(from_openalex(item, "openalex_forward"))
        for reference in seed_work.get("referenced_works", []):
            reference_id = str(reference).rstrip("/").split("/")[-1]
            if reference_id:
                candidates.append(from_openalex(_payload(http_get_fn, f"{OPENALEX_API}/works/{reference_id}"), "openalex_backward"))
    return candidates


def discover_search_channel(
    channel: str,
    queries: list[str],
    http_get_fn: Callable[..., tuple[int, str | None]],
    limit: int = 25,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for query in queries:
        if channel == "openalex_search":
            payload = _payload(http_get_fn, _url(f"{OPENALEX_API}/works", {"search": query, "per-page": limit}))
            candidates.extend(from_openalex(item, channel) for item in payload.get("results", []))
        elif channel == "crossref_search":
            status, body = http_get_fn(
                _url(f"{CROSSREF_API}/works", {"query.bibliographic": query, "rows": limit}),
                headers={"Accept": "application/json"},
                timeout=30,
            )
            if status != 200 or body is None:
                raise RuntimeError(f"HTTP status {status}")
            candidates.extend(parse_crossref(body))
        elif channel == "arxiv_search":
            status, body = http_get_fn(
                _url(ARXIV_API, {"search_query": f"all:{query}", "start": 0, "max_results": limit}),
                headers={"Accept": "application/atom+xml"},
                timeout=30,
            )
            if status != 200 or body is None:
                raise RuntimeError(f"HTTP status {status}")
            candidates.extend(parse_arxiv(body))
        else:
            raise ValueError(f"unknown discovery channel: {channel}")
    return candidates


def discover_searches(
    queries: list[str],
    http_get_fn: Callable[..., tuple[int, str | None]],
    limit: int = 25,
) -> dict[str, list[dict[str, Any]]]:
    return {
        channel: discover_search_channel(channel, queries, http_get_fn, limit)
        for channel in ("openalex_search", "crossref_search", "arxiv_search")
    }


def _identities(item: dict[str, Any]) -> set[tuple[str, str]]:
    identities: set[tuple[str, str]] = set()
    if item.get("doi"):
        identities.add(("doi", normalize_doi(item["doi"]) or ""))
    if item.get("arxiv_id"):
        identities.add(("arxiv", normalize_arxiv_id(item["arxiv_id"]) or ""))
    title = normalize_title(item.get("title"))
    if title:
        identities.add(("title", title))
    return identities


def _channels_of(item: dict[str, Any]) -> set[str]:
    existing = item.get("source_channels")
    channels = {str(ch) for ch in existing if ch} if isinstance(existing, list) else set()
    if item.get("source_channel"):
        channels.add(str(item["source_channel"]))
    return channels or {"unknown"}


def merge_candidates(candidates: list[dict[str, Any]], bib_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    excluded = set().union(*(_identities(entry) for entry in bib_entries)) if bib_entries else set()
    groups: list[dict[str, Any]] = []
    for raw in candidates:
        item = dict(raw)
        item["doi"] = normalize_doi(item.get("doi"))
        item["arxiv_id"] = normalize_arxiv_id(item.get("arxiv_id"))
        if not _identities(item) or _identities(item) & excluded:
            continue
        item_channels = _channels_of(item)
        item.pop("source_channel", None)
        matches = [group for group in groups if _identities(group) & _identities(item)]
        if not matches:
            item["source_channels"] = sorted(item_channels)
            groups.append(item)
            continue
        group = matches[0]
        for other in matches[1:]:
            group["source_channels"] = sorted(set(group.get("source_channels", [])) | set(other.get("source_channels", [])))
            for key, value in other.items():
                if not group.get(key) and value:
                    group[key] = value
            groups.remove(other)
        old_date, new_date = group.get("first_public_date"), item.get("first_public_date")
        earlier = item if (new_date and (not old_date or new_date < old_date)) else group
        for key, value in item.items():
            if key == "source_channels":
                continue
            if not group.get(key) and value:
                group[key] = value
        if old_date and new_date:
            group["first_public_date"] = min(old_date, new_date)
        elif new_date:
            group["first_public_date"] = new_date
        if earlier.get("abstract"):
            group["abstract"] = earlier["abstract"]
        group["source_channels"] = sorted(set(group.get("source_channels", [])) | item_channels)
    return sorted(groups, key=lambda item: (normalize_title(item.get("title")), item.get("doi") or "", item.get("arxiv_id") or ""))


def _term_match(text: str, term: str) -> bool:
    term = term.strip().lower()
    if not term:
        return False
    prefix = term.endswith("*")
    term = term.rstrip("*")
    suffix = r"[\w-]*" if prefix else r"(?=\W|$)"
    pattern = rf"(?<!\w){re.escape(term)}{suffix}"
    return re.search(pattern, text.lower()) is not None


def score_candidates(candidates: list[dict[str, Any]], config: dict[str, Any]) -> list[dict[str, Any]]:
    scoring = config.get("scoring", {}) if isinstance(config.get("scoring"), dict) else {}
    core_terms = scoring.get("core_terms", config.get("core_terms", []))
    red_terms = scoring.get("red_flag_terms", config.get("red_flag_terms", []))
    exclude_terms = scoring.get("exclude_terms", config.get("exclude_terms", []))
    anchor_terms = scoring.get("domain_anchor_terms", config.get("domain_anchor_terms", config.get("domain_anchors", [])))
    thresholds = scoring.get("tier_thresholds", config.get("tier_thresholds", {}))
    a_threshold, b_threshold = int(thresholds.get("A", 5)), int(thresholds.get("B", 2))
    scored = []
    for raw in candidates:
        item = dict(raw)
        text = f"{item.get('title', '')} {item.get('abstract') or ''}"
        core_count = sum(_term_match(text, term) for term in core_terms)
        red_count = sum(_term_match(text, term) for term in red_terms)
        exclude_count = sum(_term_match(text, term) for term in exclude_terms)
        anchor_count = sum(_term_match(text, term) for term in anchor_terms)
        score = 2 * core_count + 3 * red_count + anchor_count - 4 * exclude_count
        tier = "A" if score >= a_threshold and not exclude_count else "B" if score >= b_threshold and not exclude_count else "C"
        item.update({
            "score": score,
            "tier": tier,
            "score_breakdown": {"core_term_count": core_count, "red_flag_count": red_count, "exclude_count": exclude_count, "domain_anchor_count": anchor_count},
            "domain_anchor_count": anchor_count,
            "needs_fulltext_check": not bool(item.get("abstract")),
        })
        item.setdefault("source_channels", [item.pop("source_channel", "manual")])
        item["source_channels"] = sorted(set(item["source_channels"]))
        if not item.get("id"):
            if item.get("doi"):
                item["id"] = f"doi:{item['doi']}"
            elif item.get("arxiv_id"):
                item["id"] = f"arxiv:{item['arxiv_id']}"
            else:
                item["id"] = f"title:{normalize_title(item.get('title'))}"
        item.setdefault("verification", "not_requested")
        scored.append(item)
    return sorted(scored, key=lambda item: ("ABC".index(item.get("tier", "C")), -item.get("score", 0), normalize_title(item.get("title")), item.get("id", "")))


def verify_candidates(candidates: list[dict[str, Any]], verify_script: Path | None) -> list[dict[str, Any]]:
    result = [dict(item) for item in candidates]
    if verify_script is None:
        return result
    if not verify_script.is_file():
        for item in result:
            item["verification"], item["verify_reason"] = "unverified", f"verify script missing: {verify_script}"
        return result
    with tempfile.TemporaryDirectory(prefix="scoop-verify-") as temp:
        input_path, output_path = Path(temp) / "input.json", Path(temp) / "output.json"
        payload = [{"id": item["id"], "doi": item.get("doi"), "arxiv_id": item.get("arxiv_id"), "title": item.get("title")} for item in result]
        input_path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(verify_script), "--input", str(input_path), "--output", str(output_path)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            reason = f"verify script failed with exit code {proc.returncode}"
            for item in result:
                item["verification"], item["verify_reason"] = "unverified", reason
            return result
        try:
            verified = json.loads(output_path.read_text(encoding="utf-8"))
            records = {record.get("id"): record for record in verified.get("papers", [])}
        except (OSError, ValueError, AttributeError):
            records = {}
        for item in result:
            record = records.get(item["id"], {})
            status = record.get("status", "unverified")
            if status not in {"verified", "unverified", "verify_pending"}:
                item["verification"] = "unverified"
                item["verify_reason"] = f"verifier returned unsupported status: {status}"
            else:
                item["verification"] = status
            if record.get("method"):
                item["verification_method"] = record["method"]
            if record.get("reason"):
                item["verify_reason"] = record["reason"]
    return result


def _verification_summary(candidates: list[dict[str, Any]]) -> dict[str, int]:
    return {status: sum(item.get("verification") == status for item in candidates) for status in ("verified", "unverified", "verify_pending", "not_requested")}


def render_markdown(report: dict[str, Any]) -> str:
    candidates = report.get("candidates", [])
    lines = ["# Scoop and Citation-Graph Report", "", "## Summary", "", f"Candidates: **{len(candidates)}**", "", "| Tier | Count |", "| --- | ---: |"]
    for tier in "ABC":
        lines.append(f"| {tier} | {sum(item.get('tier') == tier for item in candidates)} |")
    lines += ["", "## Channel telemetry", "", "| Channel | Status |", "| --- | --- |"]
    lines += [f"| {name} | {status} |" for name, status in sorted(report.get("channel_statuses", {}).items())]
    lines += ["", "## Verification summary", "", "| Status | Count |", "| --- | ---: |"]
    lines += [f"| {name} | {count} |" for name, count in sorted(report.get("verification_summary", {}).items())]
    for tier in "ABC":
        lines += ["", f"## Tier {tier}", "", "| Title | Date | Score | Verification |", "| --- | --- | ---: | --- |"]
        rows = [item for item in candidates if item.get("tier") == tier]
        lines += [f"| {item.get('title', '').replace('|', '\\|')} | {item.get('first_public_date', '') or ''} | {item.get('score', 0)} | {item.get('verification', 'not_requested')} |" for item in rows]
    unverified = [item for item in candidates if item.get("verification") in {"unverified", "verify_pending"}]
    lines += ["", "## Unverified candidates", ""]
    lines += [f"- {item.get('title', '')} — {item.get('verify_reason', 'verification did not confirm the record')}" for item in unverified] or ["- None"]
    fulltext = [item for item in candidates if item.get("needs_fulltext_check")]
    lines += ["", "## Needs full-text check", ""]
    lines += [f"- {item.get('title', '')}" for item in fulltext] or ["- None"]
    return "\n".join(lines) + "\n"


def _date_in_window(date: str | None, since_date: str | None, cutoff_date: str | None) -> bool:
    if not date:
        return False
    if since_date and date[: len(since_date)] < since_date[: len(date)]:
        return False
    if cutoff_date and date[: len(cutoff_date)] > cutoff_date[: len(date)]:
        return False
    return True


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_report(report: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SCOOP_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SCOOP_REPORT.md").write_text(render_markdown(report), encoding="utf-8")


def run_scan(bib_path: Path, config_path: Path, out_dir: Path, *, since_date: str | None = None, cutoff_date: str | None = None, verify_script: Path | None = None, extra_candidates: Path | None = None, render_only: bool = False, http_get_fn: Callable[..., tuple[int, str | None]] = http_get) -> tuple[dict[str, Any], int]:
    bib_entries = parse_bib(bib_path.read_text(encoding="utf-8"))
    config = _load_json(config_path)
    if render_only:
        report = _load_json(out_dir / "SCOOP_REPORT.json")
        candidates = list(report.get("candidates", []))
        if extra_candidates:
            supplied = _load_json(extra_candidates)
            candidates.extend(supplied.get("candidates", supplied if isinstance(supplied, list) else []))
        merged = merge_candidates(candidates, bib_entries)
        candidates = score_candidates(merged, config)
        report["candidates"] = verify_candidates(candidates, verify_script)
        report["verification_summary"] = _verification_summary(report["candidates"])
        _write_report(report, out_dir)
        return report, 0
    domains, _ = split_seeds(bib_entries, config)
    statuses: dict[str, str] = {}
    discovered: list[dict[str, Any]] = []
    if domains and any(entry.get("doi") or entry.get("arxiv_id") for entry in domains):
        try:
            discovered.extend(discover_openalex_snowball(domains, http_get_fn))
            statuses["openalex_snowball"] = "ok"
        except (RuntimeError, ValueError, ET.ParseError, KeyError) as exc:
            statuses["openalex_snowball"] = "failed"
    else:
        statuses["openalex_snowball"] = "skipped"
    queries = [str(query) for query in config.get("queries", []) if str(query).strip()]
    if queries:
        limit = int(config.get("per_channel_limit", 25))
        for channel in ("openalex_search", "crossref_search", "arxiv_search"):
            try:
                discovered.extend(discover_search_channel(channel, queries, http_get_fn, limit))
                statuses[channel] = "ok"
            except (RuntimeError, ValueError, ET.ParseError, KeyError):
                statuses[channel] = "failed"
    else:
        statuses.update({channel: "skipped" for channel in ("openalex_search", "crossref_search", "arxiv_search")})
    merged = merge_candidates(discovered, bib_entries)
    if since_date or cutoff_date:
        merged = [item for item in merged if _date_in_window(item.get("first_public_date"), since_date, cutoff_date)]
    candidates = verify_candidates(score_candidates(merged, config), verify_script)
    report = {"version": 1, "channel_statuses": statuses, "candidates": candidates, "verification_summary": _verification_summary(candidates)}
    _write_report(report, out_dir)
    enabled = [status for status in statuses.values() if status != "skipped"]
    return report, 2 if enabled and all(status == "failed" for status in enabled) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bib", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--since-date")
    parser.add_argument("--cutoff-date")
    parser.add_argument("--verify-script", type=Path)
    parser.add_argument("--extra-candidates", type=Path)
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args(argv)
    _, code = run_scan(
        bib_path=args.bib,
        config_path=args.config,
        out_dir=args.out_dir,
        since_date=args.since_date,
        cutoff_date=args.cutoff_date,
        verify_script=args.verify_script,
        extra_candidates=args.extra_candidates,
        render_only=args.render_only,
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
