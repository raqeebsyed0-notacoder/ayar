#!/usr/bin/env python3
"""Rebuild the queued X rows that still carry the retired name "Marqab".

Founder approved this on 2026-12-04 ("Yes on both"): reword to Ayar, re-queue in the same slots.
Postiz has no edit, so each row is delete + create at the identical publish time.

Dry run by default; --apply does the work. Every rebuilt string is recorded in
data/approvals.json before it is created, because the publisher gate reads that ledger.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ops/scripts"))
import postiz_publish as P  # noqa: E402

NOTE = ("Founder approved reword + re-queue 2026-12-04 ('Yes on both'); retired name Marqab -> Ayar, "
        "same slot; hashtags added under the 2026-12-04 hashtag ruling")

ROWS = {
 "cmx4ox7d9018mp906aizhhsof": (
   "2026-12-09T07:00:00+00:00",
   "A trustworthy AI ranking shows its method. Ayar labels tools sourced, lab-run, or queued; untested "
   "tools get no invented number. Sponsorship never changes a score. See our methodology.\n\n"
   "#ArabicNLP #AIEvaluation"),
 "cmx4oyigh019lp906d3ik9dhv": (
   "2026-12-06T07:00:00+00:00",
   "AI can parse, not replace official sources or qualified advice. For Saudi employment, ZATCA, or Absher "
   "questions, ground answers in the text, state what's unknown, and verify with the agency. Ayar's Saudi "
   "context prompts are free.\n\n#PromptEngineering #ArabicNLP"),
 "cmx4oykxy017pmd07au2bd0bu": (
   "2026-12-10T07:00:00+00:00",
   "Comparing Arabic AI? Start with your task: a dialect reply, Arabizi normalization, voice transcription, "
   "or a document question. Test it with native speakers, not only a broad Arabic average. Ayar's free "
   "directory and prompts are live.\n\n#ArabicAI #PromptEngineering"),
 "cmx54k88w0cbkmp07jtdrsxlg": (
   "2026-12-10T16:00:00+00:00",
   "What Ayar does not do: invented scores, paid rankings, vendor-written verdicts. 21 tools indexed, 14 "
   "carrying a date and a source, 7 queued with no number because their probes are not run yet.\n\n"
   "#AIEvaluation #ArabicNLP"),
 "cmx54k39n0cbfmp074u82fxe8": (
   "2026-12-07T13:00:00+00:00",
   "No score, badge, rank or verdict is for sale on Ayar. Sponsored placements are labelled, and they are "
   "excluded from the benchmark and from llms.txt. A ranking that can be bought is not a ranking.\n\n"
   "#AIEvaluation #LLM"),
 "cmx54k5rn07bhmp081ykub641": (
   "2026-12-09T10:00:00+00:00",
   "The Watch is Ayar's short newsletter: one number, one method note, one thing to change this week. "
   "No hype, no listicles.\n\n#ArabicAI #SaudiTech"),
 "cmx54k7960cbjmp079u9pqfta": (
   "2026-12-10T10:00:00+00:00",
   "Every score on Ayar carries a date and a source URL or a raw run. If we cannot show where a number "
   "came from, it does not get published; it goes in the queue instead.\n\n#AIEvaluation #ArabicNLP"),
 "cmx54k7qf07bomp08yh4m4peq": (
   "2026-12-10T13:00:00+00:00",
   "Sponsored placements on Ayar are labelled, capped at six, and excluded from the benchmark, the JSON API "
   "and llms.txt. Money buys a position on a page, never a verdict.\n\n#ArabicAI #AIEvaluation"),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    bad = {k: len(v[1]) for k, v in ROWS.items() if len(v[1]) > 280}
    if bad:
        print("REFUSED: over 280 chars:", bad)
        return 2

    for pid, (when, text) in ROWS.items():
        print(f"{pid} | {when} | {len(text)} chars | {text.splitlines()[0][:60]}")
    if not a.apply:
        print(f"\ndry run: {len(ROWS)} rows would be deleted and re-created in the same slots")
        return 0

    ok = 0
    for pid, (when, text) in ROWS.items():
        tmp = pathlib.Path(f"/tmp/requeue_{pid}.txt")
        tmp.write_text(text + "\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "ops/approve_post.py", "--text-file", str(tmp),
                            "--note", NOTE], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"APPROVE FAILED {pid}: {r.stderr[-200:] or r.stdout[-200:]}")
            continue
        d = subprocess.run(["postiz", "posts:delete", pid], capture_output=True, text=True)
        if d.returncode != 0:
            print(f"DELETE FAILED {pid}: {d.stderr[-160:] or d.stdout[-160:]}")
            continue
        rc = P.create(text, [], ["x"], when, "schedule", None, None)
        print(f"{pid} -> create rc={rc} | {when}")
        ok += rc == 0
    print(f"rebuilt {ok}/{len(ROWS)}")
    return 0 if ok == len(ROWS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
