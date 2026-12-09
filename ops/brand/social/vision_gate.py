#!/usr/bin/env python3
"""Pre-share gate for Ayar visuals. Runs before anything is sent to the Founder.

Checks, all measured, on every card in both languages:
  1. band lock   — the signature block sits in the same place and size on every card,
                   in Arabic and in English (it never mirrors)
  2. column lock — every main text block ends (RTL) or starts (LTR) on the declared edge
  3. collision   — no text block runs under the band
  4. contrast    — text over photography clears 4.5:1 body / 3:1 display

Exit non-zero on any failure. This is the machine half of the vision gate; the eye pass
(crop at native resolution, read every block, look for orphans and collisions) still runs.

Usage: python3 ops/brand/social/vision_gate.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
TOL = 1

# selector -> (edge, expected); expected "band" means that edge of the signature block
CARDS = {
    "day01.html": {"blocks": {"h1": ("right", "band"), ".sub": ("right", "band")}},
    "day01_en.html": {"blocks": {"h1": ("left", "band"), ".sub": ("left", "band")}},
    "card_02.html": {"blocks": {"h1": ("right", "band"), ".sub": ("right", "band"),
                                ".data": ("left", "band")},
                     "photo": "out/ayar-card-02-photo-2000.png"},
    "card_02_en.html": {"blocks": {"h1": ("left", "band"), ".sub": ("left", "band"),
                                   ".data": ("left", "band")},
                        "photo": "out/ayar-card-02-photo-2000-en.png"},
    "card_03.html": {"blocks": {"h1": ("right", "band"), ".sub": ("right", "band"),
                                ".row b": ("right", "band")}},
    "card_03_en.html": {"blocks": {"h1": ("left", 990), ".sub": ("left", 990),
                                   ".row b": ("left", 990)}},
    "article_2026_12_08.html": {"blocks": {"h1": ("right", "band"), ".sub": ("right", "band")}},
    "article_2026_12_08_en.html": {"blocks": {"h1": ("left", "band"), ".sub": ("left", "band")}},
    "article_2026_12_09.html": {"blocks": {"h1": ("right", "band"), ".sub": ("right", "band")}},
    "article_2026_12_09_en.html": {"blocks": {"h1": ("left", "band"), ".sub": ("left", "band")}},
}

# measured patches for text-over-photography (x0,y0,x1,y1), ink colour, required ratio
PHOTO_PATCHES = {
    "card_02.html": [
        ("number label", (200, 256, 500, 263), (244, 241, 232), 4.5),
        ("number", (480, 150, 560, 260), (244, 241, 232), 3.0),
        ("source line", (1500, 1800, 1860, 1880), (219, 215, 206), 4.5),
    ],
    "card_02_en.html": [
        ("number label", (200, 256, 500, 263), (244, 241, 232), 4.5),
        ("number", (640, 150, 720, 250), (244, 241, 232), 3.0),
        ("source line", (1500, 1800, 1860, 1880), (219, 215, 206), 4.5),
    ],
}


def rel_lum(rgb) -> float:
    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(float(x)) for x in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def main() -> int:
    fails: list[str] = []
    rects: dict[str, dict] = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2000, "height": 2000})
        for name, spec in CARDS.items():
            path = HERE / name
            if not path.exists():
                fails.append(f"MISSING {name}")
                continue
            pg.set_content(path.read_text(encoding="utf-8"), wait_until="load")
            pg.wait_for_timeout(250)
            rects[name] = pg.evaluate(
                """(sels)=>{const g=s=>{const e=document.querySelector(s);if(!e)return null;
                   const r=e.getBoundingClientRect();
                   return [Math.round(r.left),Math.round(r.right),Math.round(r.top),Math.round(r.bottom)];};
                   const o={sig:g('.ayar-sig'), mark:g('.sig-mark')};
                   for (const s of Object.keys(sels)) o[s]=g(s); return o;}""",
                spec["blocks"],
            )
        b.close()

    base_mark = rects["day01.html"]["mark"]
    for name, spec in CARDS.items():
        r = rects.get(name)
        if not r:
            continue
        if any(abs(x - y) > TOL for x, y in zip(r["mark"], base_mark)):
            fails.append(f"BAND {name}: mark {r['mark']} != {base_mark}")
        band = r["sig"]
        cells = []
        for sel, (edge, want) in spec["blocks"].items():
            box = r.get(sel)
            if not box:
                fails.append(f"COLUMN {name}: selector {sel} not found")
                continue
            got = box[1] if edge == "right" else box[0]
            exp = (band[1] if edge == "right" else band[0]) if want == "band" else want
            cells.append(f"{sel}={got}")
            if abs(got - exp) > TOL:
                fails.append(f"COLUMN {name}: {sel} {edge}={got} expected {exp}")
            if box[3] > band[2]:
                fails.append(f"COLLISION {name}: {sel} bottom={box[3]} under band top={band[2]}")
        print(f"{name:16} mark={r['mark']}  " + " ".join(cells))

    for name, patches in PHOTO_PATCHES.items():
        png = HERE / CARDS[name]["photo"]
        if not png.exists():
            fails.append(f"CONTRAST {name}: missing {png}")
            continue
        a = np.array(Image.open(png).convert("RGB"))
        for label, (x0, y0, x1, y1), colour, need in patches:
            bg = a[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)
            ratio = contrast(colour, bg)
            print(f"CONTRAST {name:16} {label:14} {ratio:5.2f}:1 (need {need}) "
                  f"{'OK' if ratio >= need else 'FAIL'}")
            if ratio < need:
                fails.append(f"CONTRAST {name}: {label} {ratio:.2f}:1 < {need}")

    if fails:
        print("\nGATE FAILED")
        for f in fails:
            print(" -", f)
        return 1
    print("\nGATE PASSED · band, column, collision and contrast · AR + EN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
