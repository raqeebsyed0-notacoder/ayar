#!/usr/bin/env python3
"""Read every bounce, record it, and retire the dead addresses so nothing is sent twice.

A 250 from the Proton bridge only means the bridge accepted the message. The remote mail
server is the one that decides, and 33 of them have said no. This script is the missing half
of the send path: it turns MAILER-DAEMON reports into a bounce ledger and marks the affected
company rows so the pipeline cannot pick them again.

  python3 ops/process_bounces.py --dry-run
  python3 ops/process_bounces.py
"""
from __future__ import annotations
import argparse, csv, email, imaplib, json, pathlib, re, shutil, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ops"))
import mail as M  # noqa: E402

LEDGER = ROOT / "data/bounces.json"
CSV = ROOT / "ops/reports/sponsors.csv"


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
            rcpt = re.search(r"<([^<>@\s]+@[^<>\s]+)>:\s*host", body)
        code = re.search(r"Status:\s*([0-9]+\.[0-9]+\.[0-9]+)", body)
        diag = re.search(r"Diagnostic-Code:\s*(smtp;[^\n]{0,120})", body)
        if rcpt:
            out.append({"recipient": rcpt.group(1).strip("<>,").lower(),
                        "status": code.group(1) if code else "",
                        "diagnostic": (diag.group(1).strip() if diag else "")[:160],
                        "date": msg.get("Date")})
    m.logout()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    bounces = read_bounces()
    seen, rows = set(), []
    for b in bounces:
        if b["recipient"] in seen:
            continue
        seen.add(b["recipient"])
        rows.append(b)
    print(f"bounce messages read: {len(bounces)} | distinct dead addresses: {len(rows)}")
    if not rows:
        return 0
    if not a.dry_run:
        LEDGER.write_text(json.dumps({"updated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                      "bounces": rows}, indent=1, ensure_ascii=False))
        print("ledger:", LEDGER.relative_to(ROOT))

    dead = {r["recipient"] for r in rows}
    if not CSV.exists():
        print("no sponsors.csv to update")
        return 0
    table = list(csv.DictReader(open(CSV, encoding="utf-8")))
    fields = list(table[0].keys()) if table else []
    hit = []
    for r in table:
        addr = (r.get("contact_email") or "").strip().lower()
        if addr and addr in dead:
            hit.append((r.get("company"), addr))
            if not a.dry_run:
                r["status"] = "bounced — address dead, do not retry"
                r["contact_email"] = ""
    print(f"rows retired: {len(hit)}")
    for c, a2 in hit:
        print(f"  - {c} <{a2}>")
    if hit and not a.dry_run:
        shutil.copy2(CSV, CSV.with_name(f"sponsors.csv.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}-bounces"))
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(table)
        print("sponsors.csv updated (backup kept)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
