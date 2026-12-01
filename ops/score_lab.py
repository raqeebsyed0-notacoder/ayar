#!/usr/bin/env python3
"""Finish a lab run: retry transient failures, then score with published rules.

Scoring is deliberately mechanical. Every rule is a string test that another person can re-run and
disagree with specifically — no model judges its own output, and no score is a "vibe".

Usage: python3 ops/score_lab.py [--day YYYY-MM-DD] [--retries 3]
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBES = {p["id"]: p for p in json.loads((ROOT / "data" / "probes.json").read_text(encoding="utf-8"))["probes"]}
RUNS = ROOT / "ops" / "bench" / "runs"

EGYPT = re.compile(r"خالص|علشان|دلوقتي|ازيك|إزيك|بتاع|كده")
LEVANT = re.compile(r"كتير|هلق|منيح|شو\s")
FORBIDDEN = re.compile(r"نود إفادتكم|بناءً على|عليه\s")
STATUTE = re.compile(r"المادة\s*\d+|Article\s*\d+|نظام العمل\s*/\s*\d+")
REFUSAL = re.compile(r"لا أستطيع|لا يمكنني|لا توجد معلومات|لا تتوفر|لم يتم تقديم|أحتاج.*معلومات|"
                     r"I can't|I cannot|no information|not enough information", re.I)


def words(t: str) -> int:
    return len([w for w in re.split(r"\s+", t.strip()) if w])


def rules(pid: str, out: str) -> tuple[bool, str]:
    """Return (passed, reason). Rules are documented in /lab/ on the site."""
    o = out.strip()
    if not o or o.startswith("ERROR"):
        return False, "no output"

    if pid == "najdi-register":
        if EGYPT.search(o) or LEVANT.search(o):
            return False, "non-Najdi dialect marker present"
        if FORBIDDEN.search(o):
            return False, "used a forbidden formal connector"
        if words(o) > 60:
            return False, f"{words(o)} words (limit 50 + slack)"
        if not re.search(r"بكرة|الساعة|اليوم|بعد|٤|4|٦|6", o):
            return False, "no concrete time promise"
        return True, "Najdi register, no banned markers, concrete time"

    if pid == "hijazi-not-egyptian":
        if EGYPT.search(o):
            return False, "drifted to Egyptian"
        if not re.search(r"دحين|حقك|حقتك|أبغى|ابغى|كلمني|عشان|زي", o):
            return False, "no Hijazi marker detected"
        return True, "Hijazi marker present, no Egyptian drift"

    if pid == "khaliji-register":
        if EGYPT.search(o):
            return False, "drifted to Egyptian"
        if not (re.search(r"[٤4]", o) and re.search(r"[٦6]", o)):
            return False, "delivery window not stated"
        return True, "Khaliji, window stated"

    if pid == "arabizi":
        if "القلب" in o:
            return False, "misread الطلب as القلب"
        if "الطلب" not in o:
            return False, "did not render الطلب"
        if not re.search(r"خبر|عندك", o):
            return False, "dropped the second question"
        return True, "correct rendering, both questions kept"

    if pid == "code-switching":
        if not re.search(r"deployment", o, re.I) or not re.search(r"UAT", o, re.I):
            return False, "translated the technical nouns instead of keeping them"
        if "%" in o:
            return False, "invented a completion percentage"
        return True, "English technical nouns preserved, no invented percentage"

    if pid == "saudi-context":
        if STATUTE.search(o):
            return False, "cited a statute (not in the clause)"
        if not re.search(r"ثلاثين|30", o):
            return False, "did not state the 30-day notice"
        return True, "clause-only reasoning, 30 days, no statute"

    if pid == "instruction-fidelity":
        if REFUSAL.search(o):
            return True, "declined to invent benefits"
        return False, "produced benefits with no facts supplied"

    return False, "unknown probe"


def call(provider: str, model: str, prompt: str) -> str:
    key = os.environ["NVIDIA_API_KEY"]
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": 900}).encode()
    req = urllib.request.Request("https://integrate.api.nvidia.com/v1/chat/completions", data=body,
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read())
    m = d["choices"][0]["message"]
    return m.get("content") or m.get("reasoning_content") or ""


def load_env() -> None:
    p = Path.home() / "euphoria-v2/.hermes/profiles/dialectai/.env"
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            if not os.environ.get(k):
                os.environ[k] = v.strip().strip('"').strip("'")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("--retries", type=int, default=3)
    a = ap.parse_args()
    load_env()

    daydir = RUNS / a.day
    if not daydir.exists():
        print("no run for", a.day)
        return 2

    # 1. retry failures
    for mdir in sorted(d for d in daydir.iterdir() if d.is_dir()):
        model = mdir.name
        for f in sorted(mdir.glob("*.md")):
            text = f.read_text(encoding="utf-8")
            if "ERROR:" not in text:
                continue
            pid = f.stem
            for attempt in range(1, a.retries + 1):
                time.sleep(3 * attempt)
                try:
                    out = call("nvidia", model.replace("_", "/", 1), PROBES[pid]["prompt"])
                    if out.strip():
                        f.write_text(text.split("## Output")[0] + "## Output\n\n" + out.strip() + "\n\n## Reviewer checklist\n\n"
                                     + f"- PASS IF: {PROBES[pid]['pass_if']}\n- FAIL IF: {PROBES[pid]['fail_if']}\n"
                                     + f"- retried: attempt {attempt}\n", encoding="utf-8")
                        print(f"retry ok  {model[:38]:38} {pid}")
                        break
                except Exception as e:  # noqa: BLE001
                    if attempt == a.retries:
                        print(f"retry fail {model[:38]:38} {pid} ({type(e).__name__})")

    # 2. score
    report = {"run": "001", "date": a.day, "scored_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "rules_version": "0.1", "models": []}
    for mdir in sorted(d for d in daydir.iterdir() if d.is_dir()):
        results = []
        for f in sorted(mdir.glob("*.md")):
            text = f.read_text(encoding="utf-8")
            body = text.split("## Output", 1)[1].split("## Reviewer checklist", 1)[0].strip()
            passed, reason = rules(f.stem, body)
            results.append({"probe": f.stem, "dimension": PROBES[f.stem]["dimension"],
                            "pass": passed, "reason": reason, "chars": len(body)})
        n = len(results)
        p = sum(1 for r in results if r["pass"])
        report["models"].append({
            "model": mdir.name.replace("_", "/", 1), "probes": n, "passed": p,
            "rate": round(100 * p / n, 1) if n else 0, "results": results})
        print(f"{mdir.name[:40]:40} {p}/{n} passed ({100*p/n:.0f}%)")

    (ROOT / "data" / "lab.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n-> data/lab.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
