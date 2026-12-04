#!/usr/bin/env python3
"""Which separator keeps ٤٨ before ٩٣ when painted inside an RTL page? Measure, do not guess."""
import unicodedata
from playwright.sync_api import sync_playwright

CANDS = {
    "dash+LRM": '٤٨\u200E–\u200E٩٣٪',
    "dash+dirspan": '<span dir="ltr">٤٨–٩٣٪</span>',
    "lrm-wrap": '\u200E٤٨–٩٣٪\u200E',
    "ascii-digits": '48–93%',
    "word-ila": '٤٨ إلى ٩٣٪',
    "fsi": '\u2068٤٨–٩٣٪\u2069',
}

HTML = "<html dir='rtl'><body style='font:40px sans-serif'>" + "".join(
    f"<div class='t' id='{k}' style='unicode-bidi:isolate'>{v}</div>" for k, v in CANDS.items()
) + "</body></html>"

JS = """() => {
  const res = {};
  document.querySelectorAll('.t').forEach(el => {
    // walk text nodes, measure each char
    const chars = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      for (let i = 0; i < n.textContent.length; i++) {
        const r = document.createRange();
        r.setStart(n, i); r.setEnd(n, i + 1);
        const rect = r.getBoundingClientRect();
        if (rect.width > 0) chars.push({ch: n.textContent[i], x: rect.x});
      }
    }
    chars.sort((a, b) => a.x - b.x);
    res[el.id] = chars.map(c => c.ch).join('');
  });
  return res;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.set_content(HTML, wait_until="load")
    pg.wait_for_timeout(300)
    for k, painted in pg.evaluate(JS).items():
        print(f"{k:14s} painted: {painted!r}")
    b.close()
