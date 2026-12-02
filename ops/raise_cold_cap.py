#!/usr/bin/env python3
"""Raise the cold-send cap in the revenue operator's own prompt (Founder ruling 2026-12-03)."""
import json, pathlib, shutil, sys, datetime

HOME = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
import os
os.environ.setdefault("HERMES_HOME", str(HOME))
import cron.jobs as cj

JOB = "953f52ec1658"
store = HOME / "cron/jobs.json"
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
bak = store.with_name(f"jobs.json.bak-{stamp}-coldcap")
shutil.copy2(store, bak)
print("backup:", bak.name)

job = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]
old = job["prompt"]
new = old.replace(
    "pick at most one new cold prospect today with a verified role address",
    "pick up to fifteen new cold prospects today with verified role addresses, working through "
    "ops/reports/sponsors.csv in order and never re-contacting a company already marked contacted or do-not-solicit")
new = new.replace(
    "Four: a delivery error means stop and queue for tomorrow",
    "Four: a delivery error, a bounce or a refusal means stop sending for the day and queue the rest for "
    "tomorrow; never retry in a loop and never switch transport. After every five sends, run "
    "python3 ops/pipeline.py and stop if the failure count moved")
assert new != old, "no substitution happened"
cj.update_job(JOB, {"prompt": new})
readback = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]["prompt"]
print("fifteen in prompt:", "up to fifteen new cold prospects today" in readback)
print("stop rule in prompt:", "bounce or a refusal" in readback)
print("len old/new:", len(old), len(readback))
