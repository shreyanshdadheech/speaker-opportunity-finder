#!/usr/bin/env python3
"""Apify sweep: LinkedIn posts and X/Twitter for Agentforce World Tour speaker calls.

Uses the three actors already proven in the sfmc-daily automation:
  lofomachines~linkedin-post-search-scraper  (true absolute date window)
  harvestapi~linkedin-post-search            (relative window, bounded client side)
  apidojo~tweet-scraper                      (since:/until: operators)

Usage: apify_sweep.py <out.json> [--days 75] [--max 40]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys

import httpx

TOKEN = os.environ["APIFY_TOKEN"]
BASE = "https://api.apify.com/v2/acts"

LOFO = "lofomachines~linkedin-post-search-scraper"
HARVEST = "harvestapi~linkedin-post-search"
APIDOJO = "apidojo~tweet-scraper"

LINKEDIN_KEYWORDS = [
    "Agentforce World Tour call for speakers",
    "Agentforce World Tour speaker",
    "Salesforce World Tour call for speakers",
    "Agentforce World Tour submit session",
    "Agentforce speaker submission",
    "Agentforce World Tour",
]

X_KEYWORDS = [
    '"Agentforce World Tour" speaker',
    '"Agentforce World Tour" (CFP OR "call for speakers")',
    '"Salesforce World Tour" "call for speakers"',
]


def run_actor(client: httpx.Client, actor: str, payload: dict, timeout_s: int = 420) -> list[dict]:
    """Run an actor synchronously and return its dataset items."""
    url = f"{BASE}/{actor}/run-sync-get-dataset-items"
    r = client.post(
        url,
        params={"token": TOKEN, "timeout": timeout_s},
        json=payload,
        timeout=timeout_s + 60,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"{actor} HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


def main() -> None:
    out_path = pathlib.Path(sys.argv[1])
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 75
    cap = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 40

    today = dt.date.today()
    start = today - dt.timedelta(days=days)
    s_iso, e_iso = start.isoformat(), today.isoformat()
    print(f"window {s_iso} to {e_iso}", flush=True)

    runs: list[dict] = []
    with httpx.Client() as client:
        # 1. LinkedIn, absolute window
        try:
            items = run_actor(client, LOFO, {
                "keywords": LINKEDIN_KEYWORDS,
                "maxPostsPerKeyword": cap,
                "publishedAfter": s_iso,
                "publishedBefore": e_iso,
            })
            print(f"  lofomachines: {len(items)} items", flush=True)
            runs.append({"actor": LOFO, "ok": True, "count": len(items), "items": items})
        except Exception as exc:  # noqa: BLE001
            print(f"  lofomachines FAILED: {exc}", flush=True)
            runs.append({"actor": LOFO, "ok": False, "error": str(exc)[:500], "items": []})

        # 2. LinkedIn, relative window (different index, catches different posts)
        try:
            items = run_actor(client, HARVEST, {
                "searchQueries": LINKEDIN_KEYWORDS[:4],
                "maxPosts": cap,
                "postedLimit": "3months",
                "postedLimitDate": s_iso,
                "sortBy": "date",
            })
            print(f"  harvestapi: {len(items)} items", flush=True)
            runs.append({"actor": HARVEST, "ok": True, "count": len(items), "items": items})
        except Exception as exc:  # noqa: BLE001
            print(f"  harvestapi FAILED: {exc}", flush=True)
            runs.append({"actor": HARVEST, "ok": False, "error": str(exc)[:500], "items": []})

        # 3. X / Twitter
        end_excl = (today + dt.timedelta(days=1)).isoformat()
        terms = [f"{k} since:{s_iso} until:{end_excl}" for k in X_KEYWORDS]
        try:
            items = run_actor(client, APIDOJO, {
                "searchTerms": terms,
                "sort": "Latest",
                "maxItems": cap,
            })
            print(f"  apidojo (X): {len(items)} items", flush=True)
            runs.append({"actor": APIDOJO, "ok": True, "count": len(items), "items": items})
        except Exception as exc:  # noqa: BLE001
            print(f"  apidojo FAILED: {exc}", flush=True)
            runs.append({"actor": APIDOJO, "ok": False, "error": str(exc)[:500], "items": []})

    total = sum(len(r["items"]) for r in runs)
    out_path.write_text(json.dumps({
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "window_start": s_iso,
        "window_end": e_iso,
        "linkedin_keywords": LINKEDIN_KEYWORDS,
        "x_keywords": X_KEYWORDS,
        "total_items": total,
        "runs": runs,
    }, indent=1, default=str), encoding="utf-8")
    print(f"\nDONE  {total} items -> {out_path}")


if __name__ == "__main__":
    main()
