#!/usr/bin/env python3
"""Compare the AR and EN homepages: structure from the DOM, plus banded screenshots.

Usage: python3 ops/scripts/compare_home.py
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path('/home/euphoria/ayar/ops/state')
PAGES = {'en': 'https://ayar-orpin.vercel.app/en/', 'ar': 'https://ayar-orpin.vercel.app/ar/'}

JS = """(() => {
  const q = s => [...document.querySelectorAll(s)].map(e => e.innerText.trim()).filter(Boolean);
  const secs = [...document.querySelectorAll('main section, section')].map(s => ({
    cls: (s.className || '').toString().slice(0, 40),
    h: (s.querySelector('h1,h2,h3') || {}).innerText || '',
    text: (s.innerText || '').trim().length
  }));
  return {
    title: document.title,
    dir: document.documentElement.getAttribute('dir'),
    lang: document.documentElement.getAttribute('lang'),
    h1: q('h1'),
    h2: q('h2').slice(0, 14),
    h3: q('h3').slice(0, 12),
    sections: secs.slice(0, 14),
    bodyChars: (document.body.innerText || '').length,
    links: [...document.querySelectorAll('a')].length,
    images: [...document.querySelectorAll('img')].length,
    scrollH: document.documentElement.scrollHeight,
  };
})()"""

res = {}
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9333")
    ctx = browser.contexts[0]
    while len(ctx.pages) > 6:
        ctx.pages[-1].close()
    for key, url in PAGES.items():
        page = ctx.new_page()
        page.set_viewport_size({"width": 1440, "height": 900})
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.clearBrowserCache")
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(1200)
        res[key] = page.evaluate(JS)
        page.screenshot(path=str(OUT / f'home-{key}-top.png'), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
        page.evaluate("window.scrollTo(0, 1600)")
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / f'home-{key}-mid.png'), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
        page.close()

for key in ('en', 'ar'):
    d = res[key]
    print(f"\n===== {key.upper()} =====")
    print("title:", d['title'])
    print("lang/dir:", d['lang'], d['dir'], "| scrollH:", d['scrollH'], "| bodyChars:", d['bodyChars'],
          "| links:", d['links'], "| images:", d['images'])
    print("h1:", d['h1'])
    print("h2:", json.dumps(d['h2'], ensure_ascii=False))
    print("sections:")
    for s in d['sections']:
        print(f"   [{s['cls']}] {s['h'][:60]!r} chars={s['text']}")
