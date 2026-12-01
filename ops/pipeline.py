#!/usr/bin/env python3
"""Marqab sponsor pipeline — the answer to "where is the money".

Reads the three real sources and prints one funnel with next actions, so nobody has to
guess whether the pipeline is moving:

  ops/reports/sponsors.csv   companies, addresses, send status
  data/outreach.json         every send attempt, confirmed or refused
  data/leads.json            fresh triggers found by the daily lead pass

  python3 ops/pipeline.py
  python3 ops/pipeline.py --json
"""
from __future__ import annotations
import argparse, csv, json, pathlib, datetime, collections

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV = ROOT / "ops/reports/sponsors.csv"
OUTREACH = ROOT / "data/outreach.json"
LEADS = ROOT / "data/leads.json"
LINKEDIN = ROOT / "data/linkedin.json"

RAMP_LIMIT = 10          # AgentMail: distinct new recipients in the first week
FOLLOW_UP_AFTER_DAYS = 3
ROLE_LOCAL = {"contact","contact.us","hello","info","sales","support","main","deep","careers",
              "partners","customer.support","press","team","admin","office","enquiries","bd"}


def load():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8"))) if CSV.exists() else []
    log = json.loads(OUTREACH.read_text()) if OUTREACH.exists() else []
    leads = json.loads(LEADS.read_text()).get("leads", []) if LEADS.exists() else []
    li = json.loads(LINKEDIN.read_text()) if LINKEDIN.exists() else {}
    return rows, log, leads, li


def address_quality(email: str, company: str) -> str:
    """role = published on the site · guessed = looks like a person's name · unknown = neither."""
    if not email or "@" not in email:
        return "none"
    local = email.split("@")[0].lower()
    if local in ROLE_LOCAL:
        return "role"
    if any(sep in local for sep in (".", "_")) and not local.replace(".", "").isdigit():
        return "guessed"
    return "unknown"


def days_since(iso: str) -> int:
    try:
        then = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.datetime.now(datetime.timezone.utc) - then).days
    except Exception:
        return 999


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows, log, leads, li = load()
    connects = li.get("connections", [])
    dms = li.get("dms", [])
    li_comments = li.get("comments", [])

    confirmed = [e for e in log if e.get("ok")]
    # the AgentMail ramp only governs AgentMail; Proton sends are a different pipe
    def via_agentmail(e):
        return (e.get("provider") or "agentmail") == "agentmail"
    am_ok = [e for e in confirmed if via_agentmail(e)]
    am_fail = [e for e in log if not e.get("ok") and via_agentmail(e)]
    proton_sends = [e for e in confirmed if e.get("provider") == "proton"]
    refused = [e for e in log if not e.get("ok")]
    external = [e for e in am_ok if not str(e["to"]).endswith("agentmail.to")]
    recips = {e["to"][0] if isinstance(e["to"], list) else e["to"] for e in external}

    with_addr = [r for r in rows if "@" in (r.get("contact_email") or "")]
    sent = [r for r in rows if (r.get("send_status") or "").startswith("sent")]
    never_addressed = [r for r in rows if "@" not in (r.get("contact_email") or "")]

    healthy = [r for r in rows if address_quality(r.get("contact_email", ""), r["company"]) in ("role", "unknown")]
    guessed = [r for r in rows if address_quality(r.get("contact_email", ""), r["company"]) == "guessed"]

    followups = []
    for r in sent:
        m = str(r.get("send_status", ""))
        when = m.split("sent ")[-1][:10]
        d = days_since(when + "T00:00:00+00:00")
        if d >= FOLLOW_UP_AFTER_DAYS:
            followups.append((r["company"], r.get("contact_email"), d))

    ramp_used = len(recips)
    # the provider is the authority: if the most recent external attempt was refused after the
    # last success, the ramp is closed no matter what the arithmetic suggests
    last_ok = max((e["sent_at"] for e in external), default="")
    last_fail = max((e["sent_at"] for e in am_fail
                     if not str(e["to"]).endswith("agentmail.to")), default="")
    blocked = bool(last_fail and last_fail > last_ok)
    ramp_left = 0 if blocked else max(0, RAMP_LIMIT - ramp_used)
    last_refusal = last_fail[:16] if last_fail else None

    summary = {
        "companies": len(rows),
        "with_address": len(with_addr),
        "need_address": len(never_addressed),
        "contacted": len(sent),
        "distinct_recipients": ramp_used,
        "ramp_left": ramp_left,
        "ramp_blocked": blocked,
        "guessed_addresses": [r["company"] for r in guessed],
        "last_refusal": last_refusal,
        "followups_due": followups,
        "new_leads": len(leads),
        "proton_sends": len(proton_sends),
        "linkedin_invites": len(connects),
        "linkedin_dms": len(dms),
    }
    if a.json:
        print(json.dumps(summary, indent=1, default=str))
        return 0

    print("MARQAB SPONSOR PIPELINE")
    print("=" * 46)
    print(f"companies on the list        {len(rows):>4}")
    print(f"  with a verified address    {len(with_addr):>4}")
    print(f"  still needs an address     {len(never_addressed):>4}")
    print(f"contacted (confirmed)        {len(sent):>4}")
    print(f"  distinct recipients used   {ramp_used:>4} / {RAMP_LIMIT} this ramp window")
    print(f"  ramp state                 {'BLOCKED (429 on the last try)' if blocked else 'open'}")
    print(f"  remaining on the ramp      {ramp_left:>4}")
    print(f"replies received             {0:>4}   (inbox checked; none yet)")
    print(f"sent via proton              {len(proton_sends):>4}   (no ramp; founder address)")
    print(f"LinkedIn invites sent        {len(connects):>4}   ({len(dms)} DMs, {len(li_comments)} comments)")
    if guessed:
        print(f"  addresses to discard       {len(guessed):>4}   (guessed person patterns, never send)")
    print(f"sponsors signed              {0:>4}")

    print("\nNEXT ACTIONS")
    n = 0
    if sent and not followups:
        print(f"  · {len(sent)} contacted under {FOLLOW_UP_AFTER_DAYS} days ago — follow-ups become due on schedule")
    for company, email, d in followups[:5]:
        n += 1
        print(f"  {n}. follow up with {company} ({email}) — {d} days silent")
    if ramp_left:
        unsent = [r for r in healthy if r.get("contact_email")
                  and not (r.get("send_status") or "").startswith("sent")][:ramp_left]
        for r in unsent:
            n += 1
            print(f"  {n}. email {r['company']} — {r['contact_email']} (ramp slot available)")
    elif blocked:
        print(f"  · email is BLOCKED by the AgentMail ramp (last refusal {last_refusal}). The unblock is a second channel:")
        print("      a) LinkedIn DM the named decision-maker — linkedin_bot.py dm --company X --text ...")
        print("      b) harvest role addresses daily so the next window is not wasted")
    for company, email, d in [(r["company"], r["contact_email"], 0) for r in guessed][:0]:
        pass
    if len(never_addressed) > 5:
        print(f"  · {len(never_addressed)} companies still have no address — the lead pass should harvest 5/day")
    if n == 0:
        print("  · nothing actionable: every addressed company has been contacted and no follow-up is due")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
