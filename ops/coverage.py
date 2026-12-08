#!/usr/bin/env python3
"""Track Ayar record coverage against plan v7 targets.

Reads data/tools.json, data/use_cases.json plus every
data/use_cases/*.json batch file (L2), data/guides.json, data/careers.json
and data/local.json (missing files count 0 and are reported, never
created). The use-cases section reports total records and published
records separately (target 250); `records` stays the total so the
existing gap arithmetic is unchanged. Writes data/coverage.json by default.

Usage:
  python3 ops/coverage.py            # write data/coverage.json
  python3 ops/coverage.py --check    # recompute in memory, assert arithmetic
  python3 ops/coverage.py --json     # print computed document, do not write
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (section key, label, source file relative to repo root, key(s) inside file)
SECTIONS = [
    ("tools", "Tools", "data/tools.json", ("tools",)),
    ("use_cases", "Use cases", "data/use_cases.json", ("use_cases", "use-cases", "usecases")),
    ("guides", "Guides", "data/guides.json", ("guides",)),
    ("careers", "Careers", "data/careers.json", ("careers",)),
    ("local", "Local", "data/local.json", ("local", "locals")),
]
TARGETS = {"tools": 40, "use_cases": 250, "guides": 120, "careers": 60, "local": 60}
TOTAL_TARGET = 530
PLANNED_WEEKS = 26
RATE_PER_WEEK = 24


def count_records(path, candidate_keys):
    """Return record count for one source file, or None if file is missing."""
    if not path.is_file():
        return None
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        for key in candidate_keys:
            value = data.get(key)
            if isinstance(value, list):
                return len(value)
        # Fallback: a dict of records keyed by slug/id.
        if data and all(isinstance(v, dict) for v in data.values()):
            return len(data)
        return 0
    return 0


def _use_case_records_from_doc(doc):
    """Record list from one use-case file (same shapes as ops/use_cases.py)."""
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in ("use_cases", "use-cases", "usecases", "records"):
            value = doc.get(key)
            if isinstance(value, list):
                return value
    return []


def count_use_cases():
    """Return (total, published, present_files) across the main file and
    every data/use_cases/*.json batch. Malformed JSON raises loudly,
    matching count_records. `published` counts status == "published"
    (ops/use_cases.py --check additionally requires a signed review)."""
    present = []
    files = []
    main = ROOT / "data/use_cases.json"
    if main.is_file():
        files.append(main)
        present.append("data/use_cases.json")
    batch_dir = ROOT / "data/use_cases"
    if batch_dir.is_dir():
        for path in sorted(batch_dir.glob("*.json")):
            files.append(path)
            present.append(str(path.relative_to(ROOT)))
    records = []
    for path in files:
        with path.open(encoding="utf-8") as fh:
            records.extend(_use_case_records_from_doc(json.load(fh)))
    published = sum(
        1 for r in records if isinstance(r, dict) and r.get("status") == "published")
    return len(records), published, present


def compute_coverage():
    sections = []
    present = []
    missing = []
    for key, label, rel, candidate_keys in SECTIONS:
        target = TARGETS[key]
        if key == "use_cases":
            records, published, present_files = count_use_cases()
            if present_files:
                present.extend(present_files)
            else:
                missing.append(rel)
            sections.append({
                "key": key,
                "label": label,
                "records": records,
                "published": published,
                "target": target,
                "gap": target - records,
            })
            continue
        path = ROOT / rel
        count = count_records(path, candidate_keys)
        if count is None:
            records = 0
            missing.append(rel)
        else:
            records = count
            present.append(rel)
        sections.append({
            "key": key,
            "label": label,
            "records": records,
            "target": target,
            "gap": target - records,
        })
    total_records = sum(s["records"] for s in sections)
    existing_tools = next(s["records"] for s in sections if s["key"] == "tools")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "sections": sections,
        "totals": {
            "records": total_records,
            "target": TOTAL_TARGET,
            "gap": TOTAL_TARGET - total_records,
            "new_target": TOTAL_TARGET - existing_tools,
        },
        "weeks": {"planned": PLANNED_WEEKS, "rate_per_week": RATE_PER_WEEK},
        "source_files": {"present": present, "missing": missing},
    }


def check_coverage(doc):
    """Return list of (ok, label, detail) for the internal arithmetic asserts."""
    results = []
    sections = doc["sections"]
    totals = doc["totals"]
    target_sum = sum(s["target"] for s in sections)
    results.append((target_sum == 530, "target sum == 530", f"{target_sum}"))
    existing_tools = next((s["records"] for s in sections if s["key"] == "tools"), 0)
    expected_new = 530 - existing_tools
    results.append((
        totals["new_target"] == expected_new,
        "new_target == 530 - existing_tools",
        f"{totals['new_target']} == 530 - {existing_tools}",
    ))
    records_ok = all(s["records"] >= 0 for s in sections) and totals["records"] >= 0
    results.append((records_ok, "records >= 0", f"{totals['records']}"))
    gap_ok = all(s["gap"] == s["target"] - s["records"] for s in sections)
    results.append((gap_ok, "gap == target - records", "all sections"))
    totals_gap_ok = totals["gap"] == totals["target"] - totals["records"]
    results.append((totals_gap_ok, "totals gap == target - records",
                    f"{totals['gap']} == {totals['target']} - {totals['records']}"))
    uc = next((s for s in sections if s["key"] == "use_cases"), {})
    uc_published = uc.get("published")
    uc_records = uc.get("records")
    pub_is_int = isinstance(uc_published, int) and not isinstance(uc_published, bool)
    rec_is_int = isinstance(uc_records, int) and not isinstance(uc_records, bool)
    results.append((
        pub_is_int and rec_is_int and 0 <= int(uc_published) <= int(uc_records)
        and uc.get("target") == 250,
        "use_cases published within records, target == 250",
        f"published={uc_published} records={uc_records} target={uc.get('target')}",
    ))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compute Ayar record coverage (plan v7).")
    parser.add_argument("--check", action="store_true",
                        help="recompute in memory and assert internal arithmetic")
    parser.add_argument("--json", action="store_true",
                        help="print the computed document without writing it")
    args = parser.parse_args(argv)

    doc = compute_coverage()

    if args.check:
        results = check_coverage(doc)
        all_ok = True
        for ok, label, detail in results:
            print(f"{'PASS' if ok else 'FAIL'} {label} ({detail})")
            all_ok = all_ok and ok
        print(f"{'PASS' if all_ok else 'FAIL'} coverage arithmetic")
        return 0 if all_ok else 1

    if args.json:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
        return 0

    out_path = ROOT / "data" / "coverage.json"
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {out_path.relative_to(ROOT)} records={doc['totals']['records']} "
          f"target={doc['totals']['target']} gap={doc['totals']['gap']} "
          f"new_target={doc['totals']['new_target']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
