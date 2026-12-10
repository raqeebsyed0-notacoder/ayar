#!/usr/bin/env python3
"""Continue the calendar series: render the next day onto the next design and schedule it.

  python3 ops/social/calendar_series.py            # one step, for the daily cron
  python3 ops/social/calendar_series.py --dry-run

Rotation is 01 -> 02 -> 03 by post, not by calendar day, so the account keeps one identity
while the layout changes. The first step is the first calendar day that does not already have
a post on its date.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = ROOT / "data" / "social" / "plan.json"
STATE = ROOT / "data" / "social" / "rotation.json"
POSTED = ROOT / "data" / "social" / "posted.json"
ORDER = ["01", "02", "03"]
VAULT = {"01": "01-paper", "02": "02-photo", "03": "03-split"}


def load(p: pathlib.Path, default: dict) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def _queue_has_day(date_iso: str) -> bool:
    """The Postiz queue is a second engine; a date it already holds cannot take a second post."""
    return _slot_taken(date_iso[:16], "")


def _slot_taken(when_iso: str, provider: str) -> bool:
    """True when a row already sits at this exact minute (and provider, when given).

    A re-run of a failed job used to add a second card to a slot that already held one,
    because the day-level helper was written and never called. Guard at the slot.
    """
    try:
        r = subprocess.run(["postiz", "posts:list"], capture_output=True, text=True, timeout=90)
        t = r.stdout or ""
        i = t.find("{")
        if i < 0:
            return False
        rows = json.loads(t[i:]).get("posts") or []
        for p in rows:
            if (p.get("publishDate") or "")[:16] != when_iso[:16]:
                continue
            prov = (p.get("integration") or {}).get("providerIdentifier") or ""
            if not provider or prov == provider:
                return True
        return False
    except Exception:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    rot = load(STATE, {})
    posted = load(POSTED, {})
    from datetime import date
    today_r = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
    start = (today_r - date.fromisoformat(plan["start"])).days + 2

    day = start
    while day in posted or str(day) in rot:
        day += 1
    if day > len(plan["days"]):
        print(f"END OF CALENDAR at day {day} of {len(plan['days'])}")
        return 0

    design = ORDER[(day - 3) % 3]
    print(f"next day={day} {plan['days'][day-1]['date']} design={design}")
    if a.dry_run:
        return 0

    r = subprocess.run([sys.executable, str(HERE / "calendar_render.py"),
                        "--day", str(day), "--design", design],
                       capture_output=True, text=True, timeout=420, cwd=str(ROOT))
    print(r.stdout.strip()[-400:] or r.stderr[-400:])
    if r.returncode != 0:
        if r.stderr.strip():
            print("render stderr: " + r.stderr.strip()[-400:])
        print(f"STALL: render failed for day {day} (exit {r.returncode})")
        return r.returncode

    ar = ROOT / "ops" / "brand" / "social" / "out" / f"{VAULT[design]}-cal-day{day:02d}-ar.png"
    en = ROOT / "ops" / "brand" / "social" / "out" / f"{VAULT[design]}-cal-day{day:02d}-en.png"
    floor = PLAN.stat().st_mtime
    if ar.exists() and en.exists() and ar.stat().st_mtime >= floor and en.stat().st_mtime >= floor:
        print(f"reuse existing card for day {day} (render newer than plan)")
    else:
        r = subprocess.run([sys.executable, str(HERE / "calendar_render.py"),
                            "--day", str(day), "--design", design],
                           capture_output=True, text=True, timeout=420, cwd=str(ROOT))
        print(r.stdout.strip()[-400:] or r.stderr[-400:])
        if r.returncode != 0:
            if r.stderr.strip():
                print("render stderr: " + r.stderr.strip()[-400:])
            print(f"STALL: render failed for day {day} (exit {r.returncode})")
            return r.returncode
    day_entry = plan["days"][day - 1]
    when_dt = datetime.fromisoformat(day_entry["date"] + "T04:00:00+00:00")
    if when_dt <= datetime.now(timezone.utc):
        print(f"STALL: day {day} plan date {day_entry['date']} is in the past; not scheduling")
        return 3
    when = when_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if _slot_taken(when, "linkedin"):
        print(f"STALL: day {day} slot {when} (linkedin) is already taken; ledger and queue disagree")
        return 3
    p = subprocess.run([sys.executable, str(ROOT / "ops" / "scripts" / "postiz_publish.py"),
                        "--text-file", str(ROOT / "data" / "social" / f"cal-day{day:02d}.txt"),
                        "--media", str(ar.relative_to(ROOT)) + "," + str(en.relative_to(ROOT)),
                        "--platforms", "linkedin", "--type", "schedule", "--when", when,
                        "--allow-duplicate"],
                       capture_output=True, text=True, timeout=240, cwd=str(ROOT))
    print(p.stdout.strip()[-400:] or p.stderr[-300:])
    if p.returncode != 0:
        # Fail loudly: the publisher's traceback goes to stderr and was discarded
        # whenever stdout was non-empty, hiding the cause behind the approval line.
        if p.stderr.strip():
            print("publisher stderr: " + p.stderr.strip()[-600:])
        # The render step already wrote this day into rotation.json, and the skip
        # test reads rotation — a failed schedule would silently skip the day
        # forever. Roll the entry back so the next run retries it.
        rot_now = load(STATE, {})
        if str(day) in rot_now:
            del rot_now[str(day)]
            STATE.write_text(json.dumps(rot_now, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"STALL: day {day} rendered but NOT scheduled (publisher exit {p.returncode}); rotation entry rolled back for retry")
    if p.returncode == 0:
        rot[str(day)] = {"design": design, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        STATE.write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
        posted[str(day)] = {"design": design, "at": when}
        POSTED.write_text(json.dumps(posted, ensure_ascii=False, indent=1), encoding="utf-8")
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
