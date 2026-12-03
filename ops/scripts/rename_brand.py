#!/usr/bin/env python3
"""Rename the Marqab brand to Ayar across live source, content and docs.

Ordered, guarded replacements:
  - the Vercel host (old -> new project alias)
  - display names (Marqab, MARQAB)
  - Arabic wordmark (مرقب -> عيار)
  - standalone lowercase token only (so paths, filenames and skill ids survive)

Records of what was actually sent or published are excluded on purpose: rewriting them
would falsify the send log and break reply matching.

Usage:
  python3 ops/scripts/rename_brand.py            # dry run
  python3 ops/scripts/rename_brand.py --apply
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SKIP_DIRS = {
    ".git", "dist", "node_modules", "__pycache__", ".venv-kaggle", ".vercel",
    "state-snapshots", "logs", "out",
}
SKIP_PATH_PARTS = ("data/laya", "ops/logs", "data/queue", "ops/state")

# Records of past events: never rewritten.
SKIP_FILES = {
    "ops/scripts/rename_brand.py",
    "data/outreach.json", "data/x.json", "data/linkedin.json", "data/reddit.json",
    "data/apollo-prospects.json", "data/paced_send_state.json", "data/leads.json",
    "ops/reports/naming-decision-2026-12-03.md",
    "ops/reports/rename-plan-2026-12-03.md",
}
SKIP_REPORT_RE = re.compile(
    r"ops/reports/(daily-|report-|session-audit-|learning-log|x-daily-log|x-threads"
    r"|articles|log\.md|2026-12-02-x-botscreen)"
)

ORDERED = [
    ("https://marqab-orpin.vercel.app", "https://ayar-orpin.vercel.app"),
    ("marqab-orpin.vercel.app", "ayar-orpin.vercel.app"),
    ("Marqab", "Ayar"),
    ("MARQAB", "AYAR"),
    ("مرقب", "عيار"),
]
STANDALONE = re.compile(r"(?<![A-Za-z0-9_/.\-])marqab(?![A-Za-z0-9_/.\-])")


def wanted(p: Path) -> bool:
    rel = p.relative_to(ROOT).as_posix()
    if any(part in rel for part in SKIP_PATH_PARTS):
        return False
    if rel in SKIP_FILES:
        return False
    if SKIP_REPORT_RE.search(rel):
        return False
    if any(s in p.name for s in (".bak-", ".pyc")):
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    files_changed = 0
    total_hits = 0
    per_pattern = {}

    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(d in p.parts for d in SKIP_DIRS):
            continue
        if not wanted(p):
            continue
        try:
            if p.stat().st_size > 2_000_000:
                continue
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        new = text
        hits = 0
        for old, rep in ORDERED:
            n = new.count(old)
            if n:
                per_pattern[old] = per_pattern.get(old, 0) + n
                hits += n
                new = new.replace(old, rep)
        n = len(STANDALONE.findall(new))
        if n:
            per_pattern["marqab (standalone)"] = per_pattern.get("marqab (standalone)", 0) + n
            hits += n
            new = STANDALONE.sub("ayar", new)

        if hits and new != text:
            files_changed += 1
            total_hits += hits
            print(f"{hits:>4}  {p.relative_to(ROOT)}")
            if args.apply:
                p.write_text(new, encoding="utf-8")

    print("\n--- summary ---")
    for k, v in per_pattern.items():
        print(f"{v:>5}  {k}")
    print(f"{total_hits:>5}  total in {files_changed} files")
    print("APPLIED" if args.apply else "DRY RUN (nothing written)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
