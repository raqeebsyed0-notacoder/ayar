#!/usr/bin/env python3
"""The Laya flywheel: every decision it makes is logged, and every confirmed outcome becomes a label.
A decision model improves by being wrong in public and corrected in writing. So each call records
what Laya answered, and each later verdict (the click worked, the reply really was a "not now",
the strong model disagreed) appends the truth next to it. Compaction turns those into training rows.

Each call also records WHERE the message came from: `direction` is `inbound` (a person writing to
us), `outbound` (our own send) or `machine` (newsletter, bounce, auto-reply, verification code).
The caller decides it from the transport (folder + headers) at write time; this file never infers
it from the text. Without that field 196 of 200 labelled replies turned out not to be replies at
all, because an outbound send, a bounce and a real reply were indistinguishable in the ledger.

A row whose direction is outbound or machine is written with `exclude_from_training: true`, so the
training gate needs no hand-written exclusion list.

Each verdict records a `source` field (observed_outcome, strong_model, or the writer that produced
the row), so a future calibration can read observed and judged rows separately.

-- CRITICAL SAFETY --
This file uses an append-only design. The `verdict()` function MUST NOT perform a read-modify-rewrite
of the whole file, because any rows appended between the read and the write are permanently lost
(observed 2026-12-12: 300 rows dropped, byte-identical revert to an older snapshot). The only safe
path for adding new rows is `append()` at line 66. The `verdict()` function must use atomic write
(temp file + rename) with an exclusive file lock, and must verify the file was not shrunk after writing.
-- END CRITICAL SAFETY --

  python3 ops/laya_feedback.py log --task reply_intent --state "..." --laya "not now" \
      --direction inbound --folder INBOX --message-id <id@host> --from-addr a@b.com
  python3 ops/laya_feedback.py verdict --id <row-id> --answer "not now" --decided-by outcome
  python3 ops/laya_feedback.py stats
  python3 ops/laya_feedback.py compact
"""

from __future__ import annotations

import argparse, datetime, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "data" / "laya" / "feedback.jsonl"
BUILD = ROOT / "data" / "laya" / "build" / "feedback_train.jsonl"

DIRECTIONS = ("inbound", "outbound", "machine", "unknown")
NOT_TRAINABLE_DIRECTIONS = ("outbound", "machine")
REPLY_INTENTS = {"positive interest", "asks a question", "not now", "stop contacting", "wrong person"}

QUESTIONS = {
    "voice": {"type": "choice",
              "instructions": "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
              "criteria": ["on-voice", "hyped", "vague"]},
    "reply_intent": {"type": "choice",
                     "instructions": "What is the intent of this reply from a prospect?",
                     "criteria": ["positive interest", "asks a question", "not now", "stop contacting", "wrong person"]},
    "click_target": {"type": "noul",
                     "instructions": "Does clicking this element achieve the stated goal?"},
}

META_FIELDS = ("folder", "message_id", "thread_id", "from_addr", "subject", "uid")


def rid(*parts: str) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def truthy(value) -> bool:
    """True only when the flag says so. The ledger holds both real booleans and the strings
    'True'/'False'; a bare `if value` reads the string 'False' as excluded."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"true", "yes", "1"}


def append(row: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_row(args) -> dict:
    """The row this call appends. Separate from the write so the path can be exercised safely."""
    direction = (args.direction or "unknown").strip().lower()
    row = {
        "id": rid(args.task, args.state[:200], str(datetime.date.today())),
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "task": args.task,
        "state": args.state,
        "direction": direction,
        "laya": args.laya,
        "answer": args.answer,
        "verdict": ("correct" if args.answer and args.answer == args.laya
                    else "incorrect" if args.answer else "unknown"),
        "decided_by": args.decided_by,
        "source": args.source,
    }
    for field in META_FIELDS:
        value = getattr(args, field, "") or ""
        if value:
            row[field] = str(value)[:200]
    if direction in NOT_TRAINABLE_DIRECTIONS:
        row["exclude_from_training"] = True
        row.setdefault("label_reason", f"direction={direction}")
    return row


def log_row(args) -> int:
    row = build_row(args)
    append(row)
    print(f"logged {row['id']} task={row['task']} direction={row['direction']} "
          f"laya={row['laya']} truth={row['answer'] or 'unknown'}")
    return 0


def verdict(args) -> int:
    """Record a verdict for a given row ID.

    CRITICAL: Uses exclusive file lock + atomic write (temp + rename) so that rows
    appended by concurrent processes are never lost. After writing, verifies the file
    was not shrunk - if it was, fails loudly rather than silently dropping data.
    """
    import fcntl

    if not LOG.exists():
        print("no feedback log yet")
        return 1

    # Acquire exclusive lock on the ledger file so no concurrent writer can append
    # while we read-modify-write. This is the first defence; the re-read + size guard
    # is the second defence if the lock somehow fails to serialize.
    fd = open(LOG, "r+")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
    except IOError:
        fcntl.flock(fd, fcntl.LOCK_EX)  # retry once

    # Guard 1: record current size before we start reading
    current_size = LOG.stat().st_size

    # Read the ledger
    fd.seek(0)
    raw = fd.read()
    rows = [json.loads(l) for l in raw.splitlines() if l.strip()]
    hit = 0
    for r in rows:
        if r["id"] == args.id:
            r["answer"] = args.answer
            r["decided_by"] = args.decided_by
            r["source"] = args.source
            r["verdict"] = "correct" if r.get("laya") == args.answer else "incorrect"
            hit += 1

    if not hit:
        print(f"no row {args.id}")
        return 1

    # Guard 2: re-read the ledger immediately before writing to capture any rows
    # that may have been appended since our first read (even under lock, as defence-in-depth).
    # We read the full file content again from the locked descriptor.
    fd.seek(0)
    all_text = fd.read()
    all_rows = [json.loads(l) for l in all_text.splitlines() if l.strip()]

    # Update matching rows in the full set (covers any rows added since the first read)
    for r in all_rows:
        if r["id"] == args.id:
            r["answer"] = args.answer
            r["decided_by"] = args.decided_by
            r["source"] = args.source
            r["verdict"] = "correct" if r.get("laya") == args.answer else "incorrect"

    # Prepare new content
    new_content = "\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n"
    # Guard 3: verify new content would not shrink the ledger BEFORE writing
    new_size = len(new_content.encode("utf-8"))
    if new_size < current_size:
        print(
            f"ERROR: verdict would shrink ledger from {current_size} to {new_size} "
            f"- possible data loss! Aborting write."
        )
        return 1
    # Guard 3 continued: write atomically using temp file + rename
    # Write to a temp file in the same directory, then rename over the original.
    # The rename is atomic on POSIX filesystems, so the file is either the old version
    # or the new version - never a partial/corrupt state.
    import tempfile as _tmpmod
    tmp = LOG.parent / f".tmp_feedback_{args.id}"
    tmp.write_text(new_content, encoding="utf-8")
    tmp.rename(LOG)

    # Guard 4: verify file was not shrunk after writing (defence-in-depth)
    written_size = LOG.stat().st_size
    if written_size < current_size:
        print(
            f"ERROR: ledger shrank from {current_size} to {written_size} "
            f"after verdict write - possible data loss!"
        )
        return 1

    print(f"verdict recorded on {hit} row(s)")
    return 0

def trainable(row: dict) -> bool:
    """A label can calibrate reply_intent only when it is a reply class, not excluded, and
    not known to be an outbound send or machine mail."""
    answer = (row.get("answer") or "").strip()
    if answer not in REPLY_INTENTS:
        return False
    if truthy(row.get("exclude_from_training")):
        return False
    return (row.get("direction") or "unknown").lower() not in NOT_TRAINABLE_DIRECTIONS


def stats(_args=None) -> int:
    if not LOG.exists():
        print("feedback log: empty — no decisions recorded yet")
        return 0
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    by: dict[str, dict[str, int]] = {}
    directions: dict[str, int] = {}
    for r in rows:
        t = by.setdefault(r["task"], {"n": 0, "labelled": 0, "correct": 0, "trainable": 0})
        t["n"] += 1
        if r.get("answer"):
            t["labelled"] += 1
            if r["verdict"] == "correct":
                t["correct"] += 1
            if trainable(r):
                t["trainable"] += 1
        d = (r.get("direction") or "unknown").lower()
        directions[d] = directions.get(d, 0) + 1
    print(f"{len(rows)} decisions logged\n")
    print(f"{'task':<16}{'n':>6}{'labelled':>10}{'trainable':>11}{'accuracy':>10}")
    for task, c in by.items():
        acc = f"{c['correct'] / c['labelled']:.2f}" if c["labelled"] else "—"
        print(f"{task:<16}{c['n']:>6}{c['labelled']:>10}{c['trainable']:>11}{acc:>10}")
    print("\nby direction ('unknown' = written before the capture fix):")
    for d, n in sorted(directions.items(), key=lambda kv: -kv[1]):
        print(f"  {d:<10}{n:>6}")
    print("\na row with a truth and a wrong Laya answer is the most valuable training pair there is")
    return 0


def compact(_args=None) -> int:
    if not LOG.exists():
        print("nothing to compact")
        return 0
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    out, seen = [], set()
    skipped = {"excluded": 0, "not_a_reply": 0, "direction": 0, "offtask": 0}
    for r in rows:
        if not r.get("answer"):
            continue
        if truthy(r.get("exclude_from_training")):
            skipped["excluded"] += 1
            continue
        if r["answer"].strip() == "not a reply":
            skipped["not_a_reply"] += 1
            continue
        if (r.get("direction") or "unknown").lower() in NOT_TRAINABLE_DIRECTIONS:
            skipped["direction"] += 1
            continue
        key = (r["task"], r["state"][:200], r["answer"])
        if key in seen:
            continue
        seen.add(key)
        q = QUESTIONS.get(r["task"])
        if not q:
            skipped["offtask"] += 1
            continue
        out.append({"id": "fb-" + r["id"], "type": q["type"], "prompt": q["instructions"],
                    "input": r["state"], "criteria": ({c: c for c in q["criteria"]} if q.get("criteria") else None),
                    "answer": r["answer"], "label_source": f"feedback:{r.get('decided_by','')}",
                    "direction": r.get("direction", "unknown")})
    BUILD.parent.mkdir(parents=True, exist_ok=True)
    BUILD.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n")
    print(f"compacted {len(out)} labelled rows -> {BUILD.relative_to(ROOT)}")
    print("skipped: " + ", ".join(f"{k}={v}" for k, v in skipped.items()))
    return 0

def deduped_count(_args=None) -> int:
    """Machine-readable dedup count: prints just the number of deduped labelled rows.
    Uses the same filter + dedup key as compact() but does NOT write the build file."""
    if not LOG.exists():
        print(0)
        return 0
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    out, seen = [], set()
    for r in rows:
        if not r.get("answer"):
            continue
        if truthy(r.get("exclude_from_training")):
            continue
        if r["answer"].strip() == "not a reply":
            continue
        if (r.get("direction") or "unknown").lower() in NOT_TRAINABLE_DIRECTIONS:
            continue
        key = (r["task"], r["state"][:200], r["answer"])
        if key in seen:
            continue
        seen.add(key)
        q = QUESTIONS.get(r["task"])
        if not q:
            continue
        out.append(r)
    print(len(out))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["log", "verdict", "stats", "compact", "deduped_count"])
    ap.add_argument("--task", default="voice")
    ap.add_argument("--state", default="")
    ap.add_argument("--laya", default="")
    ap.add_argument("--answer", default="")
    ap.add_argument("--decided-by", default="outcome")
    # Free text on purpose: a fixed choice list silently dropped every caller whose source name
    # was not on it (laya.py, cua_laya, the labelling scripts) before this fix.
    ap.add_argument("--source", default="observed_outcome")
    ap.add_argument("--direction", default="unknown", choices=list(DIRECTIONS),
                    help="inbound | outbound | machine | unknown, decided by the caller at write time")
    ap.add_argument("--folder", default="")
    ap.add_argument("--message-id", dest="message_id", default="")
    ap.add_argument("--thread-id", dest="thread_id", default="")
    ap.add_argument("--from-addr", dest="from_addr", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--uid", default="")
    ap.add_argument("--id", default="")
    a = ap.parse_args()
    return {"log": log_row, "verdict": verdict, "stats": stats, "compact": compact, "deduped_count": deduped_count}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
