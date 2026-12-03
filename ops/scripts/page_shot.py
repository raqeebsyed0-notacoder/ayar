#!/usr/bin/env python3
"""Screenshot a live page region with the bot-screen Chrome (CDP 9333).

Usage: python3 ops/scripts/page_shot.py <url> <out.png> [width] [height] [dark]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = sys.argv[1]
out = Path(sys.argv[2]).resolve()
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1440
height = int(sys.argv[4]) if len(sys.argv) > 4 else 700
dark = len(sys.argv) > 5 and sys.argv[5] == "dark"
selector = sys.argv[6] if len(sys.argv) > 6 else None

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9333")
    ctx = browser.contexts[0]
    page = ctx.new_page()
    page.set_viewport_size({"width": width, "height": height})
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.clearBrowserCache")
    if dark:
        page.emulate_media(color_scheme="dark")
    page.goto(url, wait_until="networkidle", timeout=45000)
    page.wait_for_timeout(1200)
    if selector:
        page.locator(selector).first.scroll_into_view_if_needed()
        page.wait_for_timeout(600)
    page.screenshot(path=str(out))
    page.close()
print(out)
