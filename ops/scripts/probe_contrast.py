#!/usr/bin/env python3
"""Probe the exact computed colour + background stack of muted text, and
compute contrast from the browser's own rendered pixels as a cross-check.

Pixel check: screenshot the paragraph's bounding box, take the modal/dominant
background colour of the crop (the most frequent colour, which is the paper,
not the glyphs), then contrast(fg, that pixel colour).
"""
import json
from playwright.sync_api import sync_playwright
from PIL import Image
import io
from collections import Counter

BASE = "https://marqab-orpin.vercel.app"

PROBE = r"""
(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const chain = [];
  let n = el;
  while (n) {
    const cs = getComputedStyle(n);
    chain.push({tag: n.tagName, cls: (n.className||'').toString().slice(0,40),
                bg: cs.backgroundColor, opacity: cs.opacity, filter: cs.filter,
                pos: cs.position});
    n = n.parentElement;
  }
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  return {selector: sel, color: cs.color, fontSize: cs.fontSize, chain,
          rect: {x: r.x, y: r.y, w: r.width, h: r.height}};
}
"""

def lum(c):
    f = lambda v: v/12.92 if v <= 0.03928 else ((v+0.055)/1.055)**2.4
    r, g, b = [f(x/255) for x in c[:3]]
    return 0.2126*r + 0.7152*g + 0.0722*b

def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi+0.05)/(lo+0.05)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(BASE + "/", wait_until="networkidle")
    assert pg.evaluate("innerWidth") == 1440
    info = pg.evaluate(PROBE, ".mast-lede")
    print(json.dumps(info, indent=1, ensure_ascii=False)[:2000])

    box = info["rect"]
    clip = {"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]}
    shot = pg.screenshot(clip=clip)
    im = Image.open(io.BytesIO(shot)).convert("RGB")
    px = list(im.getdata())
    common = Counter(px).most_common(5)
    print("dominant pixels:", common)

    fg = tuple(int(x) for x in info["color"].replace("rgb(", "").replace(")", "").split(",")[:3])
    bg = common[0][0]
    print("fg", fg, "bg(pixel)", bg, "contrast", round(ratio(fg, bg), 3))
    b.close()
