#!/usr/bin/env python3
"""Is the bot-screen Chrome still signed in to LinkedIn? Screenshot + text, no guessing."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

pw, browser, page = connect()
try:
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(5000)
    print("url:", page.url)
    print("title:", page.title())
    txt = page.evaluate("() => (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 300)")
    print("body:", txt)
    out = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cache/scratch/li_state.png"
    page.screenshot(path=out, full_page=False)
    print("shot:", out)
finally:
    pw.stop()
