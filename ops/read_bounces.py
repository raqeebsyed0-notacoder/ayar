#!/usr/bin/env python3
"""Read the bounce bodies from the Proton inbox and print the delivery diagnostic."""
import sys, pathlib, imaplib, email
sys.path.insert(0, "/home/euphoria/ayar/ops")
import mail as M

m = imaplib.IMAP4("127.0.0.1", M.PROTON_IMAP)
m.login(*M.proton_credentials())
m.select("INBOX", readonly=True)
typ, data = m.search(None, 'FROM', '"MAILER-DAEMON"')
ids = data[0].split()[-6:]
print("bounces found:", len(data[0].split()), "| reading last", len(ids))
for i in reversed(ids):
    typ, raw = m.fetch(i, "(RFC822)")
    msg = email.message_from_bytes(raw[0][1])
    body = ""
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "message/delivery-status"):
            try:
                body += part.get_payload(decode=True).decode("utf-8", "ignore")
            except Exception:
                pass
    print("=" * 70)
    print("date:", msg.get("Date"))
    keep = []
    for line in body.splitlines():
        l = line.strip()
        if any(k in l for k in ("Diagnostic-Code", "Status:", "Remote-MTA", "Action:", "Final-Recipient", "recipient", "RCPT", "550", "551", "553", "554", "5.1.1", "5.7", "5.4")):
            keep.append(l[:160])
    print("\n".join(keep[:8]) or body[:400].replace("\n", " | "))
m.logout()
