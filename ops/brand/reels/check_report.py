#!/usr/bin/env python3
"""Summarise a hyperframes check report: gate status + every error/warning finding."""
import json, sys, glob, os

path = sys.argv[1] if len(sys.argv) > 1 else sorted(
    glob.glob("/home/euphoria/ayar/ops/brand/reels/hf/.hyperframes/artifacts/checks/*.json"),
    key=os.path.getmtime)[-1]
d = json.load(open(path))
print("report:", path)
print("ok:", d.get("ok"))
for k in ("lint", "runtime", "layout", "motion", "contrast", "audio", "determinism"):
    v = d.get(k)
    if not isinstance(v, dict):
        continue
    bits = [f"{kk}={v[kk]}" for kk in ("ok", "errorCount", "warningCount", "infoCount", "samples", "textChecks") if kk in v]
    print(f"  {k:12s}", " ".join(map(str, bits)))


def walk(o, out):
    if isinstance(o, dict):
        if "severity" in o and "message" in o:
            out.append(o)
        for vv in o.values():
            walk(vv, out)
    elif isinstance(o, list):
        for vv in o:
            walk(vv, out)


found = []
walk(d, found)
seen = set()
bad = [f for f in found if f["severity"] in ("error", "warning")]
print(f"\nerrors+warnings: {len(bad)}")
for f in bad:
    key = (f["severity"], f.get("code") or f.get("rule"), f.get("selector"), (f.get("message") or "")[:60])
    if key in seen:
        continue
    seen.add(key)
    print(f"  [{f['severity']}] {f.get('code') or f.get('rule')} :: {(f.get('message') or '')[:220]}"
          f"  @{f.get('selector','')}")
