#!/usr/bin/env python3
"""Ayar cost guard (plan v7 L0).

Stdlib only. Reads data/cost.json:
  {"month": "2026-12", "entries": [{"date": ..., "item": ..., "usd": ...}]}
Sums entries for that month against the plan v7 ceiling ($100/month,
alert $80). Prints month spend, remaining headroom, and alert state.

Exit codes: 0 below alert, 2 at/above alert, 1 above ceiling.
"""
import json
import sys
from pathlib import Path

CEILING = 100.0
ALERT = 80.0
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "data" / "cost.json"


def main():
    if not DATA_PATH.exists():
        print(f"FAIL {DATA_PATH} does not exist")
        return 1
    try:
        with DATA_PATH.open() as f:
            data = json.load(f)
    except Exception as e:
        print(f"FAIL could not load {DATA_PATH}: {e}")
        return 1

    month = data.get("month", "")
    entries = data.get("entries", [])
    if not isinstance(entries, list):
        print(f"FAIL entries in {DATA_PATH} must be a list")
        return 1

    spend = 0.0
    for i, e in enumerate(entries):
        date = str(e.get("date", ""))
        if month and not date.startswith(month):
            continue
        try:
            spend += float(e.get("usd", 0))
        except (TypeError, ValueError):
            print(f"FAIL entries[{i}] has non-numeric usd: {e}")
            return 1

    headroom = CEILING - spend

    if spend > CEILING:
        state = "ABOVE CEILING"
        code = 1
    elif spend >= ALERT:
        state = "ALERT"
        code = 2
    else:
        state = "OK"
        code = 0

    print(f"month: {month}")
    print(f"spend: ${spend:.2f}")
    print(f"ceiling: ${CEILING:.2f}")
    print(f"alert_threshold: ${ALERT:.2f}")
    print(f"remaining_headroom: ${headroom:.2f}")
    print(f"alert_state: {state}")
    print(f"{'PASS' if code == 0 else 'FAIL'} cost guard month={month} spend=${spend:.2f} state={state}")
    return code


if __name__ == "__main__":
    sys.exit(main())
