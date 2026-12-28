#!/usr/bin/env python3
"""Build offline citation evidence packets from explicitly listed local sources."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path


DOI_URL = r"https?://(?:dx\.)?doi\.org/"
DOI_PREFIX = rf"(?:doi\s*:\s*(?:{DOI_URL})?|{DOI_URL})"
DOI_VALUE = r"10\.\d{4,9}/[^\s<>\"]+"
DOI_FIELD = re.compile(
    rf"(?:(?P<opening>\(\s*)|(?<!\w)){DOI_PREFIX}(?P<doi>{DOI_VALUE})", re.IGNORECASE,
)
_NUMBER = r"(?:\d+(?:\.\d+)*|[IVXLCDM]+|[Ⅰ-ⅻ]+)"
BODY_HEADING = re.compile(
    r"^(?:#+\s*)?[*_]{0,3}【?"
    r"(?:(?:\(?\s*" + _NUMBER + r"\s*(?:[.)、．]\s*\)?\s*|\s+))"
    r"|(?:[（(][一二三四五六七八九十百\d]+[)）]\s*)"
    r"|(?:第[一二三四五六七八九十百\d]+(?:部分|[章节点])\s*)"
    r"|(?:[一二三四五六七八九十百]+[、.．]\s*))?"
    r"(?:abstract\b|(?:introduction|引言|前言|摘要|references|参考文献|bibliography)"
    r"(?:[*_]*\s*[:：.。—–]|[*_]*】?(?:\s+#+)?\s*$))",
    re.IGNORECASE,
)


def normalized_title(title: str) -> str:
    normalized = unicodedata.normalize("NFKC", title).casefold()
    characters = (c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
                  for c in normalized)
    return " ".join("".join(characters).split())


def front_matter(text: str, title: str) -> list[str]:
    lines = []
    for line in text.splitlines()[:40]:
        line = line.strip().lstrip("\ufeff")
        if BODY_HEADING.match(line) and normalized_title(line) != title:
            break
        if line:
            lines.append(line)
    return lines


def front_matter_dois(lines: list[str]) -> list[str]:
    identifiers = set()
    for line in lines:
        for match in DOI_FIELD.finditer(line):
            doi = match["doi"].casefold()
            if match["opening"] and doi.endswith(")") and doi.count(")") > doi.count("("):
                doi = doi[:-1]
            identifiers.add(doi)
    return sorted(identifiers)


def extract_text(data: bytes, suffix: str) -> str:
    if suffix in {".txt", ".md"}:
        return data.decode("utf-8-sig")
    if suffix != ".pdf":
        raise ValueError("unsupported source format")

    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as exc:
        raise ValueError("PDF extraction requires the optional pypdf package") from exc
    try:
        pages = PdfReader(io.BytesIO(data)).pages
        return pages[0].extract_text() if len(pages) else ""
    except (PyPdfError, ValueError, KeyError) as exc:
        raise ValueError("PDF first page could not be read") from exc


def inspect_source(root: Path, source: str, doi: str, title: str) -> dict:
    relative = Path(source)
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root):
        raise ValueError("source paths must be relative and within the paper directory")
    result = {"path": path.relative_to(root).as_posix()}
    if not path.exists():
        return {**result, "status": "missing"}
    if not path.is_file():
        return {**result, "status": "unreadable", "reason": "source is not a file"}
    try:
        data = path.read_bytes()
    except OSError:
        return {**result, "status": "unreadable", "reason": "source could not be read"}

    result["sha256"] = hashlib.sha256(data).hexdigest()
    if not (doi or title):
        return {**result, "status": "unreadable", "reason": "no usable DOI or title in the bibliography"}
    try:
        lines = front_matter(extract_text(data, path.suffix.lower()), title)
    except UnicodeDecodeError:
        return {**result, "status": "unreadable", "reason": "source is not UTF-8 text"}
    except ValueError as exc:
        return {**result, "status": "unreadable", "reason": str(exc)}
    if not lines:
        return {**result, "status": "unreadable", "reason": "no readable front matter"}

    observed = front_matter_dois(lines)
    if doi and observed:
        result["observed_dois"] = observed
        if doi not in observed:
            return {**result, "status": "mismatch", "reason": "front-matter DOI differs"}
        if len(observed) > 1:
            return {**result, "status": "ambiguous", "reason": "multiple front-matter DOIs"}
        return {**result, "status": "confirmed", "matched_by": "doi"}

    titles = [normalized_title(line) for line in lines]
    title_windows = (titles[i:i + width] for i in range(len(titles)) for width in (1, 2, 3))
    if title and any(title == " ".join(window) for window in title_windows):
        return {**result, "status": "confirmed", "matched_by": "title"}
    return {**result, "status": "mismatch", "reason": "front matter did not confirm identity"}


def build_report(root: Path, manifest: list) -> dict:
    if not isinstance(manifest, list):
        raise ValueError("the source manifest must be a JSON array")
    entries = []
    seen = set()
    for row in manifest:
        if not isinstance(row, dict) or not isinstance(row.get("key"), str) or not row["key"].strip():
            raise ValueError("each citation requires a nonempty key")
        key = row["key"]
        if key in seen:
            raise ValueError(f"duplicate citation key: {key}")
        seen.add(key)

        doi, title = row.get("doi"), row.get("title")
        doi = "" if doi is None else doi
        title = "" if title is None else title
        if not isinstance(doi, str) or not isinstance(title, str):
            raise ValueError(f"{key}: DOI and title must be strings")
        doi = re.sub(rf"^{DOI_PREFIX}", "", doi.strip(), flags=re.IGNORECASE).casefold()
        title = normalized_title(title)
        sources, contexts = row.get("sources", []), row.get("contexts", [])
        if not isinstance(sources, list) or not all(isinstance(p, str) and p for p in sources):
            raise ValueError(f"{key}: sources must be an array of paths")
        if not isinstance(contexts, list):
            raise ValueError(f"{key}: contexts must be an array")

        entry = {"key": key, "contexts": contexts}
        if doi and not re.fullmatch(DOI_VALUE, doi):
            doi = ""
            entry["input_warning"] = "expected DOI is malformed"
        candidates = [inspect_source(root, p, doi, title) for p in sources]
        matches = {}
        for item in candidates:
            if item["status"] == "confirmed":
                matches.setdefault(item["sha256"], item["path"])
        if not (doi or title):
            status = "unreadable"
            entry["reason"] = "no usable DOI or title in the bibliography"
        elif len(matches) == 1:
            status = "confirmed"
        elif len(matches) > 1:
            status = "ambiguous"
        else:
            observed_statuses = {item["status"] for item in candidates}
            status = next((s for s in ("ambiguous", "mismatch", "unreadable")
                           if s in observed_statuses), "missing")
        entries.append({**entry, "status": status,
                        "source": next(iter(matches.values())) if status == "confirmed" else None,
                        "candidates": candidates})
    return {"version": 1, "citations": entries,
            "summary": dict(Counter(entry["status"] for entry in entries))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper_root", type=Path, help="root for all source paths")
    parser.add_argument("manifest", type=Path, help="JSON manifest of citations and candidate sources")
    args = parser.parse_args()
    try:
        root = args.paper_root.resolve()
        if not root.is_dir():
            raise ValueError("paper_root must be a directory")
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        report = build_report(root, manifest)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
