#!/usr/bin/env python3
"""Founder ruling 2026-12-03 (second): never send the day's mail in one burst — 5, then 20 minutes.

Moves the operator from 'send with ops/mail.py' to 'build a queue, launch the paced sender'.
"""
import json, pathlib, shutil, datetime, os, sys

HOME = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")
store = HOME / "cron/jobs.json"
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
os.environ.setdefault("HERMES_HOME", str(HOME))
import cron.jobs as cj

JOB = "953f52ec1658"
bak = store.with_name(f"jobs.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-pacing")
shutil.copy2(store, bak)
print("backup:", bak.name)

job = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]
old = job["prompt"]

pairs = [
    # 1) queue instead of a direct send
    ("and send it with python3 ops/mail.py send.",
     "and write the drafts into data/queue/$(date +%F).jsonl, one JSON object per line carrying to, "
     "subject, body_file and company. Then hand the queue to the paced sender and exit: "
     "setsid nohup python3 ops/paced_send.py --queue data/queue/$(date +%F).jsonl --batch 5 --gap-min 20 "
     ">> ops/logs/paced_send.log 2>&1 & Never call ops/mail.py send in a loop and never send the queue "
     "in one burst — five, then a twenty-minute break, is the rule."),
    # 2) stop rule now belongs to the sender
    ("Four: a delivery error, a bounce or a refusal means stop sending for the day and queue the rest for "
     "tomorrow; never retry in a loop and never switch transport.",
     "Four: the paced sender stops itself on the first failure and records it in "
     "data/paced_send_state.json. Read that file before you report. Never retry the same address the same "
     "day and never switch transport."),
    # 3) dedupe before queueing
    ("After every ten sends, run python3 ops/pipeline.py and stop the day if the failure count moved",
     "Before building the queue, run python3 ops/pipeline.py, honour its remaining-today figure, and drop "
     "any address already present in data/outreach.json or marked contacted or do-not-solicit"),
]
for a, b in pairs:
    if a not in old:
        print("MISSING FRAGMENT:", a[:70])
    old = old.replace(a, b)

assert old != job["prompt"]
cj.update_job(JOB, {"prompt": old})
rb = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]["prompt"]
print("paced sender named:", "ops/paced_send.py" in rb)
print("batch 5 gap 20:", "--batch 5 --gap-min 20" in rb)
print("no direct loop:", "Never call ops/mail.py send in a loop" in rb)
print("len:", len(job["prompt"]), "->", len(rb))
