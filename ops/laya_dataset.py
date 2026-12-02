#!/usr/bin/env python3
"""Build the labelled decision set Laya would be fine-tuned on, and print honest counts.

Laya is a decision model: it needs (state, question, answer) triples, not prose. This harvests
every real decision Marqab has already made — published posts with their voice, replies with
their intent, sponsor-fit calls — and writes JSONL plus a stats table.

  python3 ops/laya_dataset.py --stats
  python3 ops/laya_dataset.py --write data/laya/
"""
from __future__ import annotations
import argparse, csv, json, pathlib, random, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "laya"

VOICE_Q = {"type": "choice",
           "instructions": "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
           "criteria": ["on-voice", "hyped", "vague"]}

INTENT_Q = {"type": "choice",
            "instructions": "What is the intent of this reply from a prospect?",
            "criteria": ["positive interest", "asks a question", "not now", "stop contacting", "wrong person"]}

FIT_Q = {"type": "choice",
         "instructions": "Is this company a plausible sponsor for an independent Arabic dialect test bench?",
         "criteria": ["strong fit", "possible fit", "not a fit"]}

HYPE = re.compile(r"\b(revolutionary|game[- ]chang\w+|best[- ]in[- ]class|cutting[- ]edge|state[- ]of[- ]the[- ]art|"
                  r"world[- ]class|unleash\w*|transform\w*|breakthrough|supercharge\w*|next[- ]gen\w*)\b", re.I)
VAGUE = re.compile(r"\b(solution|platform|empower\w*|synerg\w*|leverage\w*|innovative|seamless\w*)\b", re.I)


def voice_label(text: str) -> str:
    if HYPE.search(text):
        return "hyped"
    if len(VAGUE.findall(text)) >= 2 and not re.search(r"\d", text):
        return "vague"
    return "on-voice"


def rows() -> list[dict]:
    out: list[dict] = []

    # 1. published voice: every post we wrote, labelled by the house rules
    for rel, key in (("data/linkedin.json", "posts"), ("data/x.json", "posts")):
        try:
            data = json.loads((ROOT / rel).read_text())
        except Exception:
            continue
        for e in data.get(key, []):
            t = (e.get("text") or "").strip()
            if len(t) < 60:
                continue
            out.append({"task": "voice", "state": t, "question": VOICE_Q,
                        "answer": voice_label(t), "source": f"{rel}:{e.get('at','')[:10]}"})

    # 2. replies: only real inbound replies, labelled by hand in the file below
    curated = ROOT / "data" / "laya" / "replies_curated.jsonl"
    if curated.exists():
        for line in curated.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            out.append({"task": "reply_intent", "state": r["text"], "question": INTENT_Q,
                        "answer": r["intent"], "source": "curated"})

    # 3. sponsor fit: company rows with the market signal that decides it
    try:
        comps = list(csv.DictReader(open(ROOT / "ops/reports/sponsors.csv", encoding="utf-8")))
    except Exception:
        comps = []
    for c in comps:
        state = f"{c.get('company','')} — {c.get('country','')} — {c.get('category','') or 'AI company'}"
        country = (c.get("country") or "").lower()
        cat = (c.get("category") or "").lower()
        if country in ("saudi arabia", "ksa", "saudi") and any(k in cat for k in ("arabic", "language", "speech", "ai")):
            label = "strong fit"
        elif country in ("uae", "qatar", "bahrain", "kuwait", "oman"):
            label = "possible fit"
        else:
            label = "not a fit"
        out.append({"task": "sponsor_fit", "state": state, "question": FIT_Q, "answer": label,
                    "source": "sponsors.csv"})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--write", default="")
    a = ap.parse_args()
    data = rows()
    by_task: dict[str, dict[str, int]] = {}
    for r in data:
        t = by_task.setdefault(r["task"], {"n": 0})
        t["n"] += 1
        t[r["answer"]] = t.get(r["answer"], 0) + 1

    print(f"labelled decisions available: {len(data)}\n")
    print(f"{'task':<16}{'n':>5}  distribution")
    for task, counts in by_task.items():
        dist = ", ".join(f"{k}={v}" for k, v in counts.items() if k != "n")
        print(f"{task:<16}{counts['n']:>5}  {dist}")

    # an honest readiness line, not a promise
    for task, counts in by_task.items():
        n = counts["n"]
        smallest = min((v for k, v in counts.items() if k != "n"), default=0)
        if n < 200 or smallest < 30:
            print(f"\n{task}: NOT trainable yet — {n} rows, smallest class {smallest}. "
                  f"needs >=200 rows and >=30 per class to be worth a fine-tune.")

    if a.write:
        dest = pathlib.Path(a.write if a.write.startswith("/") else ROOT / a.write)
        dest.mkdir(parents=True, exist_ok=True)
        random.seed(7)
        random.shuffle(data)
        cut = max(1, int(len(data) * 0.8))
        for name, chunk in (("train.jsonl", data[:cut]), ("val.jsonl", data[cut:])):
            with open(dest / name, "w", encoding="utf-8") as f:
                for r in chunk:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"\nwrote {cut} train + {len(data) - cut} val rows to {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
