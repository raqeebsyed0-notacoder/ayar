#!/usr/bin/env python3
"""X outreach on the bot screen: one private DM per target, carrying the single question.

  python3 ops/x_outreach.py --handles wittify_ai,trynateq --dry-run
  python3 ops/x_outreach.py --handles wittify_ai

Uses the logged-in Chrome on CDP 9333 (no API key). Records every send in data/x_outreach.json.
A profile with no Message control (DMs closed) is reported, never worked around.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from datetime import datetime

LOG = pathlib.Path(__file__).resolve().parents[1] / "data/x_outreach.json"
NOTE = ("مرحباً، أنا من عيار، منصة اختبار مستقلة للعربية التي يتحدثها الناس فعلًا. "
        "سؤالي واحد: كيف تقيسون دقتكم في اللهجة النجدية، ومن قاسها لكم من جهة مستقلة؟")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--handles", required=True)
    ap.add_argument("--text", default=NOTE)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    from playwright.sync_api import sync_playwright

    rows = json.loads(LOG.read_text()) if LOG.exists() else []
    done = {r["handle"].lower() for r in rows if r.get("status") == "sent"}
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
        ctx = b.contexts[0]
        page = ctx.new_page()
        for h in [x.strip().lstrip("@") for x in a.handles.split(",") if x.strip()]:
            if h.lower() in done:
                print(f"SKIP {h}: already messaged"); continue
            page.goto(f"https://x.com/{h}", wait_until="domcontentloaded")
            page.wait_for_timeout(4500)
            btn = page.query_selector('[data-testid="sendDMFromProfile"]')
            if not btn:
                print(f"NO-DM {h}: profile offers no Message control"); out.append({"handle": h, "status": "no-dm", "at": datetime.now().astimezone().isoformat(timespec="seconds")}); continue
            if a.dry_run:
                print(f"DRY {h}: Message control found"); continue
            btn.click()
            page.wait_for_selector('[data-testid="dmComposerTextInput"]', timeout=20000)
            page.wait_for_timeout(1200)
            ed = page.query_selector('[data-testid="dmComposerTextInput"]')
            ed.click()
            for chunk in [a.text[i:i + 120] for i in range(0, len(a.text), 120)]:
                page.keyboard.insert_text(chunk)
                page.wait_for_timeout(250)
            send = page.query_selector('[data-testid="dmComposerSendButton"]')
            if not send:
                print(f"FAIL {h}: send button absent"); out.append({"handle": h, "status": "no-send", "at": datetime.now().astimezone().isoformat(timespec="seconds")}); continue
            send.click()
            page.wait_for_timeout(3500)
            left = page.query_selector('[data-testid="dmComposerTextInput"]')
            typed = (left.inner_text() if left else "") or ""
            ok = a.text[:25] not in typed
            print(("SENT " if ok else "FAIL ") + h)
            out.append({"handle": h, "status": "sent" if ok else "fail", "text": a.text,
                        "at": datetime.now().astimezone().isoformat(timespec="seconds")})
            time.sleep(2)
        page.close()

    if out and not a.dry_run:
        LOG.write_text(json.dumps(rows + out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
