#!/usr/bin/env python3
"""Assert the brand lock: identical logo box position and size on every card.

Reads the rendered DOM of each card and prints the measured rect. Exits non-zero if any
card's mark differs from the first by more than a pixel.

Usage: python3 ops/brand/social/verify_lock.py
"""
from __future__ import annotations

import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
CARDS = ["day01.html", "card_02.html", "card_03.html"]

JS = """() => {
  const m = document.querySelector('.ayar-sig .sig-mark');
  const s = document.querySelector('.ayar-sig');
  const r = m.getBoundingClientRect(), q = s.getBoundingClientRect();
  const svg = m.querySelector('svg');
  const bb = svg.getBBox();
  return {
    mark: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
    block: [Math.round(q.left), Math.round(q.top), Math.round(q.width), Math.round(q.height)],
    vb: [Math.round(bb.width), Math.round(bb.height)],
  };
}"""


def main() -> int:
    results = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2000, "height": 2000})
        for name in CARDS:
            path = HERE / name
            if not path.exists():
                print(f"MISSING {name}")
                return 2
            pg.set_content(path.read_text(encoding="utf-8"), wait_until="load")
            pg.wait_for_timeout(250)
            results[name] = pg.evaluate(JS)
        b.close()

    base_name = CARDS[0]
    base = results[base_name]["mark"]
    ok = True
    for name in CARDS:
        r = results[name]
        same = all(abs(a - c) <= 1 for a, c in zip(r["mark"], base))
        ok &= same
        print(f"{name:12} mark={r['mark']}  block={r['block']}  ink={r['vb']}  {'OK' if same else 'DRIFT'}")
    print("\nLOCK", "HELD" if ok else "BROKEN", "· reference", base)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
