#!/usr/bin/env python3
"""Bounded check: did the queued LinkedIn post actually publish? Prints the state it saw last."""
import json, subprocess, sys, time

POST_ID = sys.argv[1] if len(sys.argv) > 1 else "cmx8yw0am0686nq07atejyqsk"
DEADLINE = time.time() + 170
state = None
while time.time() < DEADLINE:
    out = subprocess.run(["postiz", "posts:list", "--limit", "20"], capture_output=True, text=True, timeout=90).stdout
    i = out.find("{")
    if i >= 0:
        try:
            posts = json.loads(out[i:]).get("posts", [])
        except Exception:
            posts = []
        for p in posts:
            if p.get("id") == POST_ID:
                state = p
                break
        if state and state.get("state") == "PUBLISHED":
            print("PUBLISHED", state.get("releaseURL"), "| at", state.get("publishDate"))
            raise SystemExit(0)
        if state and state.get("error"):
            print("ERROR", state.get("error"))
            raise SystemExit(1)
    print("still:", (state or {}).get("state"), "|", (state or {}).get("publishDate"))
    time.sleep(20)
print("NOT PUBLISHED within the window | last state:", (state or {}).get("state"))
raise SystemExit(2)
