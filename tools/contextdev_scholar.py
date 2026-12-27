#!/usr/bin/env python3
"""Find matching paper passages with Context.dev Scholar."""

import argparse
import http.client
import json
import os
import sys
from datetime import date

LIMIT = 5


def papers(data):
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(results, list):
        raise ValueError("Missing results")
    for result in results[:LIMIT]:
        if not isinstance(result, dict) or not isinstance(result.get("entities"), list):
            raise ValueError("Missing entities")
        for entity in result["entities"]:
            # A mentioned paper is not the source of the matching passage.
            if not isinstance(entity, dict) or entity.get("type") != "paper" or entity.get("relation") != "self":
                continue
            if not all(isinstance(entity.get(k), str) and entity[k].strip() for k in ("id", "title")):
                raise ValueError("Missing paper identity")
            yield {
                "id": entity["id"], "title": entity["title"],
                "url": entity.get("url") or result.get("url"),
                "published_at": entity.get("published_at") or result.get("published_at"),
                "snippet": entity.get("snippet") or result.get("description"),
                "full_text_url": entity.get("full_text_url"),
            }
            break


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", type=date.fromisoformat, help="Earliest publication date (YYYY-MM-DD)")
    parser.add_argument("query")
    args = parser.parse_args(argv)
    query = args.query.strip()
    if not 1 <= len(query) <= 500:
        parser.error("Provide a query of 1–500 characters.")
    key = os.environ.get("CONTEXT_DEV_API_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable():
        parser.error("Set CONTEXT_DEV_API_KEY in your environment.")

    index = {"id": "scholar"}
    if args.since:
        index["date"] = {"from": args.since.isoformat()}
    payload = json.dumps({"query": query, "index": index, "limit": LIMIT})
    connection = http.client.HTTPSConnection("api.context.dev", timeout=30)
    try:
        connection.request("POST", "/v1/search", body=payload,
                           headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            print(f"Context.dev Scholar failed (HTTP {response.status}).", file=sys.stderr)
            return 1
        data = json.loads(response.read())
        matches = list(papers(data))
    except (OSError, http.client.HTTPException):
        print("Context.dev Scholar request failed.", file=sys.stderr)
        return 1
    except ValueError:
        print("Unexpected Context.dev Scholar response.", file=sys.stderr)
        return 1
    finally:
        connection.close()

    print(json.dumps(matches, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
