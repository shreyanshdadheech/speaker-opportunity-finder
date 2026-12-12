#!/usr/bin/env python3
"""Serper sweep for Agentforce / Salesforce World Tour speaker opportunities.

Runs a matrix of (event name x CFP term x platform) queries, both with and
without a Google custom-date-range filter, dedupes by URL, and writes JSON.

Usage: serper_sweep.py <out.json> [--days 75]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys
import time

import httpx

ENDPOINT = "https://google.serper.dev/search"
KEY = os.environ["SERPER_API_KEY"]

# ---------------------------------------------------------------- query matrix

EVENTS = [
    '"Agentforce World Tour"',
    '"Salesforce World Tour"',
    '"Agentforce Tour"',
]

CFP_TERMS = [
    '"call for speakers"',
    '"call for presentations"',
    '"call for papers"',
    '"speaker submission"',
    '"submit a session"',
    '"apply to speak"',
    '"speaker application"',
    '"want to speak"',
    '"speaking opportunity"',
    '"nominate a speaker"',
    '"share your story"',
    'CFP',
]

# Platform scopes. "" means open web.
SCOPES = [
    "",
    "site:linkedin.com/posts",
    "site:linkedin.com",
    "site:x.com",
    "site:sessionize.com",
    "site:salesforce.com",
    "site:trailhead.salesforce.com",
    "site:reddit.com",
]

# Queries that look for the submission mechanism rather than the phrase.
MECHANISM_QUERIES = [
    'sessionize "Agentforce"',
    'sessionize "Salesforce World Tour"',
    '"Agentforce World Tour" speakers 2026',
    '"Agentforce World Tour" "submit"',
    '"Agentforce World Tour" agenda speakers',
    '"Salesforce World Tour" "call for"',
    '"Agentforce World Tour" "Trailblazer Theater"',
    '"Agentforce World Tour" community speaker',
    '"Agentforce World Tour" "speaker" site:linkedin.com/posts',
    '"World Tour" Salesforce "speaker" submission 2026',
    'Salesforce "Dreamin" 2026 "call for speakers"',
    'Salesforce community conference 2026 "call for speakers"',
    '"Agentforce" conference 2026 "call for speakers"',
    'Salesforce event 2026 "speaker nomination"',
    '"Agentforce World Tour" partner speaking slot',
    '"Agentforce World Tour" sponsorship prospectus speaking',
    'Salesforce "World Tour" 2027 speakers call',
    '"Agentforce World Tour" Sydney OR London OR Tokyo OR Mumbai speaker',
]


def tbs(start: dt.date, end: dt.date) -> str:
    fmt = "%m/%d/%Y"
    s = start.strftime(fmt).lstrip("0").replace("/0", "/")
    e = end.strftime(fmt).lstrip("0").replace("/0", "/")
    return f"cdr:1,cd_min:{s},cd_max:{e}"


def build() -> list[dict]:
    qs: list[dict] = []
    for ev in EVENTS:
        for term in CFP_TERMS:
            for scope in SCOPES:
                q = f"{scope} {ev} {term}".strip()
                qs.append({"q": q, "kind": "matrix"})
    for q in MECHANISM_QUERIES:
        qs.append({"q": q, "kind": "mechanism"})
    # dedupe identical query strings
    seen, out = set(), []
    for item in qs:
        if item["q"] in seen:
            continue
        seen.add(item["q"])
        out.append(item)
    return out


def run(client: httpx.Client, q: str, tbs_val: str | None) -> dict:
    payload: dict = {"q": q, "num": 20}
    if tbs_val:
        payload["tbs"] = tbs_val
    r = client.post(
        ENDPOINT,
        headers={"X-API-KEY": KEY, "Content-Type": "application/json"},
        json=payload,
        timeout=40,
    )
    r.raise_for_status()
    return r.json()


def main() -> None:
    out_path = pathlib.Path(sys.argv[1])
    days = 75
    if "--days" in sys.argv:
        days = int(sys.argv[sys.argv.index("--days") + 1])

    today = dt.date.today()
    start = today - dt.timedelta(days=days)
    window = tbs(start, today)

    queries = build()
    # Each query runs twice: date-filtered, and unfiltered (a CFP page can be
    # indexed with an old crawl date and still be open).
    plan = [(item, window, "dated") for item in queries]
    plan += [(item, None, "undated") for item in queries if item["kind"] == "mechanism"]

    print(f"window {start} to {today} | {len(plan)} requests planned", flush=True)

    hits: dict[str, dict] = {}
    credits = 0
    errors = 0

    with httpx.Client() as client:
        for i, (item, tb, mode) in enumerate(plan, 1):
            try:
                data = run(client, item["q"], tb)
            except Exception as exc:  # noqa: BLE001
                errors += 1
                print(f"  [{i}] ERR {item['q'][:60]}: {exc}", flush=True)
                continue
            credits += int(data.get("credits") or 1)
            organic = data.get("organic") or []
            new = 0
            for res in organic:
                url = res.get("link")
                if not url:
                    continue
                if url not in hits:
                    hits[url] = {
                        "url": url,
                        "title": res.get("title") or "",
                        "snippet": res.get("snippet") or "",
                        "date": res.get("date"),
                        "queries": [],
                        "modes": [],
                    }
                    new += 1
                hits[url]["queries"].append(item["q"])
                if mode not in hits[url]["modes"]:
                    hits[url]["modes"].append(mode)
            if i % 25 == 0 or new:
                print(f"  [{i}/{len(plan)}] +{new} new | total {len(hits)}", flush=True)
            time.sleep(0.12)

    payload = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "window_start": start.isoformat(),
        "window_end": today.isoformat(),
        "requests": len(plan),
        "credits_used": credits,
        "errors": errors,
        "unique_urls": len(hits),
        "results": sorted(hits.values(), key=lambda h: -len(h["queries"])),
    }
    out_path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"\nDONE  {len(hits)} unique URLs  |  {credits} credits  |  {errors} errors")
    print(f"      -> {out_path}")


if __name__ == "__main__":
    main()
