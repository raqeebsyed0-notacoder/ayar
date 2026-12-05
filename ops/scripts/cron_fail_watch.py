#!/usr/bin/env python3
"""Ayar cron fail watch, 10 minutes.

Founder ruling 2026-12-05: a failing cron is never pushed to tomorrow. This pass detects a job
whose last run failed, prints it to the seat's bot chat on the spot, and reruns the job itself
when a rerun is safe. Jobs that spend credits or send mail/posts are named as needing a repair
lane and are never rerun blind, because a second send or a second enrichment is worse than a
late rerun.

State: ops/state/cron_fix.json {job_id: {failed_run_at, attempts, last_attempt_at}}.
Exit 0 always unless the watcher itself cannot read the registry.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

JOBS = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cron/jobs.json"
LANDED = "/home/euphoria/ayar/ops/state/cron_verified_landed.json"
STATE = "/home/euphoria/ayar/ops/state/cron_fix.json"
HERMES = "/home/euphoria/.local/bin/hermes"
WORKDIR = "/home/euphoria/ayar"

# Never rerun these blind: money, mail, or publish. They get a repair lane from the seat.
NO_AUTORERUN = {
    "f67146289ca1",  # Apollo: every run spends lead credits
    "953f52ec1658",  # revenue operator: sends mail
    "e663abb99d22",  # leads + engagement: posts
    "9de57b69c843",  # this watch's 3h sibling
}


def bad(job: dict) -> bool:
    st = job.get("last_status")
    if st == "delivery_failed":
        return str(job.get("deliver", "")).startswith(("telegram", "slack", "discord", "bot-chat"))
    return st in ("error", "failed")


def load(path: str, default):
    try:
        return json.loads(open(path).read())
    except Exception:  # noqa: BLE001
        return default


def main() -> int:
    try:
        jobs = json.loads(open(JOBS).read())["jobs"]
    except Exception as e:  # noqa: BLE001
        print(f"cron fail watch: registry unreadable: {e}")
        return 1

    landed = load(LANDED, {}).get(dt.date.today().isoformat(), {})
    state = load(STATE, {})
    now = dt.datetime.now(dt.timezone.utc)
    lines, seen = [], set()

    for job in jobs:
        jid = job.get("id")
        if not job.get("enabled") or not bad(job) or jid in landed:
            continue
        seen.add(jid)
        run_at = job.get("last_run_at") or ""
        entry = state.get(jid) or {}
        if entry.get("failed_run_at") != run_at:
            entry = {"failed_run_at": run_at, "attempts": 0}

        action = ""
        if entry.get("attempts", 0) >= 1:
            action = "rerun already fired for this failure; seat must repair"
        elif jid in NO_AUTORERUN:
            action = "spend or send job: NOT rerun blind, needs a repair lane"
        else:
            try:
                # `hermes cron run` is synchronous and blocks for the whole job. Launch it detached
                # in its own session so this watch returns at once and the run survives our exit.
                subprocess.Popen(
                    [HERMES, "cron", "run", jid],
                    cwd=WORKDIR,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                    env={**os.environ, "HERMES_HOME": "/home/euphoria/euphoria-v2/.hermes"},
                )
                entry["attempts"] = 1
                entry["last_attempt_at"] = now.isoformat()
                action = "rerun launched (detached)"
            except Exception as e:  # noqa: BLE001
                action = f"rerun failed to launch: {type(e).__name__}: {e}"

        state[jid] = entry
        err = (job.get("last_error") or job.get("last_delivery_error") or "").strip()
        lines.append(f"- {job.get('name')} [{jid}] {job.get('last_status')}: {err[:160]} -> {action}")

    for jid in list(state):
        if jid not in seen:
            del state[jid]

    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, STATE)

    if lines:
        print("🔴 Ayar cron failed (%s)" % dt.datetime.now().strftime("%H:%M"))
        print("\n".join(lines))
        print("Rule: fix and rerun now, not tomorrow. Diagnosis and repair go to a delegated lane; "
              "spend and send jobs are never rerun blind.")

    # An agent job with no skill pin improvises its method every run. That is a defect, not taste.
    unpinned = [j["name"] for j in jobs
                if j.get("enabled") and not j.get("no_agent") and not (j.get("skills") or [])]
    if unpinned:
        print("🟠 cron jobs with no skill pinned (%d): %s" % (len(unpinned), "; ".join(unpinned)))
        print("Rule: every agent cron and every delegated lane carries its skill pins.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
