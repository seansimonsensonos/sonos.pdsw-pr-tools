#!/usr/bin/env python3
"""Fetch PR status via the GitHub GraphQL API and write docs/data.json.

Token resolution: $GH_TOKEN, else $GITHUB_TOKEN, else `gh auth token`.
The generated data.json carries the query text so the page's live-refresh
button issues the identical query from the browser.
"""

import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent
QUERY_PATH = ROOT / "query.graphql"
OUT_PATH = ROOT / "docs" / "data.json"

SEARCH_QUERY = os.environ.get(
    "PR_SEARCH_QUERY", "org:Sonos-Inc is:pr is:open author:ronkupersonos"
)


def resolve_token():
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        tok = os.environ.get(var)
        if tok:
            return tok
    try:
        out = subprocess.run(
            ["gh", "auth", "token"], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"no token in $GH_TOKEN/$GITHUB_TOKEN and `gh auth token` failed: {exc}")
    if out.returncode != 0:
        sys.exit(f"no token in $GH_TOKEN/$GITHUB_TOKEN and `gh auth token` failed: {out.stderr.strip()}")
    return out.stdout.strip()


def main():
    query = QUERY_PATH.read_text()
    payload = json.dumps({"query": query, "variables": {"q": SEARCH_QUERY}}).encode()

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {resolve_token()}",
            "Content-Type": "application/json",
            "User-Agent": "pr-dashboard",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.load(resp)
    except urllib.error.HTTPError as exc:
        sys.exit(f"GraphQL HTTP {exc.code}: {exc.read().decode(errors='replace')[:800]}")

    if body.get("errors"):
        sys.exit("GraphQL errors: " + json.dumps(body["errors"])[:1500])

    search = body.get("data", {}).get("search")
    if search is None:
        sys.exit("GraphQL returned no search data: " + json.dumps(body)[:800])

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(
            {
                "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "searchQuery": SEARCH_QUERY,
                "graphqlQuery": query,
                "search": search,
            },
            indent=1,
        )
    )
    print(
        f"wrote {OUT_PATH.relative_to(ROOT)} — {len(search.get('nodes') or [])} PRs "
        f"({OUT_PATH.stat().st_size} bytes)"
    )


if __name__ == "__main__":
    main()
