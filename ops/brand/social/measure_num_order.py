#!/usr/bin/env python3
"""Measure visual order of the Arabic-Indic number runs: does ٤٨–٩٣ actually paint 4-8 first?"""
import pathlib, unicodedata
from playwright.sync_api import sync_playwright

HTML = pathlib.Path("/home/euphoria/ayar/ops/brand/social/day01.html")

JS = """() => {
  const out = [];
  document.querySelectorAll('div.num').forEach(span => {
    const chars = [];
    const r = document.createRange();
    const walker = document.createTreeWalker(span, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      for (let i = 0; i < node.textContent.length; i++) {
        r.setStart(node, i); r.setEnd(node, i + 1);
        const rect = r.getBoundingClientRect();
        if (rect.width > 0) chars.push({ch: node.textContent[i], x: Math.round(rect.x)});
      }
    }
    chars.sort((a, b) => a.x - b.x);
    out.push(chars.map(c => c.ch).join(''));
  });
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 2000, "height": 2000})
    pg.goto(HTML.as_uri(), wait_until="load")
    pg.wait_for_timeout(500)
    for painted in pg.evaluate(JS):
        print("painted left-to-right:", " ".join(painted),
              "|", " ".join(unicodedata.name(c, "?")[:10] for c in painted if not c.isspace()))
    b.close()
