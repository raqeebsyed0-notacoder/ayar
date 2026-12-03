#!/usr/bin/env python3
"""Ayar marketing mailbox — send and read mail as raqeeb@euphoriaexperiences.com.

Transport: Proton Mail Bridge on loopback (SMTP 1025, IMAP 1143), account
`protonmail-bridge.service`. The login is read from himalaya's config and is never
printed, logged or committed. AgentMail is retired: there is no second provider.

Every send is appended to data/outreach.json with its message id, so a claim that
"an email was sent" always has an id behind it.

  python3 ops/mail.py whoami
  python3 ops/mail.py inbox [--limit N]
  python3 ops/mail.py send --to a@b.com --subject "..." --body-file path [--dry-run]
  python3 ops/mail.py log
"""
import argparse, email, email.utils, imaplib, json, os, smtplib, sys, time, tomllib
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import footer  # Ayar footer

PROTON_HOST, PROTON_PORT = "127.0.0.1", 1025
PROTON_IMAP = 1143
HIMALAYA = Path.home() / ".config/himalaya/config.toml"

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(BASE, ".env")
LOG = os.path.join(BASE, "data", "outreach.json")

DEFAULT_FROM = "raqeeb@euphoriaexperiences.com"


def env(key):
    if os.environ.get(key):
        return os.environ[key]
    if os.path.exists(ENV):
        for line in open(ENV, encoding="utf-8"):
            line = line.strip()
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


FROM = env("AYAR_MAIL_FROM") or DEFAULT_FROM

# Founder ruling 2026-12-03: at least 50 new cold emails a day from the year-old Proton
# account; ops/RUNBOOK.md line "Sending policy" and ops/pipeline.py COLD_PER_DAY carry the
# same figure. This guard stays at the transport so no batch script can exceed the day's cap,
# and it is the same number everywhere — a cap of 1 here made the paced sender stop after
# the first message while the pipeline reported 50 still open.
COLD_PER_DAY = int(env("AYAR_COLD_PER_DAY") or "50")


def proton_credentials() -> tuple[str, str]:
    """Read the Bridge login from himalaya's config. Never printed, never logged."""
    d = tomllib.load(open(HIMALAYA, "rb"))
    acct = d["accounts"]["default"]
    return acct["backend"]["login"], acct["backend"]["auth"]["raw"]


def send_mail(to: list[str], subject: str, body: str, cc: list[str] | None = None) -> tuple[bool, dict]:
    """Send through Proton Bridge on loopback, with the Ayar footer in text and HTML."""
    login, pw = proton_credentials()
    msg = EmailMessage()
    msg["From"] = f"{footer.FROM_NAME} <{FROM}>"
    msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    msg["Subject"] = subject
    msg["Message-ID"] = email.utils.make_msgid(domain="euphoriaexperiences.com")
    msg.set_content(footer.append(body))
    msg.add_alternative(footer.html_body(body), subtype="html")
    try:
        with smtplib.SMTP(PROTON_HOST, PROTON_PORT, timeout=30) as s:
            s.ehlo()
            s.login(login, pw)
            s.send_message(msg)
        return True, {"provider": "proton", "from": FROM, "message_id": msg["Message-ID"]}
    except Exception as e:
        return False, {"provider": "proton", "from": FROM, "error": str(e)[:200]}


def inbox(limit: int) -> None:
    """List the newest messages in the mailbox over Bridge IMAP."""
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
                            payload = part.get_payload(decode=True) or b""
                            text = payload.decode("utf-8", "ignore")
                            break
                    if not text:
                        for part in msg.walk():
                            if part.get_content_type() == "text/html":
                                payload = part.get_payload(decode=True) or b""
                                text = payload.decode("utf-8", "ignore")
                                break
                else:
                    payload = msg.get_payload(decode=True) or b""
                    text = payload.decode("utf-8", "ignore")
                # an HTML-only mail must reach Laya as words, not as markup
                import os as _os, sys as _sys
                _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
                from laya import plain as _plain
                text = " ".join(_plain(text, 900).split())[:900]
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


def whoami() -> None:
    """Prove the Bridge identity without sending anything."""
    login, pw = proton_credentials()
    m = imaplib.IMAP4("127.0.0.1", PROTON_IMAP)
    try:
        m.login(login, pw)
        typ, data = m.select("INBOX")
        count = data[0].decode() if data and data[0] else "?"
        print(f"provider: proton bridge · login: {login} · from: {FROM}")
        print(f"smtp: {PROTON_HOST}:{PROTON_PORT} · imap: {PROTON_HOST}:{PROTON_IMAP} · inbox: {count} messages")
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


def cold_sends_today() -> int:
    """Count new-thread cold sends recorded for the current local (Riyadh) day.

    Replies (subject starts with 'Re:') and self-addressed test messages do not count.
    """
    if not os.path.exists(LOG):
        return 0
    from datetime import datetime, timezone
    today = datetime.now().astimezone().date()
    n = 0
    try:
        rows = json.load(open(LOG, encoding="utf-8"))
    except Exception:
        return 0
    for e in rows:
        if not e.get("ok") and e.get("status") != 250:
            continue
        stamp = str(e.get("sent_at", ""))
        try:
            when = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date()
        except Exception:
            continue
        if when != today:
            continue
        if (e.get("subject") or "").strip().lower().startswith("re:"):
            continue
        if any(FROM in str(t) for t in (e.get("to") or [])):
            continue
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["whoami", "inbox", "send", "log"])
    ap.add_argument("--provider", default="proton",
                    help="retained for old scripts; only 'proton' exists now")
    ap.add_argument("--to", action="append")
    ap.add_argument("--cc", action="append")
    ap.add_argument("--subject", default="")
    ap.add_argument("--body-file")
    ap.add_argument("--text")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if a.provider != "proton":
        sys.exit(f"provider '{a.provider}' is retired — this mailbox sends through Proton Bridge only")

    if a.cmd == "whoami":
        whoami()
        return

    if a.cmd == "inbox":
        inbox(a.limit)
        return

    if a.cmd == "log":
        if not os.path.exists(LOG):
            print("no sends recorded")
            return
        rows = json.load(open(LOG, encoding="utf-8"))
        for e in rows[-a.limit:]:
            print(f"{e.get('sent_at','')} | {e.get('provider','?')} | {e.get('status')} | "
                  f"{e.get('to')} | {(e.get('subject') or '')[:60]} | {e.get('message_id')}")
        print(f"{len(rows)} entries")
        return

    body = a.text or (open(a.body_file, encoding="utf-8").read() if a.body_file else "")
    if not a.to or not a.subject or not body:
        sys.exit("send needs --to, --subject and --body-file/--text")
    if a.dry_run:
        print("DRY RUN →", ", ".join(a.to), "|", a.subject, "|", len(body), "chars", "| from", FROM)
        return

    # Cold-email cap for the day, enforced at the transport so no batch script can exceed it.
    if not a.subject.strip().lower().startswith("re:"):
        used = cold_sends_today()
        if used >= COLD_PER_DAY:
            sys.exit(f"REFUSED — {used} new cold email(s) already sent today; cap is {COLD_PER_DAY}/day. Replies (Re:) still allowed.")

    ok, meta = send_mail(a.to, a.subject, body, a.cc)
    entry = {"from": meta.get("from", FROM), "to": a.to, "cc": a.cc, "subject": a.subject,
             "chars": len(body), "status": 250 if ok else 0, "provider": "proton",
             "message_id": meta.get("message_id"), "thread_id": None,
             "sent_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": ok}
    append_log(entry)
    if not ok:
        print("SEND FAILED (proton):", meta.get("error"))
        sys.exit(1)
    print("SENT via proton", entry["message_id"], "->", ", ".join(a.to))


if __name__ == "__main__":
    main()
