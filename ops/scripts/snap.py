#!/usr/bin/env python3
"""Screenshot one page at given widths in a given locale, with viewport assertions.

usage: snap.py <path> <label> [widths comma]
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "https://marqab-orpin.vercel.app"
path = sys.argv[1]
label = sys.argv[2]
widths = [int(x) for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else ["390", "768", "1440"])]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for w in widths:
        pg = b.new_page(viewport={"width": w, "height": 900})
        pg.goto(BASE + path, wait_until="networkidle")
        assert pg.evaluate("innerWidth") == w, f"viewport ignored at {w}"
        pg.evaluate("window.scrollTo(0, 0)")
        slug = "root" if path == "/" else path.strip("/").replace("/", "-")
        out = f"/home/euphoria/marqab/ops/state/{label}_{slug}_{w}.png"
        pg.screenshot(path=out, full_page=False)
        print("wrote", out, "scrollHeight", pg.evaluate("document.documentElement.scrollHeight"))
        pg.close()
    b.close()
