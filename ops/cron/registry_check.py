#!/usr/bin/env python3
"""Validate ops/cron/registry.json (plan v7 L0, 24-job registry).

Stdlib only. Prints PASS/FAIL lines and exits 0/1. Checks:
- JSON parses
- exactly 24 entries
- ids unique
- exact category counts: platform 6, qa 1, editorial 5, growth 4, money 4, governance 4
- all 15 existing Hermes job ids present exactly once
- every paused/planned entry has a non-empty unblock
- category in the allowed set
This checker is file-only: it never creates, pauses, resumes, or edits
any Hermes cron job.
"""
import json
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REGISTRY_PATH = REPO_ROOT / "ops" / "cron" / "registry.json"

ALLOWED_CATEGORIES = {"platform", "qa", "editorial", "growth", "money", "governance"}
EXPECTED_COUNTS = {"platform": 6, "qa": 1, "editorial": 5, "growth": 4, "money": 4, "governance": 4}
EXPECTED_TOTAL = 24

EXISTING_IDS = [
    "576af74fe64a",
    "a46ce8f839eb",
    "716542669175",
    "0fafdc3d1309",
    "576c6a40f68d",
    "2a6a36c4fc3f",
    "659eb59bee01",
    "a02edcdf1a47",
    "cbce0143ce0d",
    "c49cd7f3b4c7",
    "0e44ec88c3ef",
    "fb42fdcd4116",
    "47d3b9503019",
    "c5a6bad521c2",
    "b3eafd112017",
]


def main():
    ok = True

    def report(passed, msg):
        nonlocal ok
        if not passed:
            ok = False
        print(f"{'PASS' if passed else 'FAIL'} {msg}")

    if not REGISTRY_PATH.exists():
        print(f"FAIL registry not found: {REGISTRY_PATH}")
        return 1

    try:
        with REGISTRY_PATH.open() as f:
            data = json.load(f)
    except Exception as e:
        print(f"FAIL JSON parses: {e}")
        return 1
    print("PASS JSON parses")

    if isinstance(data, dict) and isinstance(data.get("jobs"), list):
        entries = data["jobs"]
    elif isinstance(data, list):
        entries = data
    else:
        print("FAIL registry must be a list of entries or an object with a 'jobs' list")
        return 1

    report(len(entries) == EXPECTED_TOTAL, f"exactly 24 entries (got {len(entries)})")

    ids = [e.get("id") for e in entries]
    report(all(ids), "every entry has an id")
    dupes = [i for i, c in Counter(ids).items() if c > 1]
    report(not dupes and len(ids) == len(set(ids)), f"ids unique (dupes: {dupes if dupes else 'none'})")

    counts = Counter(e.get("category") for e in entries)
    for cat in sorted(ALLOWED_CATEGORIES):
        report(counts.get(cat, 0) == EXPECTED_COUNTS[cat],
               f"category {cat} == {EXPECTED_COUNTS[cat]} (got {counts.get(cat, 0)})")
    bad_cats = [c for c in counts if c not in ALLOWED_CATEGORIES]
    report(not bad_cats, f"all categories in allowed set (bad: {bad_cats if bad_cats else 'none'})")

    id_counts = Counter(ids)
    missing = [i for i in EXISTING_IDS if id_counts.get(i, 0) != 1]
    report(not missing, f"all 15 existing ids present exactly once (bad: {missing if missing else 'none'})")

    bad_unblock = []
    for e in entries:
        if e.get("state") in ("paused", "planned"):
            unblock = e.get("unblock")
            if not (isinstance(unblock, str) and unblock.strip()):
                bad_unblock.append(e.get("id"))
    report(not bad_unblock,
           f"every paused/planned entry has a non-empty unblock (bad: {bad_unblock if bad_unblock else 'none'})")

    # Field sanity for every entry, per brief.
    bad_fields = []
    for e in entries:
        for key in ("id", "name", "category", "schedule", "state", "function", "paused_reason"):
            if key not in e:
                bad_fields.append(f"{e.get('id')}: missing {key}")
        if e.get("state") == "enabled" and e.get("paused_reason") is not None:
            bad_fields.append(f"{e.get('id')}: enabled entry must have paused_reason null")
    report(not bad_fields, f"every entry carries id/name/category/schedule/state/function/paused_reason (bad: {bad_fields if bad_fields else 'none'})")

    print(f"{'PASS' if ok else 'FAIL'} registry check: {len(entries)} entries, counts={dict(sorted(counts.items()))}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
