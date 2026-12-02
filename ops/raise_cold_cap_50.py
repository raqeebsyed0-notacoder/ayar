#!/usr/bin/env python3
"""Founder ruling 2026-12-03: 50 cold mails a day, bilingual Arabic-first copy. Applies to code + the operator prompt."""
import json, pathlib, shutil, datetime, os, sys

HOME = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")
store = HOME / "cron/jobs.json"
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
os.environ.setdefault("HERMES_HOME", str(HOME))
import cron.jobs as cj

JOB = "953f52ec1658"
bak = store.with_name(f"jobs.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-cold50")
shutil.copy2(store, bak)
print("backup:", bak.name)

job = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]
old = job["prompt"]

new = old.replace(
    "pick up to fifteen new cold prospects today with verified role addresses, working through ops/reports/sponsors.csv in order and never re-contacting a company already marked contacted or do-not-solicit",
    "pick at least fifty new cold prospects today with verified addresses, working through ops/reports/sponsors.csv in order and never re-contacting a company already marked contacted or do-not-solicit. The Founder confirmed the Proton account is a year old and carries fifty a day, so fifty is the floor, not the ceiling")

new = new.replace(
    "Three: each message is 90 to 140 words with one specific observation, one question only they can answer, the founding line, the sponsor link and an opt out.",
    "Three: the copy follows ops/reports/mail-ab-en-v1.md, the Founder-reviewed bilingual template. Arabic first, then the English mirror separated by a line, each version 90 to 140 words. Structure: greet by name, one factual observation about their own product from the hook column, then ONE question only they can answer — their accuracy in Najdi or Gulf dialect and which independent party measured it — then Marqab in one sentence with the live counts read from data/tools.json and data/prompts.json, then the founding offer and the sponsor link, then an opt-out. Never state a score or a percentage that is not in data/. Subject line: short, one question, no marketing adjectives.")

new = new.replace(
    "After every five sends, run python3 ops/pipeline.py and stop if the failure count moved",
    "After every ten sends, run python3 ops/pipeline.py and stop the day if the failure count moved")

assert new != old
cj.update_job(JOB, {"prompt": new})
rb = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]["prompt"]
print("fifty in prompt:", "at least fifty new cold prospects" in rb)
print("bilingual rule:", "Arabic first, then the English mirror" in rb)
print("template named:", "mail-ab-en-v1.md" in rb)
print("len:", len(old), "->", len(rb))

# code cap
p = pathlib.Path("/home/euphoria/marqab/ops/pipeline.py")
s = p.read_text().replace(
    "COLD_PER_DAY = 15        # Founder ruling 2026-12-03: 15 new cold emails a day; one sender, always verified",
    "COLD_PER_DAY = 50        # Founder ruling 2026-12-03: 50 new cold emails a day (a year-old Proton account); one sender, always verified")
p.write_text(s)
print("pipeline cap:", [l for l in s.splitlines() if l.startswith("COLD_PER_DAY")][0])
