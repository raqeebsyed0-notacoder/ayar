#!/usr/bin/env python3
"""Ayar escalation watch, two tiers.

Tier 1 pages the CEO seat (this profile) through the cron job's bot-chat delivery. Tier 2 pages
the Founder only when the fault is his to decide or when it has survived six hours unfixed, so he
is never the mediator for a fault the seat can close itself.

State lives in ops/state/escalations.json: {key: {first_seen, text, founder_gated, notified_at}}.
Resolved keys are dropped, so the file only ever holds live faults.

Prints the tier-1 block to stdout; the cron job delivers it to bot-chat. Founder pages go out
through ops/scripts/alert_founder.py and are rate-limited to one per issue per 12 hours.
Exit 0 on a clean run and on a reported fault; exit 1 only when the watcher itself broke.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

REPO = "/home/euphoria/ayar"
STATE = os.path.join(REPO, "ops/state/escalations.json")
JOBS = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cron/jobs.json"
LANDED = os.path.join(REPO, "ops/state/cron_verified_landed.json")
SITE = "https://ayar-orpin.vercel.app/"
FOUNDER_AGE_HOURS = 6
REPAGE_HOURS = 12


def run(cmd: list[str], timeout: int = 120) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=REPO)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:  # noqa: BLE001
        return 1, f"{type(e).__name__}: {e}"


def http_code(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return str(r.status)
    except Exception as e:  # noqa: BLE001
        code = getattr(e, "code", None)
        return str(code) if code else "000"


def check_site() -> list[dict]:
    code = http_code(SITE)
    if code != "200":
        return [{"key": "site", "text": f"site returned {code}", "founder_gated": False}]
    return []


def check_build() -> list[dict]:
    _, out = run(["python3", "ops/verify.py"], timeout=180)
    errs = ""
    first = out.splitlines()[0] if out else ""
    marker = "errors="
    if marker in first:
        errs = first.split(marker, 1)[1].split()[0].strip(",;")
    if errs and errs.isdigit() and int(errs) > 0:
        return [{"key": "build", "text": f"{errs} broken links in the live build",
                 "founder_gated": False}]
    return []


def check_crons() -> list[dict]:
    try:
        jobs = json.loads(open(JOBS).read())["jobs"]
    except Exception as e:  # noqa: BLE001
        return [{"key": "cron_state", "text": f"cron state unreadable: {e}", "founder_gated": False}]
    try:
        landed = json.loads(open(LANDED).read()).get(dt.date.today().isoformat(), {})
    except Exception:  # noqa: BLE001
        landed = {}

    def bad(j: dict) -> bool:
        st = j.get("last_status")
        if st == "delivery_failed":
            return str(j.get("deliver", "")).startswith(("telegram", "slack", "discord"))
        return st in ("error", "failed")

    return [{"key": f"cron:{j['id']}", "text": f"failing cron: {j['name']}"
             + (f" (streak {j.get('failure_streak')})" if j.get("failure_streak") else ""),
             "founder_gated": int(j.get("failure_streak") or 0) >= 2,
             "age_escalates": False}
            for j in jobs if j.get("enabled") and bad(j) and j.get("id") not in landed]


def check_mailbox() -> list[dict]:
    code, _ = run(["python3", "ops/mail.py", "whoami"], timeout=60)
    if code != 0:
        return [{"key": "mailbox", "text": "mailbox auth failed (Proton Bridge)", "founder_gated": True}]
    return []


def check_mailwatch() -> list[dict]:
    def active() -> bool:
        return run(["systemctl", "--user", "is-active", "--quiet", "ayar-mailwatch.service"],
                   timeout=20)[0] == 0

    if active():
        return []
    run(["systemctl", "--user", "restart", "ayar-mailwatch.service"], timeout=30)
    if active():
        return [{"key": "mailwatch", "text": "mail push was down; restarted it", "founder_gated": False}]
    return [{"key": "mailwatch", "text": "mail push is down and will not restart", "founder_gated": True}]


def load_state() -> dict:
    try:
        return json.loads(open(STATE).read())
    except Exception:  # noqa: BLE001
        return {}


def save_state(state: dict) -> None:
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def page_founder(issue: dict, age_h: float) -> None:
    title = "Ayar: " + issue["text"][:70]
    detail = (f"Open {age_h:.1f}h. The seat has been paged every run. "
              f"State: {STATE}. This repeats at most once per {REPAGE_HOURS}h.")
    decision = "Reply 'handled' if you will take it, or leave it to the seat."
    run(["python3", "ops/scripts/alert_founder.py", "--title", title, "--detail", detail,
         "--decision", decision], timeout=90)


def main() -> int:
    issues: list[dict] = []
    for fn in (check_site, check_build, check_crons, check_mailbox, check_mailwatch):
        try:
            issues.extend(fn())
        except Exception as e:  # noqa: BLE001
            issues.append({"key": f"watcher:{fn.__name__}",
                           "text": f"watcher check {fn.__name__} blew up: {type(e).__name__}: {e}",
                           "founder_gated": False})

    now = dt.datetime.now(dt.timezone.utc)
    state = load_state()
    lines, seen = [], set()
    for it in issues:
        seen.add(it["key"])
        entry = state.get(it["key"]) or {"first_seen": now.isoformat(), "notified_at": None}
        entry.update({"text": it["text"], "founder_gated": it["founder_gated"]})
        first = dt.datetime.fromisoformat(entry["first_seen"])
        age_h = (now - first).total_seconds() / 3600
        entry["age_hours"] = round(age_h, 1)
        urgent = it["founder_gated"] or (age_h >= FOUNDER_AGE_HOURS and it.get("age_escalates", True))
        if urgent:
            last = entry.get("notified_at")
            if not last or (now - dt.datetime.fromisoformat(last)).total_seconds() / 3600 >= REPAGE_HOURS:
                page_founder(it, age_h)
                entry["notified_at"] = now.isoformat()
        state[it["key"]] = entry
        stamp = f" ({age_h:.0f}h)" if age_h >= 1 else ""
        lines.append(f"- {it['text']}{stamp}")

    for key in list(state):
        if key not in seen:
            del state[key]
    save_state(state)

    if lines:
        print("🔴 Ayar needs attention (%s)" % dt.datetime.now().strftime("%H:%M"))
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
