#!/usr/bin/env python3
"""The Laya flywheel: every decision it makes is logged, and every confirmed outcome becomes a label.

A decision model improves by being wrong in public and corrected in writing. So each call records
what Laya answered, and each later verdict (the click worked, the reply really was a "not now",
the strong model disagreed) appends the truth next to it. Compaction turns those into training rows.

Each verdict records a `source` field that is either "observed_outcome" or "strong_model",
so a future calibration can read observed and judged rows separately.

  python3 ops/laya_feedback.py log --task reply_intent --state "..." --laya not now \
      --answer "not now" --decided-by outcome --source observed_outcome
  python3 ops/laya_feedback.py verdict --id <row-id> --answer "not now" --decided-by outcome --source observed_outcome
  python3 ops/laya_feedback.py stats
  python3 ops/laya_feedback.py compact
"""

from __future__ import annotations

import argparse, datetime, hashlib, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOG = ROOT / "data" / "laya" / "feedback.jsonl"
BUILD = ROOT / "data" / "laya" / "build" / "feedback_train.jsonl"

QUESTIONS = {
    "voice": {"type": "choice",
              "instructions": "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
              "criteria": ["on-voice", "hyped", "vague"]},
    "reply_intent": {"type": "choice",
                     "instructions": "What is the intent of this reply from a prospect?",
                     "criteria": ["positive interest", "asks a question", "not now", "stop contacting", "wrong person"]},
    "click_target": {"type": "noul",
                     "instructions": "Does clicking this element achieve the stated goal?"},
}

def rid(*parts: str) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]

def append(row: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

def log_row(args) -> int:
    row = {"id": rid(args.task, args.state[:200], str(datetime.date.today())),
           "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "task": args.task, "state": args.state, "laya": args.laya,
           "answer": args.answer, "verdict": ("correct" if args.answer and args.answer == args.laya
                                              else "incorrect" if args.answer else "unknown"),
           "decided_by": args.decided_by, "source": args.source}
    append(row)
    print(f"logged {row['id']} task={row['task']} laya={row['laya']} truth={row['answer'] or 'unknown'}")
    return 0

def verdict(args) -> int:
    if not LOG.exists():
        print("no feedback log yet")
        return 1
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    hit = 0
    for r in rows:
        if r["id"] == args.id:
            r["answer"] = args.answer
            # Truth source: "observed_outcome" or "strong_model"
            r["decided_by"] = args.decided_by
            r["source"] = args.source
            r["verdict"] = "correct" if r.get("laya") == args.answer else "incorrect"
            hit += 1
    if not hit:
        print(f"no row {args.id}")
        return 1
    LOG.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    print(f"verdict recorded on {hit} row(s)")
    return 0

def stats(_args=None) -> int:
    if not LOG.exists():
        print("feedback log: empty — no decisions recorded yet")
        return 0
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    by: dict[str, dict[str, int]] = {}
    for r in rows:
        t = by.setdefault(r["task"], {"n": 0, "labelled": 0, "correct": 0})
        t["n"] += 1
        if r.get("answer"):
            t["labelled"] += 1
            if r["verdict"] == "correct":
                t["correct"] += 1
    print(f"{len(rows)} decisions logged\n")
    print(f"{'task':<16}{'n':>6}{'labelled':>10}{'accuracy':>10}")
    for task, c in by.items():
        acc = f"{c['correct'] / c['labelled']:.2f}" if c["labelled"] else "—"
        print(f"{task:<16}{c['n']:>6}{c['labelled']:>10}{acc:>10}")
    print("\na row with a truth and a wrong Laya answer is the most valuable training pair there is")
    return 0

def compact(_args=None) -> int:
    if not LOG.exists():
        print("nothing to compact")
        return 0
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    out, seen = [], set()
    for r in rows:
        if not r.get("answer"):
            continue
        key = (r["task"], r["state"][:200], r["answer"])
        if key in seen:
            continue
        seen.add(key)
        q = QUESTIONS.get(r["task"])
        if not q:
            continue
        out.append({"id": "fb-" + r["id"], "type": q["type"], "prompt": q["instructions"],
                    "input": r["state"], "criteria": ({c: c for c in q["criteria"]} if q.get("criteria") else None),
                    "answer": r["answer"], "label_source": f"feedback:{r.get('decided_by','')}"})
    BUILD.parent.mkdir(parents=True, exist_ok=True)
    BUILD.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n")
    print(f"compacted {len(out)} labelled rows -> {BUILD.relative_to(ROOT)}")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["log", "verdict", "stats", "compact"])
    ap.add_argument("--task", default="voice")
    ap.add_argument("--state", default="")
    ap.add_argument("--laya", default="")
    ap.add_argument("--answer", default="")
    ap.add_argument("--decided-by", default="outcome")
    ap.add_argument("--source", default="observed_outcome",
                    choices=["observed_outcome", "strong_model"],
                    help="Truth source: observed_outcome (default) or strong_model")
    ap.add_argument("--id", default="")
    a = ap.parse_args()
    return {"log": log_row, "verdict": verdict, "stats": stats, "compact": compact}[a.cmd](a)

if __name__ == "__main__":
    raise SystemExit(main())