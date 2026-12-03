#!/usr/bin/env python3
"""Delete one X post through the signed-in bot-screen Chrome (no API key needed).

  python3 ops/delete_tweet.py --id 2128311286412743037 [--yes]
"""
import argparse, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from playwright.sync_api import sync_playwright

CDP = "http://127.0.0.1:9333"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()

    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(CDP)
    ctx = browser.contexts[0]
    page = next((p for p in ctx.pages if not p.is_closed() and "x.com" in p.url), None) or ctx.new_page()
    page.set_default_timeout(45000)
    try:
        page.goto(f"https://x.com/i/web/status/{a.id}", wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        print("url:", page.url)
        has = page.evaluate("""() => {
          const t = document.querySelector('article[data-testid="tweet"]');
          return {article: !!t, text: t ? (t.innerText || '').slice(0, 120) : (document.body.innerText || '').slice(0, 160)};
        }""")
        print("tweet:", has)
        if not has.get("article"):
            print("STOP: tweet article not found (already gone, or not signed in)")
            return 0 if "unavailable" in (has.get("text") or "").lower() else 1
        if not a.yes:
            return 0

        caret = page.evaluate("""() => {
          const t = document.querySelector('article[data-testid="tweet"]');
          const b = t && t.querySelector('button[data-testid="caret"], button[aria-label="More"]');
          if (!b) return false;
          b.click(); return true;
        }""")
        print("caret clicked:", caret)
        if not caret:
            return 1
        page.wait_for_timeout(1500)
        items = page.evaluate("""() => [...document.querySelectorAll('[role="menuitem"]')].map(e => (e.innerText||'').trim()).slice(0,12)""")
        print("menu:", items)

        delclick = page.evaluate("""() => {
          const it = [...document.querySelectorAll('[role="menuitem"]')]
            .find(e => /^\\s*delete\\s*$/i.test((e.innerText || '').trim()));
          if (!it) return false;
          it.click(); return true;
        }""")
        print("delete clicked:", delclick)
        if not delclick:
            return 1
        page.wait_for_timeout(1500)
        conf = page.evaluate("""() => {
          const b = document.querySelector('button[data-testid="confirmationSheetConfirm"]')
                 || [...document.querySelectorAll('button')].find(x => /^\\s*delete\\s*$/i.test((x.innerText||'').trim()));
          if (!b) return false;
          b.click(); return true;
        }""")
        print("confirm clicked:", conf)
        page.wait_for_timeout(5000)
        page.goto(f"https://x.com/i/web/status/{a.id}", wait_until="domcontentloaded")
        page.wait_for_timeout(4000)
        gone = page.evaluate("""() => {
          const t = document.querySelector('article[data-testid="tweet"]');
          const body = (document.body.innerText || '').toLowerCase();
          return {article: !!t, unavailable: body.includes('this post is unavailable') || body.includes('doesn\\'t exist')};
        }""")
        print("after:", gone)
        return 0 if (gone.get("unavailable") or not gone.get("article")) else 1
    finally:
        pw.stop()


if __name__ == "__main__":
    raise SystemExit(main())
