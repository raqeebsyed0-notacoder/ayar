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
import argparse, email, email.utils, imaplib, json, mimetypes, os, smtplib, ssl, sys, time, tomllib, urllib.error, urllib.request
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import footer  # Marqab footer, shared by both providers

PROTON_HOST, PROTON_PORT = "127.0.0.1", 1025
PROTON_IMAP = 1143
HIMALAYA = Path.home() / ".config/himalaya/config.toml"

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


def proton_credentials() -> tuple[str, str]:
    """Read the Bridge login from himalaya's config. Never printed, never logged."""
    d = tomllib.load(open(HIMALAYA, "rb"))
    acct = d["accounts"]["default"]
    login = acct["backend"]["login"]
    pw = acct["backend"]["auth"]["raw"]
    return login, pw


def send_proton(to: list[str], subject: str, body: str) -> tuple[bool, dict]:
    """Send through Proton Bridge on loopback, with the Marqab footer in text and HTML."""
    login, pw = proton_credentials()
    msg = EmailMessage()
    msg["From"] = f"{footer.FROM_NAME} <{login}>"
    msg["To"] = ", ".join(to)
    msg["Subject"] = subject
    msg["Message-ID"] = email.utils.make_msgid(domain="euphoriaexperiences.com")
    msg.set_content(footer.append(body))
    msg.add_alternative(footer.html_body(body), subtype="html")
    try:
        with smtplib.SMTP(PROTON_HOST, PROTON_PORT, timeout=30) as s:
            s.ehlo()
            s.login(login, pw)
            s.send_message(msg)
        return True, {"provider": "proton", "from": login, "message_id": msg["Message-ID"]}
    except Exception as e:
        return False, {"provider": "proton", "error": str(e)[:200]}



def proton_inbox(limit: int) -> None:
    """List the newest messages in the founder mailbox over Bridge IMAP."""
    login, pw = proton_credentials()
    m = imaplib.IMAP4("127.0.0.1", PROTON_IMAP)
    try:
        m.login(login, pw)
        m.select("INBOX")
        typ, data = m.search(None, "ALL")
        ids = data[0].split()[-limit:]
        print(f"status 200 · {len(ids)} messages · proton {login}")
        for i in reversed(ids):
            typ, msg_data = m.fetch(i, "(RFC822.HEADER)")
            head = email.message_from_bytes(msg_data[0][1])
            subj = (head.get("Subject") or "").replace("\n", " ")[:70]
            print(f"- {head.get('Date','')[:31]} | {head.get('From','')[:38]} | {subj}")
            # Laya reads the body and hints at intent; a hint, never a verdict (measured 0.62)
            try:
                typ, body = m.fetch(i, "(RFC822)")
                msg = email.message_from_bytes(body[0][1])
                text = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            text = part.get_payload(decode=True).decode("utf-8", "ignore")
                            break
                else:
                    text = msg.get_payload(decode=True).decode("utf-8", "ignore")
                text = " ".join(text.split())[:900]
                if text:
                    import subprocess, sys as _s
                    out = subprocess.run([_s.executable, "ops/laya.py", "reply", text],
                                         capture_output=True, text=True, timeout=25).stdout.strip()
                    if out:
                        print(f"    laya: {out}")
            except Exception:
                pass
    finally:
        try:
            m.logout()
        except Exception:
            pass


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
    ap.add_argument("--provider", choices=["agentmail", "proton"], default="agentmail")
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
        if a.provider == "proton":
            proton_inbox(a.limit)
            return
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
        if a.provider == "proton":
            ok, meta = send_proton(a.to, a.subject, body)
            entry = {"from": meta.get("from", "proton"), "to": a.to, "subject": a.subject,
                     "chars": len(body), "status": 200 if ok else 0, "provider": "proton",
                     "message_id": meta.get("message_id"), "thread_id": None,
                     "sent_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": ok}
            append_log(entry)
            if not ok:
                print("SEND FAILED (proton):", meta.get("error")); sys.exit(1)
            print("SENT via proton", entry["message_id"], "->", ", ".join(a.to))
            return
        st, d = call("POST", f"/inboxes/{FROM}/messages/send",
                     {"to": a.to, "subject": a.subject, "text": footer.append(body)})
        ok = st in (200, 201)
        entry = {"from": FROM, "to": a.to, "subject": a.subject, "chars": len(body),
                 "status": st, "provider": "agentmail",
                 "message_id": d.get("message_id"), "thread_id": d.get("thread_id"),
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
