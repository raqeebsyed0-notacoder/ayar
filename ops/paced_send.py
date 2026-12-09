#!/usr/bin/env python3
"""Send a queue of cold mails in paced batches: 5 sends, then a 20-minute break.

The Founder's ruling, 2026-12-03: never send the day's mail in one burst. Five, wait twenty
minutes, five again. This script owns the pacing so the agent does not have to stay alive for
an hour, and so a restart cannot lose the queue.

  # build today's queue first (one JSON object per line)
  # {"to": "cmo@mozn.sa", "subject": "...", "body_file": "ops/reports/mail-mozn.md", "company": "Mozn"}

  python3 ops/paced_send.py --queue data/queue/2026-12-03.jsonl --batch 5 --gap-min 20 --dry-run
  setsid nohup python3 ops/paced_send.py --queue data/queue/2026-12-03.jsonl \
      >> ops/logs/paced_send.log 2>&1 &

Stop rules: the first failed send ends the run (a bounce or a refusal is a signal, not noise), the
queue file is rewritten after every send so a restart resumes exactly where the pace stopped, and a
lock file prevents two senders from running at once. A stale lock (dead pid) is reclaimed.
"""
from __future__ import annotations
import argparse, json, os, pathlib, subprocess, sys, time, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATE = ROOT / "data/paced_send_state.json"
LOCK = ROOT / "data/paced_send.lock"
DEAD: set[str] = set()   # filled from data/bounces.json before the first burst
COOLING: dict[str, str] = {}  # temporary bounces: address -> retry_after date
MAIL = ROOT / "ops/mail.py"


def now() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg: str) -> None:
    print(f"[{now()}] {msg}", flush=True)


def acquire_lock() -> bool:
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip() or 0)
        except ValueError:
            pid = 0
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except OSError:
                alive = False
        if alive:
            log(f"another sender is running (pid {pid}); exiting")
            return False
        log(f"reclaiming a stale lock (pid {pid} is gone)")
    LOCK.write_text(str(os.getpid()))
    return True


def release_lock() -> None:
    try:
        if LOCK.exists() and LOCK.read_text().strip() == str(os.getpid()):
            LOCK.unlink()
    except OSError:
        pass


def read_queue(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def write_queue(path: pathlib.Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + ("\n" if rows else ""))
    tmp.replace(path)


def save_state(**kw) -> None:
    data = {}
    if STATE.exists():
        try:
            data = json.loads(STATE.read_text())
        except Exception:
            data = {}
    data.update(kw)
    data["updated_at"] = now()
    STATE.write_text(json.dumps(data, indent=1, ensure_ascii=False))


def dead_addresses() -> set[str]:
    """Every address a mail server has refused for good. Sending again burns the quota.

    Only `dead` and `blocked` are refused forever. A 4.x temporary delay keeps its address
    and is held until the cooling date passes, so a greylisted prospect is not written off.
    """
    global COOLING
    p = ROOT / "data/bounces.json"
    COOLING = {}
    if not p.exists():
        return set()
    try:
        data = json.loads(p.read_text())
    except Exception:
        return set()
    out: set[str] = set()
    for b in data.get("bounces", []):
        addr = (b.get("recipient") or "").strip().lower()
        if not addr:
            continue
        cls = b.get("class")
        if cls is None:                     # ledger written before classes existed
            cls = "dead" if (b.get("status") or "").startswith(("5.1.", "5.2.")) else "temporary"
        if cls == "temporary":
            COOLING[addr] = b.get("retry_after", "")
        else:
            out.add(addr)
    return out


def send(row: dict) -> tuple[bool, str]:
    to = str(row.get("to", "")).strip().lower()
    if to and to in DEAD:
        return False, f"{to} is a known dead address (data/bounces.json) — refusing to send"
    if to and to in COOLING:
        return False, f"{to} had a temporary bounce, cooling until {COOLING[to] or 'the retry window closes'}"
    cmd = [sys.executable, str(MAIL), "send", "--to", row["to"], "--subject", row["subject"]]
    if row.get("body_file"):
        cmd += ["--body-file", str((ROOT / row["body_file"]) if not str(row["body_file"]).startswith("/") else row["body_file"])]
    elif row.get("body"):
        cmd += ["--text", row["body"]]
    else:
        return False, "no body"
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    out = (p.stdout + p.stderr).strip()
    ok = p.returncode == 0 and "SENT via" in out
    return ok, out[-300:]


def sync_csv() -> None:
    """Write this run's sends back to sponsors.csv (channel, sender, date). Best effort."""
    try:
        import subprocess
        subprocess.run(["python3", str(ROOT / "ops/sync_send_status.py")],
                       cwd=ROOT, timeout=60, capture_output=True, text=True)
    except Exception as e:  # never let bookkeeping break the sender
        log(f"sync_send_status skipped: {e}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True, help="JSONL of {to, subject, body_file|body, company}")
    ap.add_argument("--batch", type=int, default=5, help="sends per burst")
    ap.add_argument("--gap-min", type=float, default=20.0, help="minutes to wait between bursts")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max", type=int, default=0, help="cap total sends this run (0 = whole queue)")
    a = ap.parse_args()

    q = pathlib.Path(a.queue) if str(a.queue).startswith("/") else ROOT / a.queue
    rows = read_queue(q)
    if not rows:
        log(f"queue empty or missing: {q}")
        return 1

    total = len(rows) if not a.max else min(a.max, len(rows))
    log(f"queue {q.name}: {len(rows)} rows; sending {total} in bursts of {a.batch} with a {a.gap_min:g} min gap")

    if a.dry_run:
        for i, row in enumerate(rows[:total]):
            burst = i // a.batch + 1
            log(f"  burst {burst} · {row.get('company') or row['to']} · {row['subject'][:60]}")
            if (i + 1) % a.batch == 0 and i + 1 < total:
                log(f"  --- gap {a.gap_min:g} min ---")
        return 0

    if not acquire_lock():
        return 2
    global DEAD
    DEAD = dead_addresses()
    if DEAD:
        log(f"{len(DEAD)} known dead address(es) will be refused, not retried")
    sent = failed = 0
    try:
        save_state(started_at=now(), queue=str(q), total=total, sent=0, failed=0, status="running")
        while rows and sent < total:
            burst = rows[:a.batch]
            for row in burst:
                ok, detail = send(row)
                if ok:
                    sent += 1
                    rows.remove(row)
                    write_queue(q, rows)
                    save_state(sent=sent, failed=failed, last_sent_to=row["to"], status="running")
                    log(f"sent {sent}/{total} -> {row['to']} ({row.get('company')})")
                else:
                    failed += 1
                    save_state(sent=sent, failed=failed, last_error=detail, status="stopped_on_failure")
                    log(f"FAILED -> {row['to']}: {detail}")
                    log("stopping the day: a bounce or refusal is a signal, not noise")
                    sync_csv()
                    return 3
                if sent >= total:
                    break
            if rows and sent < total:
                log(f"burst done ({sent}/{total}); waiting {a.gap_min:g} min")
                time.sleep(a.gap_min * 60)
        save_state(sent=sent, failed=failed, status="done", finished_at=now())
        log(f"finished: {sent} sent, {failed} failed, {len(rows)} left in the queue")
        sync_csv()
        return 0
    finally:
        release_lock()


if __name__ == "__main__":
    raise SystemExit(main())
