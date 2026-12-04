#!/usr/bin/env python3
"""Objective bidi check: where does each number sit, and which keyword follows it in reading order?

Arabic reads right to left, so the FIRST clause has the LARGEST x. This prints x for the
digit groups and the two keywords, so ordering is measured, never eyeballed.
"""
import pathlib
from playwright.sync_api import sync_playwright

HTML = pathlib.Path("/home/euphoria/ayar/ops/brand/social/day01.html")

JS = """() => {
  const p = document.querySelector('p.sub');
  const nodes = [];
  const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT);
  let n;
  const r = document.createRange();
  while ((n = walker.nextNode())) {
    for (let i = 0; i < n.textContent.length; i++) {
      r.setStart(n, i); r.setEnd(n, i + 1);
      const rect = r.getBoundingClientRect();
      if (rect.width > 0) nodes.push({ch: n.textContent[i], x: rect.x, y: Math.round(rect.y)});
    }
  }
  // group consecutive Arabic-Indic digits on the same line into runs
  const runs = [];
  let cur = null;
  nodes.forEach(c => {
    const isDigit = /[\\u0660-\\u0669]/.test(c.ch);
    if (isDigit) {
      if (cur && Math.abs(cur.y - c.y) < 6 && c.x - cur.right < 40) {
        cur.text += c.ch; cur.right = c.x + 40;
      } else { cur = {text: c.ch, x: Math.round(c.x), y: c.y, right: c.x + 40}; runs.push(cur); }
    } else { cur = null; }
  });
  const kw = {};
  ['الخليجية', 'الفصحى'].forEach(w => {
    const idx = p.textContent.indexOf(w);
    if (idx < 0) { kw[w] = null; return; }
    // crude: find the element's text node containing it and take its char x
    let pos = 0, found = null;
    const w2 = document.createTreeWalker(p, NodeFilter.SHOW_TEXT);
    let t;
    while ((t = w2.nextNode())) {
      const i = t.textContent.indexOf(w);
      if (i >= 0) {
        const rr = document.createRange();
        rr.setStart(t, i); rr.setEnd(t, i + 1);
        const rect = rr.getBoundingClientRect();
        found = {x: Math.round(rect.x), y: Math.round(rect.y)};
        break;
      }
    }
    kw[w] = found;
  });
  return {runs: runs.map(r => ({text: r.text, x: r.x, y: r.y})), kw};
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 2000, "height": 2000})
    pg.goto(HTML.as_uri(), wait_until="load")
    pg.wait_for_timeout(400)
    d = pg.evaluate(JS)
    for k, v in d["kw"].items():
        print(f"keyword {k}: x={v['x'] if v else None} y={v['y'] if v else None}")
    for r in sorted(d["runs"], key=lambda r: (-r["y"], -r["x"])):
        print(f"number {r['text']} x={r['x']} y={r['y']}")
    b.close()
