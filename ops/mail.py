#!/usr/bin/env python3
"""Marqab marketing mailbox — send and read mail as betterbell398@agentmail.to.

Credentials: AGENTMAIL_MARKETING_API_KEY in .env (never printed, never committed).
Every send is appended to data/outreach.json with its message id, so a claim that
"an email was sent" always has an id behind it.

  python3 ops/mail.py whoami
  python3 ops/mail.py inbox [--limit N]
  python3 ops/mail.py send --to a@b.com --subject "..." --body-file path [--dry-run]
  python3 ops/mail.py log
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(BASE, ".env")
LOG = os.path.join(BASE, "data", "outreach.json")
API = "https://api.agentmail.to/v0"

def env(key):
    if os.environ.get(key):
        return os.environ[key]
    if os.path.exists(ENV):
        for line in open(ENV, encoding="utf-8"):
            line = line.strip()
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None

KEY = env("AGENTMAIL_MARKETING_API_KEY")
FROM = env("MARQAB_MAIL_FROM") or "betterbell398@agentmail.to"

def call(method, path, payload=None):
    if not KEY:
        sys.exit("missing AGENTMAIL_MARKETING_API_KEY in .env")
    req = urllib.request.Request(
        API + path, method=method,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 "User-Agent": "marqab-operator/1.0"},
        data=json.dumps(payload).encode() if payload is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read().decode()
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:400]}

def append_log(entry):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    data = []
    if os.path.exists(LOG):
        try:
            data = json.load(open(LOG, encoding="utf-8"))
        except Exception:
            data = []
    data.append(entry)
    json.dump(data, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["whoami", "inbox", "send", "log"])
    ap.add_argument("--to", action="append")
    ap.add_argument("--subject", default="")
    ap.add_argument("--body-file")
    ap.add_argument("--text")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if a.cmd == "whoami":
        st, d = call("GET", "/auth/me")
        st2, boxes = call("GET", "/inboxes?limit=20")
        print("auth:", st, "| org:", d.get("organization_id"))
        for b in boxes.get("inboxes", []):
            print(" inbox:", b.get("inbox_id"), "|", b.get("display_name"))
        return

    if a.cmd == "inbox":
        st, d = call("GET", f"/inboxes/{FROM}/messages?limit={a.limit}")
        msgs = d.get("messages", [])
        print(f"status {st} · {len(msgs)} messages")
        for m in msgs:
            print(f"- {m.get('timestamp','')[:19]} | {m.get('from')} | {(m.get('subject') or '')[:70]} | unread={m.get('unread')}")
        return

    if a.cmd == "send":
        body = a.text or (open(a.body_file, encoding="utf-8").read() if a.body_file else "")
        if not a.to or not a.subject or not body:
            sys.exit("send needs --to, --subject and --body-file/--text")
        if a.dry_run:
            print("DRY RUN →", ", ".join(a.to), "|", a.subject, "|", len(body), "chars")
            return
        st, d = call("POST", f"/inboxes/{FROM}/messages/send",
                     {"to": a.to, "subject": a.subject, "text": body})
        ok = st in (200, 201)
        entry = {"from": FROM, "to": a.to, "subject": a.subject, "chars": len(body),
                 "status": st, "message_id": d.get("message_id"), "thread_id": d.get("thread_id"),
                 "sent_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": ok}
        append_log(entry)
        if not ok:
            print("SEND FAILED:", st, json.dumps(d, ensure_ascii=False)[:300]); sys.exit(1)
        print("SENT", entry["message_id"], "->", ", ".join(a.to))
        return

    if a.cmd == "log":
        if not os.path.exists(LOG):
            print("no sends recorded"); return
        for e in json.load(open(LOG, encoding="utf-8")):
            print(e["sent_at"], e["status"], e["to"], "|", e["subject"][:50], "|", e.get("message_id"))

if __name__ == "__main__":
    main()
