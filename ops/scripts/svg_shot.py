#!/usr/bin/env python3
"""Rasterize an SVG using the bot-screen Chrome over CDP, so it can be looked at.

Usage: python3 ops/scripts/svg_shot.py <input.svg> <out.png> [width] [background]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

src = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
width = int(sys.argv[3]) if len(sys.argv) > 3 else 900
bg = sys.argv[4] if len(sys.argv) > 4 else "#f7f5ef"

svg = src.read_text(encoding="utf-8")
# strip the XML prolog; inline the markup so no file:// access is needed
svg = svg.split("?>", 1)[-1].strip()
svg = svg.replace("<svg ", f'<svg style="width:{width}px;height:auto" ', 1)

html = f"""<!doctype html><html><body style="margin:0;background:{bg};display:grid;place-items:center;height:100vh">
{svg}
</body></html>"""

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9333")
    ctx = browser.contexts[0]
    page = ctx.new_page()
    page.set_viewport_size({"width": width + 120, "height": 520})
    page.set_content(html)
    page.wait_for_timeout(700)
    page.screenshot(path=str(out), scale="device")
    page.close()
print(out)
