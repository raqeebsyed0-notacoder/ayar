#!/usr/bin/env python3
"""Record the Founder's approval of the bilingual cold-mail copy (2026-12-03)."""
import json, pathlib, shutil, datetime, os, sys

tpl = pathlib.Path("/home/euphoria/marqab/ops/reports/mail-ab-en-v1.md")
body = tpl.read_text()
stamp = ("<!-- APPROVED by the Founder, 2026-12-03. Arabic first, then the English mirror. Use verbatim:\n"
         "     substitute only the person's name, the company and its one factual hook. Arabic is RTL — it is\n"
         "     set by ops/footer.py, never retyped by hand. No score or percentage that is not in data/. -->\n\n")
if "APPROVED by the Founder" not in body:
    tpl.write_text(stamp + body)
print("template stamped:", "APPROVED by the Founder" in tpl.read_text())

HOME = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")
store = HOME / "cron/jobs.json"
sys.path.insert(0, "/home/euphoria/euphoria-v2/.hermes/hermes-agent")
os.environ.setdefault("HERMES_HOME", str(HOME))
import cron.jobs as cj

JOB = "953f52ec1658"
bak = store.with_name(f"jobs.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-approved")
shutil.copy2(store, bak)
print("backup:", bak.name)

job = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]
old = job["prompt"]
add = (" The copy in ops/reports/mail-ab-en-v1.md is APPROVED by the Founder (2026-12-03): use it verbatim, "
       "substituting only the person's name, the company and its one factual hook from the sponsors.csv hook column.")
if "APPROVED by the Founder (2026-12-03)" not in old:
    old = old.rstrip() + add
    cj.update_job(JOB, {"prompt": old})
rb = [j for j in json.loads(store.read_text())["jobs"] if j["id"] == JOB][0]["prompt"]
print("prompt carries approval:", "APPROVED by the Founder (2026-12-03)" in rb, "| len", len(rb))
