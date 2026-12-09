#!/usr/bin/env python3
"""Read every bounce, classify it, and retire only the addresses that are truly dead.

A 250 from the Proton bridge only means the bridge accepted the message. The remote mail
server decides afterwards, and its answer arrives as a separate MAILER-DAEMON report.

Three outcomes, not one:

  dead      5.1.x / 5.2.x / 5.4.4 / 550 "no such user" -> the mailbox does not exist. Retire it.
  blocked   5.7.x -> a policy or authentication refusal (relay denied, unauthenticated).
            The address may be perfectly good and our mail was refused. Keep the row, stop
            sending, and report it: it is a deliverability signal about our own sending, not
            a dead prospect.
  temporary 4.x.x -> greylisted or the server was unreachable. Keep the row, retry after the
            cooling window.

Retiring a live prospect on a 4.4.1 delayed costs a sale. That is why this script refuses to
do it, and why the previous version's "retire everything" rule was a defect.

  python3 ops/process_bounces.py --dry-run
  python3 ops/process_bounces.py
"""
from __future__ import annotations
import argparse, csv, datetime, email, imaplib, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ops"))
import mail as M  # noqa: E402

LEDGER = ROOT / "data/bounces.json"
CSV = ROOT / "ops/reports/sponsors.csv"

COOLING_DAYS = 2

# A file extension is not a top level domain. The old regex picked a screenshot filename out
# of an attachment line and recorded "new-clnd-img@2x.webp" as a dead address.
NOT_TLDS = {"webp", "png", "jpg", "jpeg", "gif", "pdf", "svg", "doc", "docx", "zip", "html"}
JUNK_DOMAINS = {"example.com", "example.invalid", "example.org", "test.invalid"}

ADDR_RE = re.compile(r"^[^@\s<>]+@([a-z0-9][a-z0-9.-]*\.[a-z]{2,24})$")

PERM_MARKERS = (
    "no such user",
    "user unknown",
    "unknown user",
    "does not exist",
    "no mailbox",
    "mailbox unavailable",
    "invalid recipient",
    "recipient address rejected",
    "account disabled",
    "permanent failure",
)


def plausible(addr: str) -> bool:
    """An address-shaped string, not a filename or a test fixture."""
    m = ADDR_RE.match(addr)
    if not m:
        return False
    domain = m.group(1)
    tld = domain.rsplit(".", 1)[-1]
    if tld in NOT_TLDS or domain in JUNK_DOMAINS:
        return False
    return True


def classify(status: str, diagnostic: str) -> str:
    """dead | blocked | temporary. Unknown answers are temporary; guessing dead loses a sale."""
    s = (status or "").strip()
    d = (diagnostic or "").lower()
    if s.startswith(("5.1.", "5.2.")) or s in ("5.4.4", "5.0.0"):
        return "dead"
    if s.startswith("5.7."):
        return "blocked"
    if s.startswith("5."):
        return "dead" if any(k in d for k in PERM_MARKERS) else "blocked"
    if s.startswith("4."):
        return "temporary"
    return "dead" if any(k in d for k in PERM_MARKERS) else "temporary"


def read_bounces() -> list[dict]:
    m = imaplib.IMAP4("127.0.0.1", M.PROTON_IMAP)
    m.login(*M.proton_credentials())
    m.select("INBOX", readonly=True)
    _, data = m.search(None, 'FROM', '"MAILER-DAEMON"')
    out = []
    for i in data[0].split():
        _, raw = m.fetch(i, "(RFC822)")
        msg = email.message_from_bytes(raw[0][1])
        body = ""
        for part in msg.walk():
            if part.get_content_type() in ("text/plain", "message/delivery-status"):
                try:
                    body += part.get_payload(decode=True).decode("utf-8", "ignore")
                except Exception:
                    pass
        rcpt = re.search(r"Final-Recipient:\s*rfc822;\s*(\S+)", body)
        if not rcpt:
            rcpt = re.search(r"<([^<>@\s]+@[^<>@\s]+)>:\s*host", body)
        code = re.search(r"Status:\s*([0-9]+\.[0-9]+\.[0-9]+)", body)
        diag = re.search(r"Diagnostic-Code:\s*(smtp;[^\n]{0,120})", body)
        if not rcpt:
            continue
        addr = rcpt.group(1).strip("<>,;.").lower()
        if not plausible(addr):
            continue
        status = code.group(1) if code else ""
        diagnostic = (diag.group(1).strip() if diag else "")[:160]
        out.append({"recipient": addr,
                    "status": status,
                    "class": classify(status, diagnostic),
                    "diagnostic": diagnostic,
                    "date": msg.get("Date")})
    m.logout()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    bounces = read_bounces()

    # One entry per address, and the most severe answer wins: a 5.x after a 4.x means the
    # remote server gave up, so the address is settled even though a delay came first.
    rank = {"temporary": 0, "blocked": 1, "dead": 2}
    by: dict[str, dict] = {}
    for b in bounces:
        prev = by.get(b["recipient"])
        if prev is None or rank[b["class"]] > rank[prev["class"]]:
            by[b["recipient"]] = b

    rows = list(by.values())
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["class"]] = counts.get(r["class"], 0) + 1
    print(f"bounce messages read: {len(bounces)} | distinct addresses: {len(rows)} "
          f"| dead {counts.get('dead', 0)} blocked {counts.get('blocked', 0)} "
          f"temporary {counts.get('temporary', 0)}")

    today = datetime.date.today()
    for r in rows:
        if r["class"] == "temporary":
            r["retry_after"] = (today + datetime.timedelta(days=COOLING_DAYS)).isoformat()

    if not rows:
        return 0
    if not a.dry_run:
        LEDGER.write_text(json.dumps(
            {"updated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "cooling_days": COOLING_DAYS,
             "bounces": rows}, indent=1, ensure_ascii=False))
        print("ledger:", LEDGER.relative_to(ROOT))

    if not CSV.exists():
        print("no sponsors.csv to update")
        return 0
    table = list(csv.DictReader(open(CSV, encoding="utf-8")))
    fields = list(table[0].keys()) if table else []
    touched = {"dead": [], "blocked": [], "temporary": []}
    for r in table:
        addr = (r.get("contact_email") or "").strip().lower()
        if not addr or addr not in by:
            continue
        b = by[addr]
        cls = b["class"]
        if cls == "dead":
            touched["dead"].append((r.get("company"), addr))
            if not a.dry_run:
                r["status"] = "bounced — address dead, do not retry"
                r["contact_email"] = ""
        elif cls == "blocked":
            touched["blocked"].append((r.get("company"), addr, b["status"]))
            if not a.dry_run:
                r["status"] = "bounced — recipient policy refused, do not retry"
        else:
            touched["temporary"].append((r.get("company"), addr, b["status"], b["retry_after"]))
            if not a.dry_run:
                r["status"] = f"temporary bounce {b['status']} — retry after {b['retry_after']}"

    print(f"rows retired (dead): {len(touched['dead'])}")
    for c, x in touched["dead"]:
        print(f"  - {c} <{x}>")
    print(f"rows blocked by policy (kept, not retried): {len(touched['blocked'])}")
    for c, x, s in touched["blocked"]:
        print(f"  - {c} <{x}> {s}")
    print(f"rows on temporary delay (kept, retry after cooling): {len(touched['temporary'])}")
    for c, x, s, ra in touched["temporary"]:
        print(f"  - {c} <{x}> {s} retry_after {ra}")

    if any(touched.values()) and not a.dry_run:
        shutil.copy2(CSV, CSV.with_name(f"sponsors.csv.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-bounces"))
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(table)
        print("sponsors.csv updated (backup kept)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
