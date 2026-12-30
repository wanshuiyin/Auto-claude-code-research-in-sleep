#!/usr/bin/env python3
"""Search the public web or read one public URL using keyless WebRouter."""

import argparse
import json
import sys


def result_limit(value: str) -> int:
    limit = int(value)
    if not 1 <= limit <= 10:
        raise argparse.ArgumentTypeError("expected a result limit from 1 to 10")
    return limit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    search = commands.add_parser("search", help="search the public web")
    search.add_argument("--max", type=result_limit, default=5)
    search.add_argument("query")
    fetch = commands.add_parser("fetch", help="read one public HTTP(S) URL")
    fetch.add_argument("url")
    args = parser.parse_args(argv)

    if args.action == "search" and not args.query.strip():
        parser.error("the search query must contain text")

    try:
        from web_router import WebRouter, WebRouterError
        from web_router.routing.url_policy import public_only
    except ImportError:
        print("Install webrouter>=0.17 in the skill's Python 3.11+ environment.", file=sys.stderr)
        return 1

    try:
        if args.action == "fetch" and (reason := public_only(args.url)):
            parser.error(reason)

        with WebRouter(use_environment=False) as router:
            if args.action == "search":
                response = router.search(args.query, max_results=args.max, data_apis=False, timeout=30)
                payload = {
                    "provider": response.provider,
                    "results": [
                        {"title": item.title, "url": item.url, "snippet": item.description,
                         "published_date": item.published_date}
                        for item in response.results[:args.max]
                    ],
                }
            else:
                response = router.extract([args.url], format="markdown", data_apis=False, timeout=45)
                document = response.documents[0]
                payload = {
                    "provider": response.provider,
                    "url": document.url,
                    "title": document.title,
                    "content": document.content[:20_000],
                    "truncated": len(document.content) > 20_000,
                }
    except WebRouterError as exc:
        print(f"WebRouter {args.action} failed ({type(exc).__name__}).", file=sys.stderr)
        return 1

    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
