#!/usr/bin/env python3
"""Import archived OpenViking sessions into memory, labelled as imports.

Why: the commit route refuses archived sessions, so archives from 1 to 4 December
never reached the extractor. This walks every archive that has message text, posts
a compact digest through the same route the remember tool uses, and records the
result per archive and per day.

Every record carries the prefix "IMPORTED memory" so a later reader can tell an
import from an extraction.

  python3 ops/import_openviking_archives.py --dry-run
  python3 ops/import_openviking_archives.py
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time, urllib.request, urllib.error, uuid

BASE = "http://127.0.0.1:1933"
HEADERS = {
    "Content-Type": "application/json",
    "X-OpenViking-Account": "default",
    "X-OpenViking-User": "default",
}
SESSIONS = "/home/euphoria/.openviking/data/viking/default/user/default/sessions"
LOG = "/home/euphoria/ayar/data/memory_import_log.jsonl"
DIGEST_CHARS = 2500


def post(path: str, body: dict, timeout: int = 180) -> dict:
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(),
                                 method="POST", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get(path: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def digest(messages_path: str, sid: str, arc: str, day: str) -> str:
    parts = []
    with open(messages_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                m = json.loads(line)
            except Exception:
                continue
            if m.get("role") != "user":
                continue
            for p in m.get("parts", []):
                t = " ".join((p.get("text") or "").split())
                if len(t) > 60:
                    parts.append(t)
    body = " ".join(parts)[:DIGEST_CHARS]
    return f"IMPORTED memory, source session {sid} archive {arc} dated {day}. {body}"


def already(path: str) -> set:
    done = set()
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("status") in ("ok", "accepted"):
                    done.add((r["session"], r["archive"]))
    return done


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--wait", type=int, default=45, help="seconds to wait for extraction per archive")
    a = ap.parse_args()

    done = already(LOG)
    todo = []
    for sid in sorted(os.listdir(SESSIONS)):
        hist = os.path.join(SESSIONS, sid, "history")
        if not os.path.isdir(hist):
            continue
        for arc in sorted(os.listdir(hist)):
            mp = os.path.join(hist, arc, "messages.jsonl")
            if not (os.path.isfile(mp) and os.path.getsize(mp) > 0):
                continue
            if (sid, arc) in done:
                continue
            day = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(mp)))
            todo.append((day, sid, arc, mp))
    todo.sort()
    if a.limit:
        todo = todo[: a.limit]
    print(f"archives to import: {len(todo)}", flush=True)

    for day, sid, arc, mp in todo:
        text = digest(mp, sid, arc, day)
        rsid = "hermes-remember-import-" + hashlib.sha256(f"{sid}:{arc}".encode()).hexdigest()[:12]
        row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "day": day, "session": sid,
               "archive": arc, "chars": len(text), "import_session": rsid, "status": "pending", "extracted": None}
        if a.dry_run:
            row["status"] = "dry"
            print(day, sid[:16], arc, len(text), flush=True)
        else:
            try:
                post(f"/api/v1/sessions/{rsid}/messages",
                     {"role": "user", "parts": [{"type": "text", "text": text}]})
                post(f"/api/v1/sessions/{rsid}/commit", {"keep_recent_count": 0})
                row["status"] = "accepted"
                deadline = time.time() + a.wait
                while time.time() < deadline:
                    time.sleep(5)
                    try:
                        meta = get(f"/api/v1/sessions/{rsid}")
                    except Exception:
                        continue
                    total = ((meta.get("result") or meta).get("memories_extracted") or {}).get("total")
                    if total is not None and total > 0:
                        row["extracted"] = total
                        row["status"] = "ok"
                        break
                if row["status"] == "accepted":
                    row["extracted"] = 0
            except urllib.error.HTTPError as e:
                row["status"] = f"http_{e.code}"
                row["error"] = e.read()[:200].decode(errors="replace")
            except Exception as e:
                row["status"] = "error"
                row["error"] = str(e)[:200]
        with open(LOG, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(day, sid[:16], arc, row["status"], row["extracted"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
