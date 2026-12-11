#!/usr/bin/env python3
"""Turn the hand-curated replies into labelled rows: ask Laya, then log its answer WITH the truth.

This is the flywheel's first real turn. `ops/laya.py reply` logs a prediction with no truth; the
truth for these eight replies is already known, so they are logged as (state, laya, answer, verdict)
in one write instead of being labelled by hand later.
"""
import json, subprocess, sys, pathlib

repo = pathlib.Path("/home/euphoria/ayar")
sys.path.insert(0, str(repo / "ops"))
import laya  # noqa: E402

cur = [json.loads(l) for l in (repo / "data/laya/replies_curated.jsonl").read_text().splitlines() if l.strip()]
fb = repo / "ops/laya_feedback.py"
ok = wrong = fail = 0
for c in cur:
    text, truth = laya.plain(c["text"]), c["intent"]
    res = laya.ask(text, {"intent": {"type": "choice",
                                     "instructions": "What is the intent of this reply from a prospect?",
                                     "criteria": laya.REPLY_INTENTS}})
    a = (res.get("answers") or {}).get("intent", {})
    pred = a.get("choice")
    conf = a.get("answer_confidence")
    if not pred:
        print("no answer:", res.get("error") or res)
        fail += 1
        continue
    p = subprocess.run([sys.executable, str(fb), "log", "--task", "reply_intent", "--state", text,
                        "--laya", pred, "--answer", truth, "--decided-by", "curated",
                        "--direction", "inbound",
                        "--source", "laya_label_curated.py"], capture_output=True, text=True, timeout=120)
    line = (p.stdout + p.stderr).strip().splitlines()[:1]
    print(
        f"laya={pred:<18} truth={truth:<18} conf={conf if conf is None else round(conf, 2)} | "
        f"{line[0] if line else 'no output'}"
    )

    if pred == truth:
        ok += 1
    else:
        wrong += 1
print(f"\nlabelled {ok + wrong} rows: correct={ok} incorrect={wrong} unanswerable={fail}")
