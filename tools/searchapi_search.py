#!/usr/bin/env python3
"""Search Google through SearchApi and print the organic results as JSON.

Python standard library only. Set SEARCHAPI_API_KEY.

Google answers many results with an opaque ``google.com/goto`` redirect
instead of the publisher URL. Those rows are sent in one batch to SearchApi's
Google Resolve API, which can take 5 to 60 seconds; ``--no-resolve`` skips
it. A row that stays unresolved keeps the redirect, is marked
``url_is_redirect: true`` and carries the publisher host in ``domain``.

Examples
--------
python3 tools/searchapi_search.py search --max 5 -- 'KV cache compression long context'
python3 tools/searchapi_search.py search --time year --site arxiv.org -- 'speculative decoding'
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import sys
import time as clock
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

ENDPOINT = "https://www.searchapi.io/api/v1/search"
KEY_URL = "https://www.searchapi.io/"
USER_AGENT = "aris-searchapi-search/1.0"
NO_RESULTS = "Google didn't return any results."
TIME_PERIODS = {
    "hour": "last_hour",
    "day": "last_day",
    "week": "last_week",
    "month": "last_month",
    "year": "last_year",
}


class SearchApiError(RuntimeError):
    """A failed request, with a message that never contains the key."""


def result_limit(value: str) -> int:
    limit = int(value)
    if not 1 <= limit <= 10:
        raise argparse.ArgumentTypeError("expected a result limit from 1 to 10")
    return limit


def page_number(value: str) -> int:
    page = int(value)
    if page < 1:
        raise argparse.ArgumentTypeError("pages start at 1")
    return page


def site_host(value: str) -> str:
    host = value.strip().lower().removeprefix("https://").removeprefix("http://")
    host = host.split("/", 1)[0].removeprefix("www.")
    if not host or "." not in host or any(c.isspace() for c in host):
        raise argparse.ArgumentTypeError(f"not a domain: {value!r}")
    return host


def _request(api_key: str, url: str, payload: dict[str, Any] | None, timeout: float) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json", "User-Agent": USER_AGENT}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise SearchApiError(f"Invalid SEARCHAPI_API_KEY. Get a key from: {KEY_URL}") from None
        if exc.code == 429:
            raise SearchApiError("SearchApi rate limit or monthly quota reached (HTTP 429).") from None
        raise SearchApiError(f"SearchApi returned HTTP {exc.code}.") from None
    except urllib.error.URLError as exc:
        raise SearchApiError(f"Could not reach SearchApi: {exc.reason}") from None
    except (TimeoutError, OSError, http.client.HTTPException) as exc:
        # Read timeouts and connection resets are not wrapped in URLError.
        raise SearchApiError(f"Could not reach SearchApi ({type(exc).__name__}).") from None
    try:
        body = json.loads(raw)
    except ValueError:
        raise SearchApiError("SearchApi returned a non-JSON response.") from None
    if not isinstance(body, dict):
        raise SearchApiError("SearchApi returned an unexpected response format.")
    return body


def _host(url: str) -> str:
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def _matches_site(host: str, site: str) -> bool:
    host = host.lower().removeprefix("www.")
    return host == site or host.endswith("." + site)


def _rows(body: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the organic rows; zero results is an empty list, any other error raises."""
    error = body.get("error")
    if error == NO_RESULTS:
        return []
    if error:
        raise SearchApiError(f"SearchApi error: {str(error)[:300]}")
    rows = body.get("organic_results")
    if rows is None:
        # A successful search with no organic block is an empty page.
        return []
    if not isinstance(rows, list):
        raise SearchApiError("SearchApi returned an unexpected response format.")
    return [row for row in rows if isinstance(row, dict) and isinstance(row.get("link"), str)]


def _result(row: dict[str, Any]) -> dict[str, Any]:
    link = row["link"]
    token = row.get("link_token")
    result = {
        "title": row.get("title") if isinstance(row.get("title"), str) else "",
        "url": link,
        "domain": row.get("domain") if isinstance(row.get("domain"), str) else ("" if token else _host(link)),
        "snippet": row.get("snippet") if isinstance(row.get("snippet"), str) else "",
    }
    if isinstance(token, str) and token:
        result["url_is_redirect"] = True
        result["link_token"] = token
    return result


def resolve_redirects(api_key: str, results: list[dict[str, Any]], budget: float = 60) -> None:
    """Swap Google redirects for publisher URLs in place; any failure keeps the redirects.

    Links the API reports as not ready are sent again after its ``retry_after``,
    until two rounds bring nothing new or ``budget`` seconds have passed.
    """
    pending = {str(i): r["link_token"] for i, r in enumerate(results) if r.get("link_token")}
    deadline = clock.monotonic() + budget
    idle_rounds = 0
    while pending and idle_rounds < 2:
        remaining = deadline - clock.monotonic()
        if remaining <= 0:
            return
        items = [{"link_token": token, "id": row_id} for row_id, token in pending.items()]
        try:
            body = _request(api_key, f"{ENDPOINT}?engine=google_resolve", {"results": items}, remaining)
        except SearchApiError as exc:
            print(f"Link resolution skipped: {exc}", file=sys.stderr)
            return
        entries = body.get("results")
        idle_rounds += 1
        for entry in entries if isinstance(entries, list) else []:
            row_id = entry.get("id") if isinstance(entry, dict) else None
            if not isinstance(row_id, str) or row_id not in pending:
                continue
            if entry.get("link_token"):
                # With an error it will never resolve; without one it is not ready yet.
                if entry.get("error"):
                    del pending[row_id]
                continue
            del pending[row_id]
            link = entry.get("link")
            if isinstance(link, str) and link.startswith(("https://", "http://")):
                results[int(row_id)].update(url=link, domain=_host(link), url_is_redirect=False)
                idle_rounds = 0
        retry_after = body.get("retry_after")
        wait = max(0, retry_after) if isinstance(retry_after, (int, float)) else 0
        if not pending or clock.monotonic() + wait >= deadline:
            return
        clock.sleep(wait)


def search(api_key: str, query: str, limit: int, page: int, time: str | None, site: str | None,
           resolve: bool) -> dict[str, Any]:
    params = {"engine": "google", "q": f"site:{site} {query}" if site else query}
    if page > 1:
        params["page"] = str(page)
    if time:
        params["time_period"] = TIME_PERIODS[time]
    body = _request(api_key, f"{ENDPOINT}?{urllib.parse.urlencode(params)}", None, 30)

    results = [_result(row) for row in _rows(body)]
    if site:
        # A redirect without a domain cannot be checked against the site, so it is dropped.
        results = [r for r in results if r["domain"] and _matches_site(r["domain"], site)]
    results = results[:limit]
    if resolve:
        resolve_redirects(api_key, results)
    for result in results:
        result.pop("link_token", None)
        if not result.get("url_is_redirect"):
            result.pop("url_is_redirect", None)
    return {"engine": "google", "query": query, "page": page, "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="action", required=True)
    command = commands.add_parser("search", help="search Google through SearchApi")
    command.add_argument("--max", type=result_limit, default=5)
    command.add_argument("--page", type=page_number, default=1)
    command.add_argument("--time", choices=sorted(TIME_PERIODS), help="only results from the last hour/day/...")
    command.add_argument("--site", type=site_host, help="keep results from one domain, e.g. arxiv.org")
    command.add_argument("--no-resolve", action="store_true", help="keep Google redirect links as returned")
    command.add_argument("query")
    args = parser.parse_args(argv)

    if not args.query.strip():
        parser.error("the search query must contain text")
    api_key = os.getenv("SEARCHAPI_API_KEY", "").strip()
    if not api_key:
        print(f"Set SEARCHAPI_API_KEY first. Get a key from: {KEY_URL}", file=sys.stderr)
        return 1

    try:
        payload = search(api_key, args.query.strip(), args.max, args.page, args.time, args.site,
                         resolve=not args.no_resolve)
    except SearchApiError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
