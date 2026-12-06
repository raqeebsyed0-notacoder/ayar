#!/usr/bin/env python3
"""Ayar analytics writer (plan v7 L0, criterion 10).

Stdlib only. Appends events to data/analytics.json as {"events": [...]}
and checks that every event carries ts/event/section with a valid section.

Usage:
  python3 ops/analytics.py --record --event page_view --section tools --path /tools/ --source local_test
  python3 ops/analytics.py --check
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_SECTIONS = {"tools", "use-cases", "guides", "careers", "local"}
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "data" / "analytics.json"


def load_data():
    if not DATA_PATH.exists():
        return {"events": []}
    with DATA_PATH.open() as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError(f"{DATA_PATH} must be an object with an 'events' list")
    return data


def save_data(data):
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DATA_PATH.open("w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def record(args):
    if args.section not in ALLOWED_SECTIONS:
        print(f"FAIL invalid section {args.section!r}; allowed: {sorted(ALLOWED_SECTIONS)}")
        return 1
    if not args.event:
        print("FAIL --event is required")
        return 1
    try:
        data = load_data()
    except Exception as e:
        print(f"FAIL could not load {DATA_PATH}: {e}")
        return 1
    event = {
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "event": args.event,
        "section": args.section,
        "path": args.path or "",
        "source": args.source or "",
    }
    data["events"].append(event)
    save_data(data)
    print(f"RECORDED {event}")
    return 0


def check():
    if not DATA_PATH.exists():
        print(f"FAIL {DATA_PATH} does not exist")
        return 1
    try:
        data = load_data()
    except Exception as e:
        print(f"FAIL could not load {DATA_PATH}: {e}")
        return 1
    ok = True
    for i, ev in enumerate(data["events"]):
        problems = []
        for key in ("ts", "event", "section"):
            if not ev.get(key):
                problems.append(f"missing {key}")
        if ev.get("section") and ev["section"] not in ALLOWED_SECTIONS:
            problems.append(f"invalid section {ev['section']!r}")
        if problems:
            ok = False
            print(f"FAIL event[{i}] {'; '.join(problems)}: {ev}")
        else:
            print(f"PASS event[{i}] ts={ev['ts']} event={ev['event']} section={ev['section']} path={ev.get('path','')} source={ev.get('source','')}")
    print(f"{'PASS' if ok else 'FAIL'} {len(data['events'])} event(s) checked in {DATA_PATH}")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description="Ayar analytics writer/checker")
    p.add_argument("--record", action="store_true", help="append an event")
    p.add_argument("--check", action="store_true", help="validate data/analytics.json")
    p.add_argument("--event", default="", help="event name, e.g. page_view")
    p.add_argument("--section", default="", help="one of tools,use-cases,guides,careers,local")
    p.add_argument("--path", default="", help="URL path, e.g. /tools/")
    p.add_argument("--source", default="", help="event source, e.g. local_test")
    args = p.parse_args()
    if args.record and args.check:
        print("FAIL --record and --check are mutually exclusive")
        return 1
    if args.record:
        return record(args)
    if args.check:
        return check()
    p.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
