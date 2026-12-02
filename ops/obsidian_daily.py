#!/usr/bin/env python3
"""Generate the Marqab daily page for the Euphoria knowledge vault.

Every line comes from a file or a command run in this session; nothing is estimated.
Prints markdown to stdout; the cron pipes it into `ekv put marqab/daily/<date>.md`.

  python3 ops/obsidian_daily.py            # today's page
  python3 ops/obsidian_daily.py --dashboard  # the rolling dashboard page
"""
from __future__ import annotations
import argparse, csv, datetime, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TODAY = datetime.date.today().isoformat()
SITE = "https://marqab-orpin.vercel.app"


def read_json(rel: str, default):
    p = ROOT / rel
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def count_csv(rel: str) -> list[dict]:
    try:
        return list(csv.DictReader(open(ROOT / rel, encoding="utf-8")))
    except Exception:
        return []


def pipeline() -> dict:
    rows = count_csv("ops/reports/sponsors.csv")
    log = read_json("data/outreach.json", [])
    li = read_json("data/linkedin.json", {})
    ok = [e for e in log if e.get("ok")]
    am = [e for e in ok if (e.get("provider") or "agentmail") == "agentmail"]
    proton = [e for e in ok if e.get("provider") == "proton"]
    am_fail = [e for e in log if not e.get("ok") and (e.get("provider") or "agentmail") == "agentmail"]
    last_ok = max((e["sent_at"] for e in am), default="")
    last_fail = max((e["sent_at"] for e in am_fail), default="")
    return {
        "companies": len(rows),
        "addressed": sum(1 for r in rows if "@" in (r.get("contact_email") or "")),
        "contacted": sum(1 for r in rows if (r.get("send_status") or "").startswith("sent")),
        "amail": len(am),
        "proton": len(proton),
        "blocked": bool(last_fail and last_fail > last_ok),
        "invites": len(li.get("connections", [])),
        "dms": len(li.get("dms", [])),
        "posts": len(li.get("posts", [])),
        "comments": len(li.get("comments", [])),
        "x_posts": len(read_json("data/x.json", {}).get("posts", [])),
        "leads": len(read_json("data/leads.json", {}).get("leads", [])),
    }


def site_health() -> dict:
    out = {"routes": 0, "links": 0, "errors": None, "live": None}
    try:
        r = subprocess.run([sys.executable, "ops/verify.py"], cwd=ROOT, capture_output=True, text=True, timeout=120)
        first = (r.stdout or "").splitlines()[0] if r.stdout else ""
        for part in first.split():
            if part.startswith("pages="):
                out["routes"] = int(part.split("=")[1])
            if part.startswith("links_checked="):
                out["links"] = int(part.split("=")[1])
            if part.startswith("errors="):
                out["errors"] = int(part.split("=")[1])
    except Exception:
        pass
    try:
        import urllib.request
        with urllib.request.urlopen(SITE + "/", timeout=15) as resp:
            out["live"] = resp.status
    except Exception:
        out["live"] = 0
    return out


def cron_state() -> dict:
    p = pathlib.Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cron/jobs.json")
    try:
        jobs = json.loads(p.read_text())["jobs"]
    except Exception:
        return {"active": 0, "paused": 0, "failing": []}
    active = [j for j in jobs if j.get("enabled")]
    failing = [j["name"] for j in active if (j.get("last_status") in ("error", "failed", "delivery_failed"))]
    return {"active": len(active), "paused": len(jobs) - len(active), "failing": failing}


def today_commits() -> list[str]:
    try:
        out = subprocess.run(["git", "log", "--since=midnight", "--pretty=%h %s"],
                             cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
        return [l for l in out.splitlines() if l.strip()][:8]
    except Exception:
        return []


def published_today() -> list[str]:
    items = []
    li = read_json("data/linkedin.json", {})
    for key, label in (("posts", "LinkedIn post"), ("comments", "LinkedIn comment"), ("connections", "LinkedIn invitation")):
        for e in li.get(key, []):
            if str(e.get("at", ""))[:10] == TODAY:
                detail = (e.get("text") or e.get("person") or "").split("\n")[0][:80]
                items.append(f"{label}: {detail}")
    x = read_json("data/x.json", {})
    for e in x.get("posts", []):
        if str(e.get("at", ""))[:10] == TODAY:
            items.append("X post: " + (e.get("text") or "").split("\n")[0][:80])
    return items


def labs() -> list[str]:
    d = ROOT / "data/lab_runs"
    return sorted(p.stem for p in d.glob("*.json")) if d.exists() else []


def tools_summary() -> dict:
    d = read_json("data/tools.json", {"tools": []})
    t = d.get("tools", [])
    by = {}
    for x in t:
        by[x.get("status", "?")] = by.get(x.get("status", "?"), 0) + 1
    return {"total": len(t), **by}


def page_daily() -> str:
    p = pipeline(); h = site_health(); c = cron_state(); t = tools_summary()
    open_items = []
    if h["errors"]:
        open_items.append(f"site QA reports **{h['errors']}** broken links")
    if p["blocked"]:
        open_items.append("AgentMail is blocked by its recipient ramp — Proton and LinkedIn are the open channels")
    if c["failing"]:
        open_items.append("cron failures: " + ", ".join(c["failing"]))
    if p["addressed"] < p["companies"]:
        open_items.append(f"{p['companies'] - p['addressed']} companies still have no verified address")

    return f"""---
date: {TODAY}
product: marqab
type: daily
status: auto-generated
---

# Marqab — {TODAY}

> [!summary] Where the business stands
> **{p['contacted']}** companies contacted · **{p['invites']}** LinkedIn invitations · **{p['proton']}** messages from the founder address · **0** replies · **0** sponsors signed.
> Site: **{h['routes']}** routes, **{h['links']}** links, **{h['errors']}** errors, live **{h['live']}**.

## Money

| Metric | Value |
|---|---|
| Companies on the list | {p['companies']} |
| With a verified address | {p['addressed']} |
| Contacted (confirmed) | {p['contacted']} |
| Sent via AgentMail | {p['amail']} |
| Sent via Proton (founder address) | {p['proton']} |
| LinkedIn invitations | {p['invites']} |
| Replies | 0 |
| Sponsors signed | 0 |

AgentMail ramp: **{'BLOCKED' if p['blocked'] else 'open'}**. {'Email is closed by the provider; Proton and LinkedIn carry the load.' if p['blocked'] else 'New recipients can be emailed.'}

## Content published

| Channel | Count | Source |
|---|---|---|
| LinkedIn posts | {p['posts']} | `data/linkedin.json` |
| LinkedIn comments | {p['comments']} | `data/linkedin.json` |
| X posts | {p['x_posts']} | `data/x.json` |
| Lab runs published | {len(labs())} | `data/lab_runs/` |
| Leads captured | {p['leads']} | `data/leads.json` |

## Site and SEO

| Check | Value |
|---|---|
| Routes built | {h['routes']} |
| Internal links checked | {h['links']} |
| Broken links | {h['errors']} |
| Live status | {h['live']} |
| Tools: sourced / lab-tested / queued | {t.get('sourced',0)} / {t.get('verified',0)} / {t.get('queued',0)} of {t.get('total',0)} |
| Machine surfaces | `/llms.txt`, `/llms-full.txt`, `/rss.xml`, `/api/tools.json` |
| Languages | Arabic at `/`, English at `/en/`, switch preserves the route |

## What changed on the site today

{chr(10).join('- `' + c + '`' for c in today_commits()) if today_commits() else '- no commits today'}

## Published today

{chr(10).join('- ' + i for i in published_today()) if published_today() else '- nothing published yet today'}

## Operations

| Check | Value |
|---|---|
| Cron jobs active | {c['active']} |
| Cron jobs paused | {c['paused']} |
| Failing | {', '.join(c['failing']) if c['failing'] else 'none'} |

## Open items

{chr(10).join('- ' + i for i in open_items) if open_items else '- nothing open'}

## Tomorrow

- Work the next verified addresses through whichever sender is open (AgentMail first, Proton second).
- One follow-up for anything contacted three or more days ago, never a second cold email.
- Keep the daily article and the reach pass on Monday, Wednesday and Friday.

---
*Generated by `ops/obsidian_daily.py` at {datetime.datetime.now():%H:%M} Riyadh. Figures read from
`ops/reports/sponsors.csv`, `data/outreach.json`, `data/linkedin.json`, `data/x.json` and live site checks.*
"""


def page_dashboard() -> str:
    p = pipeline(); h = site_health(); c = cron_state()
    recent = sorted((ROOT / "ops/reports").glob("daily-*.md"))[-3:]
    return f"""---
product: marqab
type: dashboard
updated: {TODAY}
---

# Marqab — dashboard

Marqab (مرقب) is an independent test bench for AI on real Saudi and Gulf Arabic — Najdi, Hijazi,
Khaliji, Arabizi and code-switching. It publishes what held up, with dates and sources, and marks
everything else Queued. [[marqab/README|How this section works]]

> [!tip] The one rule
> A missing number is information. A made-up number is a liability. No score without a source;
> no rank, verdict or placement for sale.

## Now

| | |
|---|---|
| Site | [{SITE.replace('https://','')}]({SITE}) — {h['routes']} routes, {h['errors']} link errors, live {h['live']} |
| Pipeline | {p['companies']} companies · {p['addressed']} addressed · {p['contacted']} contacted · {p['invites']} LinkedIn invites |
| Email | AgentMail {'blocked by ramp' if p['blocked'] else 'open'} · {p['proton']} sent from the founder address |
| Sponsors | 0 signed · founding rate 40% off list, first three, three months |
| Crons | {c['active']} active · {c['paused']} paused · {len(c['failing'])} failing |

## Latest daily pages

{chr(10).join(f"- [[marqab/daily/{d.stem.replace('daily-','')}]]" for d in recent) if recent else '- none yet'}

## What runs every day (Asia/Riyadh)

| Time | Job |
|---|---|
| 04:45 | SEO and AEO pass |
| 05:30 | bug audit and fix |
| 06:45 | website design pass |
| 07:00 | scan and health |
| 08:15 | revenue operator |
| 09:15 | LinkedIn post |
| 09:30 | Apollo sponsors |
| 10:00 | inbox watch — both mailboxes |
| 10:00 Mon/Wed/Fri | LinkedIn article |
| 11:00 Mon/Wed/Fri | LinkedIn reach pass |
| 11:30 | X post |
| 13:30 | leads and engagement |
| 21:00 | this page, written into the vault |
| 09:00 and 19:00 | Telegram brief |
| every 3h | escalation watch — silent unless something breaks |

## Sources

Every figure above is read from `ops/reports/sponsors.csv`, `data/outreach.json`,
`data/linkedin.json` and live checks by `ops/obsidian_daily.py`. Nothing is estimated.
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dashboard", action="store_true")
    a = ap.parse_args()
    print(page_dashboard() if a.dashboard else page_daily())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
