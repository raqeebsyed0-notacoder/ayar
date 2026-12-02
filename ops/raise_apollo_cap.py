#!/usr/bin/env python3
"""Founder ruling: Apollo enrichment up to 40 a day, spent only on qualified, unsent targets."""
import json, pathlib, shutil, datetime, os, sys, re

PB = pathlib.Path("/home/euphoria/marqab/ops/sponsors-playbook.md")
s = PB.read_text()

s = s.replace("2. Search is free; enrichment is not. **Maximum 5 enrichments per run**, and only for companies that pass the fit test.",
              "2. Search is free; enrichment is not. **Maximum 40 enrichments per run** (Founder ruling 2026-12-03, raised from 5 so the 35 address-less rows can be worked). Spend them in rank order and never waste one:\n"
              "   - qualify first: Arabic AI, NLU, CPaaS, enterprise AI or government AI in KSA/GCC, with a hook already written in `sponsors.csv`;\n"
              "   - never enrich a company that already has a `contact_email`, is marked `contacted` or `do-not-solicit`, or appears in `data/apollo-prospects.json` with an address;\n"
              "   - one enrichment per target company per day, never a second attempt on a person who returned no email;\n"
              "   - stop at 20 credits remaining — below that, search only and say why;\n"
              "   - record the credit delta before and after, and require it to equal the number of addresses actually written.")
if "Maximum 40 enrichments per run" not in s:
    print("WARN playbook anchor missed")

HOME = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")
store = HOME / "cron/jobs.json"
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
os.environ.setdefault("HERMES_HOME", str(HOME))
import cron.jobs as cj

JOB = "f67146289ca1"
shutil.copy2(store, store.with_name(f"jobs.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-apollo40"))
job = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]
old = job["prompt"]
new = old.replace(
    "Four: enrich at most 5 new contacts with connectors__apollo__PEOPLE_ENRICHMENT, one credit each.",
    "Four: enrich at most 40 new contacts with connectors__apollo__PEOPLE_ENRICHMENT, one credit each (Founder ruling 2026-12-03, up from 5), and never waste one: rank the qualified rows by fit, enrich top-down, skip any company that already has a contact_email or is contacted or do-not-solicit, never enrich the same person twice, and stop at 20 credits remaining. Record the credit delta before and after and require it to equal the addresses actually written.")
new = new.replace(
    "Eight: report five lines: credits left, new accounts, enrichments, drafts, sends with message ids, blockers.",
    "Eight: report five lines: credits left, new accounts, enrichments spent, drafts, sends with message ids, blockers. Name the credit delta and the number of addresses that came back from it — a delta that does not match the addresses is a defect, not a rounding error.")
assert new != old, "cron prompt unchanged"
cj.update_job(JOB, {"prompt": new})
rb = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]["prompt"]
print("playbook 40:", "Maximum 40 enrichments per run" in s)
print("prompt 40:", "at most 40 new contacts" in rb)
print("no-waste rule:", "never waste one" in rb)
print("credit-delta rule:", "credit delta" in rb)
PB.write_text(s)
