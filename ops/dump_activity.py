#!/usr/bin/env python3
"""Dump the profile activity page as text + screenshot, so the delete can be aimed precisely."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

OUT = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cache/scratch/li_activity.png"
pw, browser, page = connect()
try:
    page.goto("https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/",
              wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    txt = page.evaluate("() => (document.body.innerText || '').replace(/\\n{2,}/g,'\\n')")
    print("url:", page.url)
    print("chars:", len(txt))
    print("---- first 1200 ----")
    print(txt[:1200])
    page.screenshot(path=OUT)
    print("shot:", OUT)
finally:
    pw.stop()
