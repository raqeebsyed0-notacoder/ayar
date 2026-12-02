#!/usr/bin/env python3
"""Prove the Laya logging fix: HTML in, plain state logged, Laya's answer recorded."""
import json, subprocess, sys, pathlib

repo = pathlib.Path("/home/euphoria/marqab")
log = repo / "data/laya/feedback.jsonl"
before = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
print(f"before: rows={len(before)} html_states={sum(1 for r in before if str(r.get('state','')).lstrip().startswith(('<!DOCTYPE','<html','<HTML')))}")

# 1) the normalizer on a real stored HTML state
sys.path.insert(0, str(repo / "ops"))
import laya
raw = before[-1]["state"]
clean = laya.plain(raw)
print(f"normalizer: raw={len(raw)} chars -> plain={len(clean)} chars; starts: {clean[:90]!r}")

# 2) a real end-to-end call through the CLI on an HTML mail body
html = ("<html><head><style>.x{color:red}</style><script>var a=1;</script></head><body>"
        "<div class=\"x\"><p>We are not in a position to sponsor anything this quarter. "
        "Please follow up in Q2.</p></div></body></html>")
p = subprocess.run([sys.executable, str(repo / "ops/laya.py"), "reply", html],
                   capture_output=True, text=True, timeout=180)
print("cli:", (p.stdout + p.stderr).strip()[:160], "| exit", p.returncode)

import time
time.sleep(2)  # _log is fire-and-forget Popen
after = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
new = after[len(before):]
print(f"after: rows={len(after)} new={len(new)}")
for r in new:
    print("new row:", json.dumps({k: r.get(k) for k in ("task", "laya", "answer", "verdict", "source")}, ensure_ascii=False))
    print("state:", repr(str(r.get("state"))[:120]))
    print("html_state:", str(r.get("state", "")).lstrip().startswith(("<!DOCTYPE", "<html")))
