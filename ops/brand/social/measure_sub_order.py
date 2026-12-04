#!/usr/bin/env python3
"""Measure the painted order of the Arabic sub-sentence numbers (prose, not the big stats)."""
import pathlib
from playwright.sync_api import sync_playwright

HTML = pathlib.Path("/home/euphoria/ayar/ops/brand/social/day01.html")

JS = """() => {
  const p = document.querySelector('p.sub');
  if (!p) return null;
  const chars = [];
  const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT);
  let n;
  const r = document.createRange();
  while ((n = walker.nextNode())) {
    for (let i = 0; i < n.textContent.length; i++) {
      r.setStart(n, i); r.setEnd(n, i + 1);
      const rect = r.getBoundingClientRect();
      if (rect.width > 0) chars.push({ch: n.textContent[i], x: Math.round(rect.x), y: Math.round(rect.y)});
    }
  }
  // keep the first visual line's number-ish chars, ordered left to right
  const digits = chars.filter(c => /[\\u0660-\\u0669\\u066A\\u0025\\u2013\\u200E]/.test(c.ch));
  digits.sort((a, b) => a.x - b.x);
  return digits.map(c => c.ch).join('');
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 2000, "height": 2000})
    pg.goto(HTML.as_uri(), wait_until="load")
    pg.wait_for_timeout(400)
    print("painted order of number glyphs in .sub:", repr(pg.evaluate(JS)))
    b.close()
