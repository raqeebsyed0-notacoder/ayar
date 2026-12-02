#!/usr/bin/env python3
"""Marqab mail push — notifies the founder the second a reply lands.

Proton has no inbound webhook, but the Bridge speaks IMAP and advertises IDLE
(verified: AUTH=PLAIN, ID, IDLE, IMAP4REV1, MOVE, STARTTLS, UIDPLUS, UNSELECT).
So this daemon holds an IDLE connection on the inbox and pushes to Telegram the
moment the server reports a new message — no polling interval, no 20-minute lag.

Who counts as a reply: a sender we have written to (data/outreach.json), a
sender on the same domain as someone we wrote to (Karim wrote from
karim@silma.ai after we mailed hello@silma.ai), or a subject starting "Re:" to
a thread we started. Bulk mail (List-Unsubscribe) and our own address never do.

State: ops/state/mail_seen.json (Message-IDs already reported).
Log:   ops/logs/mail_idle.log
Env:   MAILWATCH_DRY=1 prints instead of sending; MAILWATCH_TEST=1 releases the
       filters so a self-send can prove the path end to end.
"""
import email, email.utils, imaplib, json, os, re, socket, subprocess, sys, time, tomllib
from pathlib import Path

BASE = Path("/home/euphoria/marqab")
STATE = BASE / "ops/state/mail_seen.json"
OUTREACH = BASE / "data/outreach.json"
LOG = BASE / "ops/logs/mail_idle.log"
HIMALAYA = Path.home() / ".config/himalaya/config.toml"
PROFILE_ENV = Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/.env")
FALLBACK_CHAT = "7264571310"

DRY = os.environ.get("MAILWATCH_DRY") == "1"
TEST = os.environ.get("MAILWATCH_TEST") == "1"

NOISE = re.compile(
    r"(no-?reply|do-?not-?reply|notification|newsletter|mailer-daemon|postmaster"
    r"|linkedin\.com|google\.com|medium\.com|substack\.com|quora\.com|indeed\.com"
    r"|glassdoor|workable|luma-mail|apollo\.io|brevo\.com|clickup\.com|gamma\.app"
    r"|instagram\.com|meta\.com|x\.com|kaspersky|smartlead|zeely|formspree|reddit"
    r"|euphoriaexperiences\.com|agentmail\.to)",
    re.I,
)


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")


def env_file(path: Path, key: str) -> str | None:
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        pass
    return None


def creds() -> tuple[str, str]:
    d = tomllib.load(open(HIMALAYA, "rb"))
    acc = d["accounts"]["default"]["backend"]
    return acc["login"], acc["auth"]["raw"]


def contacts() -> tuple[set[str], set[str]]:
    """Addresses we wrote to, and their domains."""
    addrs, domains = set(), set()
    try:
        for row in json.loads(OUTREACH.read_text(encoding="utf-8")):
            to = row.get("to") or []
            for a in to if isinstance(to, list) else [to]:
                a = str(a).lower().strip()
                if "@" in a:
                    addrs.add(a)
                    domains.add(a.split("@", 1)[1])
    except Exception as e:
        log(f"outreach read failed: {e}")
    domains.discard("")
    return addrs, domains


def load_seen() -> set[str]:
    try:
        return set(json.loads(STATE.read_text())["ids"])
    except Exception:
        return set()


def save_seen(seen: set[str]) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"ids": sorted(seen)[-1000:]}, indent=0), encoding="utf-8")


def plain_text(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
                except Exception:
                    return ""
        return ""
    try:
        body = msg.get_payload(decode=True)
        return body.decode(msg.get_content_charset() or "utf-8", "replace") if body else ""
    except Exception:
        return ""


def notify(text: str) -> None:
    if DRY:
        print(text)
        return
    token = env_file(PROFILE_ENV, "TELEGRAM_BOT_TOKEN")
    chat = env_file(PROFILE_ENV, "TELEGRAM_ALLOWED_USERS") or FALLBACK_CHAT
    chat = str(chat).split(",")[0].strip()
    if not token:
        log("no TELEGRAM_BOT_TOKEN in the profile env; message not sent: " + text[:80])
        return
    r = subprocess.run(
        ["curl", "-sS", "-X", "POST",
         f"https://api.telegram.org/bot{token}/sendMessage",
         "--data-urlencode", f"chat_id={chat}",
         "--data-urlencode", f"text={text}",
         "--data-urlencode", "disable_web_page_preview=true"],
        capture_output=True, text=True, timeout=30,
    )
    ok = '"ok":true' in (r.stdout or "")
    log(f"telegram send ok={ok} chat={chat} :: {text.splitlines()[0][:90]}")


def report(msg, sender: str) -> None:
    name = email.utils.parseaddr(str(msg.get("From") or ""))[0] or sender
    subj = str(msg.get("Subject") or "(no subject)")
    try:
        when = email.utils.parsedate_to_datetime(str(msg.get("Date"))).astimezone()
        stamp = f"{when:%H:%M}"
    except Exception:
        stamp = ""
    body = re.sub(r"<[^>]+>", " ", plain_text(msg))
    body = re.sub(r"\s+", " ", body).strip()
    snippet = (body[:220] + "…") if len(body) > 220 else body
    text = f"📬 Reply from {name} <{sender}>\n{subj}\n{stamp}\n\n{snippet}".strip()
    notify(text)


def process(conn, addrs: set[str], domains: set[str], seen: set[str]) -> int:
    since = time.strftime("%d-%b-%Y", time.localtime(time.time() - 3 * 86400))
    typ, data = conn.uid("SEARCH", None, f"(SINCE {since})")
    uids = data[0].split() if data and data[0] else []
    hits = 0
    for uid in uids:
        typ, d = conn.uid("FETCH", uid, "(BODY.PEEK[])")
        if not d or not isinstance(d[0], tuple):
            continue
        msg = email.message_from_bytes(d[0][1])
        mid = str(msg.get("Message-ID") or uid.decode())
        if mid in seen:
            continue
        seen.add(mid)
        sender = email.utils.parseaddr(str(msg.get("From") or ""))[1].lower()
        subj = str(msg.get("Subject") or "")
        if not TEST:
            if msg.get("List-Unsubscribe") is not None or NOISE.search(sender):
                continue
            domain = sender.split("@", 1)[1] if "@" in sender else ""
            matched = sender in addrs or domain in domains or subj.lower().startswith("re:")
            if not matched:
                continue
        report(msg, sender)
        hits += 1
    save_seen(seen)
    return hits


def idle(conn, seconds: int = 1500) -> None:
    tag = conn._new_tag()
    conn.send(tag + b" IDLE\r\n")
    while True:
        line = conn.readline()
        if not line:
            raise ConnectionError("idle: connection closed")
        if line.startswith(b"+"):
            break
    deadline = time.time() + seconds
    try:
        while time.time() < deadline:
            conn.sock.settimeout(max(1.0, deadline - time.time()))
            try:
                line = conn.readline()
            except (socket.timeout, TimeoutError):
                break
            if not line:
                raise ConnectionError("idle: connection closed")
            if b"EXISTS" in line.upper() or b"RECENT" in line.upper():
                break
    finally:
        try:
            conn.send(b"DONE\r\n")
            while True:
                line = conn.readline()
                if not line or line.startswith(tag):
                    break
        except Exception:
            pass
        conn.sock.settimeout(None)


def main() -> None:
    backoff = 5
    while True:
        try:
            user, pw = creds()
            conn = imaplib.IMAP4("127.0.0.1", 1143)
            conn.login(user, pw)
            conn.select("INBOX")
            addrs, domains = contacts()
            seen = load_seen()
            log(f"connected; {len(addrs)} addresses, {len(domains)} domains in the reply set")
            log(f"caught up on {process(conn, addrs, domains, seen)} message(s)")
            backoff = 5
            while True:
                idle(conn)
                n = process(conn, addrs, domains, seen)
                addrs, domains = contacts()  # a new send must count immediately
                if n:
                    log(f"pushed {n} notification(s)")
        except Exception as e:
            log(f"reconnect after error: {type(e).__name__}: {e}")
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    if "--once" in sys.argv:
        user, pw = creds()
        c = imaplib.IMAP4("127.0.0.1", 1143)
        c.login(user, pw)
        a, d = contacts()
        print("processed:", process(c, a, d, load_seen()))
        c.logout()
    else:
        main()
