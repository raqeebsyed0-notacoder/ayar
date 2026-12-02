#!/usr/bin/env python3
"""Measure Laya before trusting it: labelled samples, two instruction phrasings, accuracy printed.

A decision model that "works" is not evidence. This runs the same labelled set through both
phrasings and prints accuracy + mean confidence, so the better prompt is chosen by measurement.

  python3 ops/laya_eval.py
"""
from __future__ import annotations
import json, sys, urllib.request

BASE = "http://127.0.0.1:8010"

REPLIES = [
    ("Thanks, this is interesting. Can you send the rate card and a call slot next week?", "asks a question"),
    ("We are not in a position to sponsor anything this quarter. Please follow up in Q2.", "not now"),
    ("Please remove me from this list.", "stop contacting"),
    ("Not the right person, I lead engineering. Our marketing team handles sponsorships.", "wrong person"),
    ("This is exactly the gap we keep hitting. What would the founding package include?", "positive interest"),
    ("Could you share one example of a dialect result you published?", "asks a question"),
    ("No thanks.", "stop contacting"),
    ("Keen. Send the details.", "positive interest"),
]

LABELS = ["positive interest", "asks a question", "not now", "stop contacting", "wrong person"]

VOICE = [
    ("Nothing clears 60% on the Arabic people actually speak. MSA leaderboards rank the models. They ignore Najdi, Hijazi, Khaliji.", "on-voice"),
    ("Revolutionary Arabic AI breakthrough that will transform everything!", "hyped"),
    ("We are the best in class platform for Arabic intelligence.", "hyped"),
    ("Three tools have a published dialect figure. The other thirteen stay Queued with no score.", "on-voice"),
    ("Our cutting-edge solution leverages state-of-the-art models.", "vague"),
    ("A missing number is information. A made-up number is a liability.", "on-voice"),
]

VOICE_LABELS = ["on-voice", "hyped", "vague"]

PROMPTS = {
    "v1": "What is the intent of this reply from a prospect?",
    "v2": ("Read the email reply below. Choose the one label that matches what the sender wants "
           "next: are they interested, asking something, pushing it to later, asking to stop, or "
           "the wrong person?"),
}


def ask(state: str, instructions: str, labels: list[str]) -> dict:
    body = {"state": state, "questions": {"q": {"type": "choice",
                                               "instructions": instructions,
                                               "criteria": labels}}}
    req = urllib.request.Request(BASE + "/v1/systemone", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        ans = json.loads(r.read()).get("answers", {}).get("q", {})
    return {"choice": ans.get("choice"), "conf": ans.get("answer_confidence", 0.0)}


def run(name: str, prompt: str, samples, labels) -> dict:
    hits, confs, wrong = 0, [], []
    for text, gold in samples:
        r = ask(text, prompt, labels)
        confs.append(r["conf"] or 0)
        if r["choice"] == gold:
            hits += 1
        else:
            wrong.append((gold, r["choice"], round(r["conf"] or 0, 2), text[:52]))
    return {"name": name, "accuracy": round(hits / len(samples), 3),
            "mean_conf": round(sum(confs) / len(confs), 3), "wrong": wrong, "n": len(samples)}


def main() -> int:
    try:
        with urllib.request.urlopen(BASE + "/health", timeout=10) as r:
            h = json.loads(r.read())
    except Exception as e:
        print(f"laya unreachable: {e}")
        return 1
    print(f"laya {h.get('status')} on {h.get('device')}\n")
    results = []
    for name, prompt in PROMPTS.items():
        results.append(run(name, prompt, REPLIES, LABELS))
    voice = run("voice", "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
                VOICE, VOICE_LABELS)
    results.append(voice)
    for r in results:
        print(f"{r['name']:>5}  accuracy {r['accuracy']:.2f}  mean confidence {r['mean_conf']:.2f}  n={r['n']}")
        for gold, got, c, text in r["wrong"][:4]:
            print(f"       miss: wanted {gold!r}, got {got!r} ({c}) :: {text}")
    print("\nmeasured, not assumed: pick the phrasing with the higher accuracy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
