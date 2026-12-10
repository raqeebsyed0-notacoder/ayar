#!/usr/bin/env python3
"""Reconcile sponsors.csv send_status from the authoritative outreach log.

Every successful Proton send is recorded in data/outreach.json (provider=proton, ok=true).
The paced sender writes that log but does not touch the CSV, so a contact can be mailed and
still read "not sent" in the sheet. This maps each logged send back onto its company row and
writes channel, sender and date, exactly as the operating contract requires:

    sent 2026-12-09 via proton · id <...> · sender raqeeb@euphoriaexperiences.com

Idempotent: a row whose send_status already starts with "sent" is left alone, so re-running
after a later burst catches only the new sends. Run it any time; safe to cron.

  python3 ops/sync_send_status.py [--dry-run]
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "ops/reports/sponsors.csv"
OUTREACH = ROOT / "data/outreach.json"
SENDER = "raqeeb@euphoriaexperiences.com"
PRE_CONTACT = {"new", "drafted", "needs contact", "address-harvested",
               "apollo-sourced", "apollo-enriched"}


def latest_sends() -> dict[str, dict]:
    log = json.loads(OUTREACH.read_text(encoding="utf-8"))
    best: dict[str, dict] = {}
    for e in log:
        if not e.get("ok") or (e.get("provider") or "").lower() != "proton":
            continue
        to = e["to"][0] if isinstance(e.get("to"), list) and e["to"] else e.get("to")
        if not to or "euphoriaexperiences.com" in str(to).lower():
            continue
        to = str(to).strip().lower()
        when = str(e.get("sent_at") or "")[:10]
        if not when:
            continue
        if to not in best or when > best[to]["when"]:
            best[to] = {"when": when, "id": (e.get("message_id") or "").strip()}
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    sends = latest_sends()
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    fields = list(rows[0].keys())
    changed = 0
    for r in rows:
        em = (r.get("contact_email") or "").strip().lower()
        if em not in sends:
            continue
        cur = (r.get("send_status") or "").strip()
        s = sends[em]
        if cur.lower().startswith("sent"):
            # a follow-up to an already-contacted company: append, never rewrite the first date
            if f"follow-up sent {s['when']}" in cur:
                continue
            first_date = cur.split("sent ")[-1][:10] if "sent " in cur else ""
            if s["when"] > first_date:
                r["send_status"] = cur + (f" · follow-up sent {s['when']} via proton · id {s['id']} · sender {SENDER}")
                if (r.get("status") or "").strip().lower() in PRE_CONTACT:
                    r["status"] = "contacted"
                changed += 1
                print(f"  {r['company']:<22} <- follow-up {s['when']} ({em})")
            continue
        new_status = f"sent {s['when']} via proton · id {s['id']} · sender {SENDER}"
        print(f"  {r['company']:<22} <- {s['when']} ({em})")
        r["send_status"] = new_status
        if (r.get("status") or "").strip().lower() in PRE_CONTACT:
            r["status"] = "contacted"
        changed += 1

    print(f"rows to update: {changed}")
    if a.dry_run or not changed:
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(CSV_PATH, CSV_PATH.with_suffix(f".csv.bak-{stamp}"))
    tmp = CSV_PATH.with_suffix(".csv.tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(CSV_PATH)
    print(f"wrote {CSV_PATH} ({changed} rows updated, backup .bak-{stamp})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
