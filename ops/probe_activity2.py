#!/usr/bin/env python3
"""Find the real profile URL from the signed-in nav, then locate the post by its text."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

pw, browser, page = connect()
try:
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    me = page.evaluate("""() => {
      const a = [...document.querySelectorAll('a[href*="/in/"]')]
        .map(x => x.getAttribute('href') || '')
        .filter(h => h.includes('/in/') && !h.includes('recent-activity'));
      return a.slice(0, 6);
    }""")
    print("profile hrefs:", me)
    target = next((h for h in me if "ravoof" in h.lower()), me[0] if me else None)
    if not target:
        print("no profile link found")
        raise SystemExit(1)
    url = target.split("?")[0]
    if not url.startswith("http"):
        url = "https://www.linkedin.com" + url
    print("profile:", url)
    for suffix in ("/recent-activity/all/", "/recent-activity/posts/"):
        page.goto(url.rstrip("/") + suffix, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)
        for _ in range(3):
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(1000)
        info = page.evaluate("""() => {
          const nodes = [...document.querySelectorAll('div.feed-shared-update-v2, li.profile-creator-shared-feed-update__container, article, div[data-urn]')];
          return {url: location.href, n: nodes.length,
                  heads: nodes.slice(0,8).map(p => (p.innerText||'').replace(/\\s+/g,' ').slice(0,100))};
        }""")
        print("=" * 50)
        print(info["url"], "| nodes:", info["n"])
        for h in info["heads"]:
            print("  -", h)
finally:
    pw.stop()
