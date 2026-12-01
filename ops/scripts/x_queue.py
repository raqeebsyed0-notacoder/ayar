#!/usr/bin/env python3
"""Marqab X queue — tops up Postiz to the cadence limit for the next N days.

Limit comes from ops/scripts/cadence.py (one extra post every other day, capped).
Content comes from data/x_bank.json; a bank item is used at most once and never
duplicated into a day that already has it. Every action is read back from Postiz.

  python3 ops/scripts/x_queue.py plan      # show gaps, change nothing
  python3 ops/scripts/x_queue.py fill      # create the missing posts
"""
import json, os, subprocess, sys
from datetime import date, datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(BASE, "ops", "scripts"))
import cadence

BANK = os.path.join(BASE, "data", "x_bank.json")
RIYADH = timezone(timedelta(hours=3))
DAYS = 10


def postiz_posts():
    out = subprocess.run(["postiz", "posts:list"], capture_output=True, text=True,
                         timeout=90).stdout
    i = out.find("{")
    if i < 0:
        raise RuntimeError("postiz posts:list returned no JSON")
    data = json.loads(out[i:])
    return data["posts"] if isinstance(data, dict) else data


def existing_by_day(posts):
    by = {}
    for p in posts:
        d = p["publishDate"][:10]
        by.setdefault(d, []).append(p)
    return by


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    bank = json.load(open(BANK, encoding="utf-8"))
    integ = bank["integration"]
    slots = bank["slots_riyadh"]
    posts = postiz_posts()
    by = existing_by_day(posts)
    used = {p["content"].strip() for p in posts}
    spare = [b for b in bank["posts"] if b["text"].strip() not in used]

    today = date.today()
    plan = []
    for i in range(DAYS):
        day = today + timedelta(days=i)
        target = cadence.limit("x", day)
        have = len(by.get(day.isoformat(), []))
        need = max(0, target - have)
        if need:
            plan.append((day, target, have, need))

    print(f"cadence today={cadence.limit('x')} · spare bank items={len(spare)}")
    for day, target, have, need in plan:
        print(f"  {day} target={target} have={have} need={need}")
    if not plan:
        print("queue already at cadence — nothing to add")
        return 0

    if mode == "plan":
        print("plan only; run with 'fill' to create")
        return 0

    created = 0
    for day, target, have, need in plan:
        for k in range(need):
            if not spare:
                print("  bank exhausted — add more texts to data/x_bank.json")
                break
            slot = slots[(have + k) % len(slots)]
            hh, mm = slot.split(":")
            when = datetime(day.year, day.month, day.day, int(hh), int(mm), tzinfo=RIYADH)
            item = spare.pop(0)
            r = subprocess.run(["postiz", "posts:create", "-c", item["text"],
                                "-s", when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                                "-i", integ, "--settings", '{"who_can_reply_post":"everyone"}'],
                               capture_output=True, text=True, timeout=90)
            if r.returncode != 0:
                print(f"  FAILED {day} {slot}: {(r.stdout + r.stderr)[:160]}")
                continue
            created += 1
            print(f"  created {day} {slot}: {item['id']}")

    # read back, not trusting the create call
    by2 = existing_by_day(postiz_posts())
    print(f"created={created}")
    for i in range(DAYS):
        day = today + timedelta(days=i)
        got = len(by2.get(day.isoformat(), []))
        want = cadence.limit("x", day)
        flag = "ok" if got >= want else "SHORT"
        print(f"  verify {day}: {got}/{want} {flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
