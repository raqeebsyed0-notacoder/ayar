#!/usr/bin/env python3
"""Trim the bot screen's search tabs before an engagement run.

Measured 2026-12-09: the CDP 9333 browser carried ~30 leftover LinkedIn search-result tabs
and x.com search tabs, and an X search that returned 16 hits at 12:02 took over 120 s by
15:05 and timed out inside engage.py. Search tabs are throwaway: the bot re-navigates an
existing page, so a spare copy is dead weight that slows every later search.

Read-only apart from closing tabs it judges disposable:
  - only x.com/search and linkedin.com/search/results/content pages are candidates
  - at most KEEP_PER_SITE of them survive (default 2), the rest are closed
  - every other tab (feed, inbox, article editor, reddit thread) is never touched

    /usr/bin/python3 ops/scripts/tab_hygiene.py [--dry-run] [--keep N]
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request

CDP = "http://127.0.0.1:9333"

SITES = (
    ("x", ("https://x.com/search", "https://twitter.com/search")),
    ("li", ("https://www.linkedin.com/search/results/content",)),
)


def get(path: str) -> str:
    with urllib.request.urlopen(CDP + path, timeout=5) as r:
        return r.read().decode("utf-8", "replace")


def main() -> int:
    dry = "--dry-run" in sys.argv
    keep = 2
    if "--keep" in sys.argv:
        keep = int(sys.argv[sys.argv.index("--keep") + 1])

    try:
        tabs = json.loads(get("/json/list"))
    except Exception as e:
        print(f"STALL: bot screen not answering on {CDP}: {e}")
        return 3

    pages = [t for t in tabs if t.get("type") == "page"]
    closed, kept, seen_url = 0, 0, set()
    for site, prefixes in SITES:
        n = 0
        for t in pages:
            url = t.get("url", "")
            if not any(url.startswith(p) for p in prefixes):
                continue
            if url in seen_url:
                disposable = True
            elif n >= keep:
                disposable = True
            else:
                disposable = False
            if not disposable:
                seen_url.add(url)
                n += 1
                kept += 1
                continue
            tid = t.get("id")
            if dry:
                print(f"DRY close {site} {url[:90]}")
                closed += 1
                continue
            try:
                get(f"/json/close/{tid}")
                closed += 1
                time.sleep(0.2)
            except Exception as e:
                print(f"close failed {site} {tid}: {e}")

    left = len([t for t in json.loads(get("/json/list")) if t.get("type") == "page"])
    print(f"tabs: kept {kept} search tabs, closed {closed}, pages now {left}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
