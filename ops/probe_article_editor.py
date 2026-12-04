#!/usr/bin/env python3
"""Probe the LinkedIn article editor: what inputs exist, so publishing is aimed, not guessed."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

OUT = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/cache/scratch/li_editor.png"
pw, browser, page = connect()
try:
    page.goto("https://www.linkedin.com/article/new", wait_until="domcontentloaded")
    page.wait_for_timeout(9000)
    print("url:", page.url)
    print("title:", page.title()[:80])
    info = page.evaluate("""() => {
      const vis = el => el && el.offsetParent !== null;
      return {
        inputs: [...document.querySelectorAll('input, textarea')].filter(vis)
          .map(e => ({tag: e.tagName, type: e.type, ph: e.placeholder || '', aria: e.getAttribute('aria-label') || '', cls: (e.className||'').toString().slice(0,40)})).slice(0, 10),
        editables: [...document.querySelectorAll('[contenteditable="true"]')].filter(vis)
          .map(e => ({cls: (e.className||'').toString().slice(0,50), aria: e.getAttribute('aria-label') || '', role: e.getAttribute('role') || ''})).slice(0, 10),
        buttons: [...document.querySelectorAll('button')].filter(vis)
          .map(e => (e.innerText || e.getAttribute('aria-label') || '').trim()).filter(Boolean).slice(0, 22),
        bodyHint: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 180)
      };
    }""")
    for k, v in info.items():
        print(k, ":", v)
    page.screenshot(path=OUT)
    print("shot:", OUT)
finally:
    pw.stop()
