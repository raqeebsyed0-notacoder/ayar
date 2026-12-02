#!/usr/bin/env python3
"""Marqab self-audit: why are we failing, and what does the evidence say to fix.

Measures output against target, not vibes. Prints markdown; the learning job reads it,
acts on one finding, and writes the page to the vault.

  python3 ops/weekly_audit.py            # last 7 days
  python3 ops/weekly_audit.py --days 3
"""
from __future__ import annotations
import argparse, csv, datetime, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
JOBS = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cron/jobs.json")

TARGET = {                     # per week, from the operating plan
    "linkedin_posts": 7,
    "linkedin_articles": 3,
    "linkedin_comments": 7,
    "x_posts": 12,
    "reddit": 7,
    "emails": 15,
    "site_commits": 5,
}


def read(rel, default):
    try:
        return json.loads((ROOT / rel).read_text())
    except Exception:
        return default


def within(entry: dict, key: str, days: int) -> bool:
    try:
        d = datetime.datetime.fromisoformat(str(entry.get(key, ""))[:19])
    except Exception:
        return False
    return (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - d).days < days


def counts(days: int) -> dict:
    li = read("data/linkedin.json", {})
    x = read("data/x.json", {})
    log = read("data/outreach.json", [])
    reddit = read("data/reddit.json", {})
    # a message to ourselves proves the pipe, not the outreach
    ok = [e for e in log if e.get("ok") and within(e, "sent_at", days)
          and not str(e.get("to", "")).endswith(("agentmail.to", "euphoriaexperiences.com"))]
    out = {
        "linkedin_posts": sum(1 for e in li.get("posts", []) if within(e, "at", days)),
        "linkedin_comments": sum(1 for e in li.get("comments", []) if within(e, "at", days)),
        "linkedin_articles": 0,   # articles are logged in ops/reports/articles.md
        "x_posts": sum(1 for e in x.get("posts", []) if within(e, "at", days)),
        "reddit": len(reddit.get("posts", [])) + len(reddit.get("comments", [])),
        "emails": len(ok),
        "site_commits": 0,
    }
    art = ROOT / "ops/reports/articles.md"
    if art.exists():
        out["linkedin_articles"] = sum(1 for l in art.read_text().splitlines()
                                       if l.startswith("- ") and within({"at": l[2:12] + "T00:00:00"}, "at", days))
    try:
        g = subprocess.run(["git", "log", f"--since={days} days ago", "--oneline"],
                           cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
        out["site_commits"] = len([l for l in g.splitlines() if l.strip()])
    except Exception:
        pass
    return out


def cron_health(days: int) -> dict:
    try:
        jobs = json.loads(JOBS.read_text())["jobs"]
    except Exception:
        return {"active": 0, "never_ran": [], "failing": []}
    active = [j for j in jobs if j.get("enabled")]
    never = [j["name"] for j in active if not j.get("last_run_at")]
    failing = [f"{j['name']} ({j.get('last_status')})" for j in active
               if j.get("last_status") in ("error", "failed")]
    return {"active": len(active), "never_ran": never, "failing": failing}


def site() -> dict:
    try:
        r = subprocess.run([sys.executable, "ops/verify.py"], cwd=ROOT, capture_output=True, text=True, timeout=120)
        first = (r.stdout or "").splitlines()[0]
        d = {}
        for part in first.split():
            if "=" in part:
                k, v = part.split("=", 1)
                if v.isdigit():
                    d[k] = int(v)
        return d
    except Exception:
        return {}


def week_over_week(days: int) -> dict:
    """Same measurements for the previous window, for a real comparison."""
    now = counts(days)
    log = read("data/outreach.json", [])
    prev_ok = [e for e in log if e.get("ok")
               and not str(e.get("to", "")).endswith(("agentmail.to", "euphoriaexperiences.com"))
               and not within(e, "sent_at", days)
               and within(e, "sent_at", days * 2)]
    return {"emails_prev": len(prev_ok)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    c = counts(a.days); ch = cron_health(a.days); s = site(); prev = week_over_week(a.days)

    rows, gaps = [], []
    for k, target in TARGET.items():
        val = c.get(k, 0)
        pct = round(100 * val / target) if target else 0
        rows.append(f"| {k.replace('_',' ')} | {val} | {target} | {pct}% |")
        if val < target * 0.6:
            gaps.append((k, val, target))

    print(f"# Marqab self-audit — last {a.days} days\n")
    print(f"Generated {datetime.datetime.now():%Y-%m-%d %H:%M} Riyadh from files, not memory.\n")
    print("## Output against target\n")
    print("| What | Actual | Target | Attainment |")
    print("|---|---|---|---|")
    print("\n".join(rows))
    print(f"\n## Site\n")
    print(f"- routes {s.get('pages','?')} · links {s.get('links_checked','?')} · errors {s.get('errors','?')}")
    print(f"\n## Crons\n")
    print(f"- {ch['active']} active · failing: {', '.join(ch['failing']) or 'none'}")
    if ch["never_ran"]:
        print(f"- never fired yet: {', '.join(ch['never_ran'][:6])}")
    print(f"\n## Where we are failing\n")
    if not gaps:
        print("- nothing is below 60% of target this window")
    for k, val, target in gaps:
        print(f"- **{k.replace('_',' ')}**: {val} of {target} — {round(100*val/target)}% of target")
    print(f"\n## Emails\n")
    print(f"- {c['emails']} confirmed in this window, {prev['emails_prev']} in the window before")
    print("\n## Diagnosis\n")
    if c["emails"] == 0:
        print("- No outreach left the building: check the AgentMail ramp and whether Proton was used as fallback.")
    if c["linkedin_posts"] < 3:
        print("- Content cadence is the weakest link; without posts there is no audience for any offer.")
    if c["linkedin_comments"] == 0:
        print("- No comments means no borrowed reach: the reply-guy play from the Alex Finn tier-0 playbook is unused.")
    print("\n## The one change this window\n")
    print("- pick from the diagnosis above, implement it, and record it in marqab/learning/<date>.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
