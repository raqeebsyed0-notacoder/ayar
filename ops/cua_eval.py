#!/usr/bin/env python3
"""Does Laya actually speed up computer use? Measure it on real pages.

For each case: extract the live page state, let the prefilter + Laya pick, check the pick against the
element we know is right, and record the latency. A wrong pick at 200 ms is not speed, it is delay,
so accuracy and escalation rate are reported next to the timing.

  python3 ops/cua_eval.py
"""
from __future__ import annotations
import json, sys, time

sys.path.insert(0, "/home/euphoria/marqab/ops")
from cua_laya import decide_verify, grab_state  # noqa: E402

CASES = [
    ("https://www.linkedin.com/feed/", "open the post composer to write a new post", "start a post"),
    ("https://www.linkedin.com/feed/", "search for a company named Mozn", "search"),
    ("https://www.linkedin.com/feed/", "go to my network page", "my network"),
    ("https://x.com/home", "write a new post", "post"),
    ("https://x.com/home", "open my notifications", "notifications"),
    ("https://x.com/explore", "search for Arabic AI", "search"),
]


def main() -> int:
    rows, correct, lat, esc = [], 0, [], 0
    logger = lambda s: (print(s, flush=True))
    for url, goal, expect in CASES:
        try:
            st = grab_state(url)
        except Exception as e:
            logger(f"SKIP {url} — {str(e)[:60]}")
            continue
        t0 = time.perf_counter()
        r = decide_verify(goal, st)
        total = (time.perf_counter() - t0) * 1000
        text = (r["element"] or {}).get("text", "") if r["element"] else r["pick"]
        ok = expect in text.lower()
        correct += ok
        lat.append(total)
        esc += bool(r["escalate"])
        logger(f"{'OK ' if ok else 'MISS'}  {goal[:44]:<44} -> {text[:34]:<34} "
               f"conf {r['confidence']:.2f}  {total:.0f} ms")
        rows.append({"url": url, "goal": goal, "expected": expect, "got": text,
                     "confidence": r["confidence"], "ms": round(total, 1), "escalate": r["escalate"]})
    n = len(rows)
    if not n:
        logger("no cases ran")
        return 1
    lat.sort()
    p50 = lat[len(lat) // 2]
    logger("")
    logger(f"accuracy {correct}/{n} = {correct / n:.2f}   escalation {esc}/{n}   "
           f"latency p50 {p50:.0f} ms (page load excluded)")
    open("/home/euphoria/marqab/ops/state/cua_eval.json", "w").write(json.dumps(
        {"n": n, "correct": correct, "accuracy": round(correct / n, 3),
         "escalations": esc, "p50_ms": round(p50, 1), "rows": rows}, indent=2))
    logger("written: ops/state/cua_eval.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
