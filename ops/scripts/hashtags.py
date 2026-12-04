#!/usr/bin/env python3
"""Append the channel's hashtag set to a copy file, once.

  python3 ops/scripts/hashtags.py --text-file data/social/x.txt --platform x --topic voice
  python3 ops/scripts/hashtags.py --text-file f --platform linkedin --topic dialect --print

Idempotent: if the copy already carries hashtags, nothing is appended. Prints the resulting
character count so the platform limit is checked before anything is published.
"""
from __future__ import annotations
import argparse, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CFG = ROOT / "data/hashtags.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", required=True)
    ap.add_argument("--platform", required=True, choices=["x", "linkedin"])
    ap.add_argument("--topic", default="default")
    ap.add_argument("--print", action="store_true", help="print the result instead of writing")
    ap.add_argument("--max-chars", type=int, default=0, help="refuse if the result exceeds this")
    a = ap.parse_args()

    cfg = json.loads(CFG.read_text())
    plat = cfg[a.platform]
    tags = plat["sets"].get(a.topic) or plat["sets"]["default"]
    text = pathlib.Path(a.text_file).read_text(encoding="utf-8").rstrip()

    if re.search(r"(^|\s)#\w", text):
        out = text
        added = "already tagged"
    else:
        out = f"{text}\n\n{' '.join(tags)}"
        added = " ".join(tags)

    limit = a.max_chars or (280 if a.platform == "x" else 3000)
    if len(out) > limit:
        print(f"REFUSED: {len(out)} chars exceeds the {a.platform} limit of {limit} — trim the copy first")
        return 2

    if a.print:
        print(out)
    else:
        pathlib.Path(a.text_file).write_text(out + "\n", encoding="utf-8")
        print(f"{a.text_file}: {added} | chars {len(out)}/{limit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
