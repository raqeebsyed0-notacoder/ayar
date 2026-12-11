#!/usr/bin/env python3
"""Message direction — `inbound`, `outbound` or `machine` — decided at write time.

The Laya ledger used to store the message text with nothing saying where the message came
from, so a prospect reply, our own send and a bounce were indistinguishable at the schema
level and 196 of 200 labelled rows turned out not to be replies at all.

This module decides direction from what the transport and the message headers already say,
never from the body text:

  * the folder a message was read from        -> Sent is outbound
  * the From address being our own            -> outbound (a copy of our own send)
  * delivery-status / mailer-daemon / auto-*  -> machine (bounces, auto-replies)
  * Precedence bulk|list|junk, List-*,        -> machine (newsletters, bulk, verification)
    a robot local part

Everything else is a person writing to us -> inbound.

Every decision returns the rule that produced it, so a reviewer can audit one row without
re-running the classifier.
"""
from __future__ import annotations

import email
import re
from email.header import decode_header, make_header

DIRECTIONS = ("inbound", "outbound", "machine")

# Folders that hold mail we sent. Compared case-insensitively, without leading/trailing space.
SENT_FOLDERS = {
    "sent", "sent mail", "sent items", "sent messages", "sent box",
    "[gmail]/sent mail", "inbox/sent", "outbox",
}

# Tokens that only a machine puts in its local part. Matched as substrings because senders
# brand them (`security-noreply@`, `jobalerts-noreply@`). Deliberately conservative: a false
# "machine" hides a real prospect, so the list holds role words, not whole addresses.
ROBOT_TOKENS = (
    "noreply", "no-reply", "no_reply", "donotreply", "do-not-reply", "do_not_reply",
    "notifications", "notification", "mailer-daemon", "mailerdaemon", "postmaster",
    "bounce", "alerts",
)

# Whole local parts that are never a person (checked exactly, so `news@` is caught but a
# person called `newsome@` is not).
ROBOT_LOCALPARTS = {
    "news", "newsletter", "newsletters", "marketing", "verify", "verification", "digest",
    "mailer", "automated", "alert",
}

BULK_PRECEDENCE = {"bulk", "list", "junk"}
BULK_HEADERS = ("List-Unsubscribe", "List-Id", "List-Post", "Feedback-ID", "X-Campaign-Id")


def _hdr(msg: email.message.Message, name: str) -> str:
    try:
        return str(make_header(decode_header(msg.get(name) or ""))).strip()
    except Exception:
        return str(msg.get(name) or "").strip()


def address_of(value: str) -> str:
    """Return the bare address from a From/To style header value."""
    value = (value or "").strip()
    m = re.search(r"<([^<>@\s]+@[^<>\s]+)>", value)
    if m:
        return m.group(1).strip().lower()
    m = re.search(r"([^<>@\s,;]+@[^<>@\s,;]+)", value)
    return m.group(1).strip().rstrip(".,;").lower() if m else ""


def local_part(address: str) -> str:
    return (address or "").split("@", 1)[0].strip().lower()


def folder_is_sent(folder: str) -> bool:
    return (folder or "").strip().lower() in SENT_FOLDERS


def is_delivery_report(msg: email.message.Message) -> bool:
    ctype = (_hdr(msg, "Content-Type") or "").lower()
    if "report-type=delivery-status" in ctype.replace(" ", ""):
        return True
    if "multipart/report" in ctype and "delivery-status" in ctype:
        return True
    if msg.get("X-Failed-Recipients"):
        return True
    if local_part(address_of(_hdr(msg, "From"))) in {"mailer-daemon", "mailerdaemon", "postmaster"}:
        return True
    return False


def classify(folder: str, msg: email.message.Message, own_address="") -> dict:
    """Return {'direction', 'rule', 'signals'} for one message as read from a folder.

    `own_address` may be one address or several: an account can send from more than one
    identity, and a copy of any of them arriving in INBOX is still our own mail.
    """
    if isinstance(own_address, str):
        own = {own_address.strip().lower()} if own_address.strip() else set()
    else:
        own = {str(a).strip().lower() for a in own_address if str(a).strip()}
    sender = address_of(_hdr(msg, "From"))

    if folder_is_sent(folder):
        return {"direction": "outbound", "rule": f"folder:{folder}", "signals": [folder]}

    if sender and sender in own:
        return {"direction": "outbound", "rule": "from:self", "signals": [sender]}

    if is_delivery_report(msg):
        ctype = (_hdr(msg, "Content-Type") or "")[:60]
        return {"direction": "machine", "rule": "delivery-status", "signals": [ctype]}

    auto = _hdr(msg, "Auto-Submitted")
    if auto and auto.strip().lower() not in {"no"}:
        return {"direction": "machine", "rule": f"auto-submitted:{auto[:32]}", "signals": [auto]}

    signals = []
    prec = _hdr(msg, "Precedence").lower()
    if prec in BULK_PRECEDENCE:
        signals.append(f"precedence:{prec}")
    for name in BULK_HEADERS:
        if msg.get(name):
            signals.append(name.lower())
    if signals:
        return {"direction": "machine", "rule": "bulk-headers", "signals": sorted(set(signals))}

    lp = local_part(sender)
    if lp in ROBOT_LOCALPARTS or any(tok in lp for tok in ROBOT_TOKENS):
        return {"direction": "machine", "rule": f"robot-localpart:{lp}", "signals": [sender]}

    return {"direction": "inbound", "rule": "human", "signals": [sender]}


def metadata(msg: email.message.Message, folder: str = "", uid: str = "") -> dict:
    """The identifiers a later audit needs, taken from the message itself."""
    refs = _hdr(msg, "References")
    meta = {
        "folder": folder,
        "uid": str(uid or ""),
        "message_id": _hdr(msg, "Message-ID") or _hdr(msg, "Message-Id"),
        "in_reply_to": _hdr(msg, "In-Reply-To"),
        "thread_id": (refs.split()[0] if refs else _hdr(msg, "In-Reply-To")),
        "from_addr": address_of(_hdr(msg, "From")),
        "subject": _hdr(msg, "Subject")[:200],
    }
    return {k: v for k, v in meta.items() if v}


def body_text(msg: email.message.Message) -> str:
    """The message body as text: text/plain when there is one, else text/html (still markup)."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and part.get_content_disposition() != "attachment":
                payload = part.get_payload(decode=True) or b""
                return payload.decode("utf-8", "ignore")
        for part in msg.walk():
            if part.get_content_type() == "text/html" and part.get_content_disposition() != "attachment":
                payload = part.get_payload(decode=True) or b""
                return payload.decode("utf-8", "ignore")
        return ""
    payload = msg.get_payload(decode=True) or b""
    if isinstance(payload, str):
        return payload
    return payload.decode("utf-8", "ignore")
