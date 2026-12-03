#!/usr/bin/env python3
"""Weekly progress report for the founder. Deterministic numbers, no adjectives.

Run: python3 ops/report.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "ops" / "reports"


def main() -> None:
    tools = json.loads((ROOT / "data" / "tools.json").read_text(encoding="utf-8"))["tools"]
    prompts = json.loads((ROOT / "data" / "prompts.json").read_text(encoding="utf-8"))["prompts"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    by_status = {"sourced": [], "verified": [], "queued": []}
    for t in tools:
        by_status.setdefault(t["status"], []).append(t)
    scored = [t for t in tools if t["scores"]["gulf_dialect"] is not None]

    latest_scan = sorted(REPORTS.glob("scan-*.json"))
    scan_line = "no scan recorded yet"
    if latest_scan:
        s = json.loads(latest_scan[-1].read_text())
        scan_line = (f"{s['up']}/{s['checked']} reachable, {s['down']} failing, "
                     f"{s['changed']} changed ({s['date']})")

    pages = len(list((ROOT / "dist").rglob("index.html"))) if (ROOT / "dist").exists() else 0

    out = [
        f"# Ayar — progress report {today}",
        "",
        "## Inventory",
        f"- tools indexed: **{len(tools)}** ({len(by_status['sourced'])} sourced, "
        f"{len(by_status.get('verified', []))} lab-tested, {len(by_status['queued'])} queued)",
        f"- tools with a dialect score: **{len(scored)}**",
        f"- prompts in library: **{len(prompts)}**",
        f"- pages generated: **{pages}**",
        f"- link/vendor health: {scan_line}",
        "",
        "## The gap (what the business exists to report)",
        "",
        "| tool | general/MSA | dialect | gap |",
        "|---|---|---|---|",
    ]
    for t in scored:
        msa = t["scores"]["msa"]
        dia = t["scores"]["gulf_dialect"]
        gap = "—" if msa is None else f"{msa - dia:.0f}"
        out.append(f"| {t['name']} | {'—' if msa is None else f'{msa:g}%'} | {dia:g}% | {gap} |")

    out += ["", "## Queue (next 5 to promote from Queued)", ""]
    for t in by_status["queued"][:5]:
        out.append(f"- {t['name']} — {t['vendor']}")

    out += ["", "## This week's actions", "",
            "- [ ] promote 1 tool Queued -> Sourced/Lab-tested",
            "- [ ] publish 1 issue of The Watch",
            "- [ ] 5 sponsor outreach emails",
            "- [ ] re-verify licences and prices for changed pages",
            "- [ ] check Search Console + AI referrer logs",
            "",
            "## Blockers needing the founder", "",
            "- custom domain — ayar.com.sa/.com/.net/.dev are taken by other parties; ayar.sa is free at SaudiNIC (needs an account); purchase is a Founder decision",
            "- newsletter provider account (Buttondown) + API key",
            "- payment rail for sponsor invoices",
            "",
            "## Next week", "",
            "- run the dialect pack against 2 queued tools and publish the first Lab-tested score",
            "- ship the /ar/ tool pages (Arabic translations of the 4 top tools)",
            ""]
    REPORTS.mkdir(parents=True, exist_ok=True)
    p = REPORTS / f"report-{today}.md"
    p.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\n-> {p}")


if __name__ == "__main__":
    main()
