#!/usr/bin/env python3
"""Ayar X queue — tops up Postiz to the cadence limit for the next N days.

Limit comes from ops/scripts/cadence.py (one extra post every other day, capped).
Content comes from data/x_bank.json; a bank item is used at most once and never
duplicated into a day that already has it. Every action is read back from Postiz.

  python3 ops/scripts/x_queue.py plan      # show gaps, change nothing
  python3 ops/scripts/x_queue.py fill      # create the missing posts
"""
import hashlib, json, os, re, subprocess, sys, unicodedata
from datetime import date, datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(BASE, "ops", "scripts"))
import cadence

BANK = os.path.join(BASE, "data", "x_bank.json")
APPROVALS = os.path.join(BASE, "data", "approvals.json")
RIYADH = timezone(timedelta(hours=3))
DAYS = 10


def _cmp(t):
    """Core copy for duplicate detection.

    X strips URLs out of the stored body and the queue may add hashtags, so comparing
    raw strings marks a text that is already queued as unused and the same post goes out
    twice. Compare NFKC text with URLs and hashtag runs removed, whitespace collapsed.
    """
    t = unicodedata.normalize("NFKC", t or "")
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"(?:^|\s)#[^\s#]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _approval_hash(t):
    # Same normalisation as ops/approve_post.py and ops/scripts/postiz_publish.py.
    return hashlib.sha256(" ".join((t or "").split()).encode()).hexdigest()


def approved_hashes():
    try:
        rows = json.load(open(APPROVALS, encoding="utf-8")).get("approved", [])
    except (OSError, ValueError):
        return set()
    return {r.get("sha256") for r in rows if r.get("sha256")}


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


def integ_of(p):
    return (p.get("integration") or {}).get("id") or p.get("integrationId")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    bank = json.load(open(BANK, encoding="utf-8"))
    integ = bank["integration"]
    slots = bank["slots_riyadh"]
    posts = [p for p in postiz_posts() if integ_of(p) == integ]
    by = existing_by_day(posts)
    used = {_cmp(p.get("content")) for p in posts}
    spare = [b for b in bank["posts"] if _cmp(b["text"]) not in used]
    approved = approved_hashes()
    tagged = [b for b in spare if "#" in b["text"]]
    eligible = [b for b in tagged if _approval_hash(b["text"]) in approved]

    today = date.today()
    plan = []
    for i in range(DAYS):
        day = today + timedelta(days=i)
        target = cadence.limit("x", day)
        have = len(by.get(day.isoformat(), []))
        need = max(0, target - have)
        if need:
            plan.append((day, target, have, need))

    print(f"cadence today={cadence.limit('x')} · spare bank items={len(spare)} · "
          f"tagged={len(tagged)} · approved+tagged={len(eligible)}")
    if spare:
        print(f"  bank gate: {len(spare) - len(tagged)} need hashtags, "
              f"{len(tagged) - len(eligible)} need an approval row")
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
            if not eligible:
                print(f"  STALL {day}: {need - k} slots need copy; no tagged+approved "
                      f"text left in data/x_bank.json ({len(spare)} spare, {len(tagged)} tagged, "
                      f"{len(eligible)} approved+tagged)")
                break
            slot = slots[(have + k) % len(slots)]
            hh, mm = slot.split(":")
            when = datetime(day.year, day.month, day.day, int(hh), int(mm), tzinfo=RIYADH)
            item = eligible.pop(0)
            problems = style_violations(item["text"]) + language_pair_gap([])
            if problems:
                print("REFUSED — copy style or language gap: " + "; ".join(problems)
                      + ". The house copy rules block this class, so fix the copy and repost.")
                break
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
    by2 = existing_by_day([p for p in postiz_posts() if integ_of(p) == integ])
    print(f"created={created}")
    short = 0
    for i in range(DAYS):
        day = today + timedelta(days=i)
        got = len(by2.get(day.isoformat(), []))
        want = cadence.limit("x", day)
        flag = "ok" if got >= want else "SHORT"
        short += 0 if got >= want else 1
        print(f"  verify {day}: {got}/{want} {flag}")
    return 3 if short else 0


if __name__ == "__main__":
    sys.exit(main())
