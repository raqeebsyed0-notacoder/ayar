#!/usr/bin/env python3
"""Daily LinkedIn outreach: find a decision-maker at each unworked target, send one invite with a note.

The Founder's question is one sentence, the same one the mail asks: how do you measure your accuracy
in Najdi, and who measured it independently? Nothing else is said, nothing is sold.

  python3 ops/linkedin_outreach.py --limit 5 [--dry-run]

Reads:   ops/reports/sponsors.csv (companies with an address, not yet contacted)
Writes:  data/linkedin.json via linkedin_bot.py (connections list), ops/logs/linkedin_outreach.log

Rules: only second-degree profiles (a free Connect control exists), never a role account, never a
person already in data/linkedin.json, at most --limit invites a day. LinkedIn flags burst invites.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import subprocess
import sys
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
BOT = ROOT / "ops/scripts/linkedin_bot.py"
PY = "/usr/bin/python3"          # the interpreter that carries playwright on this host
LOG = ROOT / "ops/logs/linkedin_outreach.log"
LEDGER = ROOT / "data/linkedin.json"

NOTE = ("مرحباً {first}، أنا من عيار، منصة اختبار مستقلة للعربية التي يتحدثها الناس فعلًا. "
        "سؤالي واحد: كيف تقيسون دقتكم في اللهجة النجدية، ومن قاسها لكم من جهة مستقلة؟")

        # The house copy rules live in ops/scripts so every publisher applies the same ones.
sys.path.insert(0, str(ROOT / "ops" / "scripts"))
from copy_rules import style_violations, language_pair_gap  # noqa: E402


def log(msg: str) -> None:
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def known_people() -> set[str]:
    try:
        return {c["person"].rstrip("/") for c in json.loads(LEDGER.read_text())["connections"]}
    except Exception:
        return set()


def targets(limit: int) -> list[str]:
    rows = list(csv.DictReader(open(ROOT / "ops/reports/sponsors.csv", encoding="utf-8")))
    out, seen = [], set()
    for r in rows:
        co = (r.get("company") or "").strip()
        st = (r.get("status") or "").lower()
        if not co or co.lower() in seen:
            continue
        if st in ("contacted", "do-not-solicit") or st.startswith("rejected") or "bounced" in st:
            continue
        seen.add(co.lower())
        out.append(co)
        if len(out) >= limit:
            break
    return out


def find(company: str) -> list[dict]:
    r = subprocess.run([PY, str(BOT), "find-people", "--company", company, "--limit", "6"],
                       capture_output=True, text=True, timeout=180, cwd=ROOT)
    try:
        return json.loads(r.stdout[r.stdout.find("["):]) if "[" in r.stdout else []
    except Exception:
        return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    done = known_people()
    sent = 0
    for company in targets(a.limit * 2):
        if sent >= a.limit:
            break
        people = find(company)
        pick = None
        for p in people:
            text = p.get("text", "")
            if "• 2nd" not in text or "Connect" not in text:
                continue
            if p["url"].rstrip("/") in done:
                continue
            if not re.search(r"\b(CEO|Founder|Co-Founder|CTO|Chief|Head|Director|VP|Manager|Lead)\b", text, re.I):
                continue
            pick = p
            break
        if not pick:
            log(f"no free-connect decision maker found: {company}")
            continue
        first = pick["text"].split("•")[0].strip().split(" ")[0]
        note = NOTE.format(first=first, company=company)
        if len(note) > 300:
            note = note[:297] + "…"
        problems = style_violations(note) + language_pair_gap([])
        if problems:
            print("REFUSED — copy style or language gap: " + "; ".join(problems)
                  + ". The house copy rules block this class, so fix the copy and repost.")
            return 4
        if a.dry_run:
            log(f"DRY would invite {first} at {company}: {pick['url']}")
            sent += 1
            continue
        r = subprocess.run([PY, str(BOT), "connect", "--person", pick["url"], "--note", note],
                           capture_output=True, text=True, timeout=240, cwd=ROOT)
        ok = "SENT" in r.stdout
        log(f"{'SENT' if ok else 'FAIL'} invite {first} at {company} -> {pick['url']} | {r.stdout.strip()[:90]}")
        if ok:
            done.add(pick["url"].rstrip("/"))
            sent += 1
    log(f"done: {sent} invite(s) this run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
