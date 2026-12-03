#!/usr/bin/env python3
"""Print what the profile activity page actually shows, so a delete can target the real post."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

pw, browser, page = connect()
try:
    for url in ("https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/",
                "https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/posts/"):
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)
        info = page.evaluate("""() => {
          const posts = [...document.querySelectorAll('div.feed-shared-update-v2, article, li.profile-creator-shared-feed-update__container, div[data-urn]')];
          return {url: location.href, count: posts.length,
                  heads: posts.slice(0,6).map(p => (p.innerText||'').replace(/\\s+/g,' ').slice(0,110))};
        }""")
        print("=" * 60)
        print(info["url"], "| containers:", info["count"])
        for h in info["heads"]:
            print("  -", h)
finally:
    pw.stop()
