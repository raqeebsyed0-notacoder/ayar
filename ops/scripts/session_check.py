#!/usr/bin/env python3
"""Report which accounts are actually logged in on the bot-screen Chrome.

Attaches to the persistent profile over CDP (127.0.0.1:9333) and checks for
session cookies, not page titles — a title can say "Inbox" while the session is
dead. Never prints cookie values, only presence and count.

  python3 ops/scripts/session_check.py
"""
import json, sys

CDP = "http://127.0.0.1:9333"
SITES = {
    "google":   "https://mail.google.com",
    "linkedin": "https://www.linkedin.com",
    "x":        "https://x.com",
    "reddit":   "https://www.reddit.com",
    "beehiiv":  "https://app.beehiiv.com",
}
SESSION_COOKIE = {
    "google": ["SID", "__Secure-1PSID", "SAPISID"],
    "linkedin": ["li_at"],
    "x": ["auth_token"],
    "reddit": ["reddit_session"],
    "beehiiv": ["bh_app_signed_in", "_swarm_session"],  # beehiiv sets these only when signed in
}


def main() -> int:
    from playwright.sync_api import sync_playwright
    try:
        pw = sync_playwright().start()
        browser = pw.chromium.connect_over_cdp(CDP)
    except Exception as e:
        print(f"Chrome is not reachable on {CDP}: {str(e)[:120]}")
        return 1

    ctx = browser.contexts[0]
    print(f"browser: {browser.browser_type.name} · contexts {len(browser.contexts)}")
    rows = []
    for name, url in SITES.items():
        try:
            names = {c.get("name","") for c in ctx.cookies([url])}
        except Exception:
            names = set()
        # strict: only the cookie that cannot exist while signed out. Anything looser
        # (JSESSIONID, analytics "session" ids) is present on logged-out pages too.
        hit = [c for c in SESSION_COOKIE[name] if c in names]
        rows.append((name, len(names), bool(hit), hit[:2]))

    print(f"\n{'site':10} {'cookies':>7}  {'signed in':10} proof")
    for name, n, ok, hit in rows:
        print(f"{name:10} {n:7}  {'YES' if ok else 'no':10} {', '.join(hit) if hit else '—'}")
    browser.close(); pw.stop()
    signed = sum(1 for r in rows if r[2])
    print(f"\n{signed}/{len(rows)} accounts signed in")
    return 0 if signed == len(rows) else 2


if __name__ == "__main__":
    sys.exit(main())
