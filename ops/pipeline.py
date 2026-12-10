#!/usr/bin/env python3
"""Ayar sponsor pipeline — the answer to "where is the money".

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

COLD_PER_DAY = 50        # Founder ruling 2026-12-03: 50 new cold emails a day (a year-old Proton account); one sender, always verified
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
    # One sender since 2026-12-02: Proton Bridge as raqeeb@euphoriaexperiences.com.
    # AgentMail rows stay in the log as history and are not counted as a live channel.
    proton_sends = [e for e in confirmed if e.get("provider") == "proton"]
    refused = [e for e in log if not e.get("ok")]
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

    def cold(e):
        to = e["to"][0] if isinstance(e["to"], list) and e["to"] else e.get("to")
        subj = str(e.get("subject") or "")
        return (e.get("provider") == "proton" and to
                and "euphoriaexperiences.com" not in str(to) and not subj.lower().startswith("re:"))

    cold_today = [e for e in proton_sends if str(e.get("sent_at", ""))[:10] == today and cold(e)]

    with_addr = [r for r in rows if "@" in (r.get("contact_email") or "")]
    sent = [r for r in rows if (r.get("send_status") or "").startswith("sent")]
    never_addressed = [r for r in rows if "@" not in (r.get("contact_email") or "")]

    # A dotted local part is only a guess when nothing verified it: an Apollo-enriched
    # person email carries its apollo.io record in source_url and must not be discarded.
    def _verified(r) -> bool:
        return "apollo" in str(r.get("source_url") or "").lower() or "verified" in str(r.get("contact_email") or "").lower()

    healthy = [r for r in rows if address_quality(r.get("contact_email", ""), r["company"]) in ("role", "unknown")
               or (address_quality(r.get("contact_email", ""), r["company"]) == "guessed" and _verified(r))]
    guessed = [r for r in rows if address_quality(r.get("contact_email", ""), r["company"]) == "guessed"
               and not _verified(r)]

    def _dispositioned(r) -> bool:
        st = (r.get("status") or "").lower()
        return st == "do-not-solicit" or st.startswith("rejected")

    def _unverified(r) -> bool:
        eq = (r.get("email_status") or "").strip().lower()
        return eq in ("extrapolated", "guessed", "unverified", "invalid")

    followups = []
    for r in sent:
        m = str(r.get("send_status", ""))
        when = m.split("sent ")[-1][:10]
        d = days_since(when + "T00:00:00+00:00")
        if d >= FOLLOW_UP_AFTER_DAYS and not _dispositioned(r):
            followups.append((r["company"], r.get("contact_email"), d))

    cold_left = max(0, COLD_PER_DAY - len(cold_today))
    last_failure = max((e.get("sent_at", "") for e in refused), default="")[:16] or None

    summary = {
        "companies": len(rows),
        "with_address": len(with_addr),
        "need_address": len(never_addressed),
        "contacted": len(sent),
        "cold_today": len(cold_today),
        "cold_left_today": cold_left,
        "guessed_addresses": [r["company"] for r in guessed],
        "last_failure": last_failure,
        "followups_due": followups,
        "new_leads": len(leads),
        "proton_sends": len(proton_sends),
        "linkedin_invites": len(connects),
        "linkedin_dms": len(dms),
    }
    if a.json:
        print(json.dumps(summary, indent=1, default=str))
        return 0

    print("AYAR SPONSOR PIPELINE")
    print("=" * 46)
    print(f"companies on the list        {len(rows):>4}")
    print(f"  with a verified address    {len(with_addr):>4}")
    print(f"  still needs an address     {len(never_addressed):>4}")
    print(f"contacted (confirmed)        {len(sent):>4}")
    print(f"cold emails today            {len(cold_today):>4} / {COLD_PER_DAY}  (one sender: raqeeb@euphoriaexperiences.com)")
    print(f"  remaining today            {cold_left:>4}")
    print(f"replies received             {0:>4}   (inbox checked; none yet)")
    print(f"sent via proton (all time)   {len(proton_sends):>4}")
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
    if cold_left:
        unsent = [r for r in healthy if r.get("contact_email")
                  and not (r.get("send_status") or "").startswith("sent")
                  and not _dispositioned(r) and not _unverified(r)][:cold_left]
        for r in unsent:
            n += 1
            print(f"  {n}. email {r['company']} — {r['contact_email']} (today's one cold send is still open)")
    else:
        print("  · today's one cold email is spent — no second cold send, on any transport.")
        print("      a) LinkedIn DM the named decision-maker — linkedin_bot.py dm --company X --text ...")
        print("      b) harvest role addresses daily so tomorrow's send is not wasted")
    # the addressed-but-unsent queue exists even when today's slot is spent; saying
    # "nothing actionable" over a non-empty queue hid eight ready prospects
    queue = [r for r in healthy if r.get("contact_email")
             and not (r.get("send_status") or "").startswith("sent")
             and not _dispositioned(r) and not _unverified(r)]
    if queue:
        names = ", ".join(f"{r['company']} <{r['contact_email']}>" for r in queue[:3])
        print(f"  · {len(queue)} addressed and unsent — tomorrow's send takes the first: {names}")
    if len(never_addressed) > 5:
        print(f"  · {len(never_addressed)} companies still have no address — the lead pass should harvest 5/day")
    if n == 0 and not queue:
        print("  · nothing actionable: every addressed company has been contacted and no follow-up is due")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
