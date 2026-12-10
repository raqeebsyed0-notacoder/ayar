#!/usr/bin/env python3
"""Ayar daily card with a per-day background.

Rule from the Founder: logo placement and fonts are fixed; the rest is creative
and changes with the 30-day calendar. This script renders one background per
day (procedural, seeded by the day number) and one card per language on top of
it, so no two days share a background and no day reuses 01/02/03.

Usage:
  python3 ops/brand/social/build_card_day.py <day-number> <headline_ar> <sub_ar> <question_ar> \
      <headline_en> <sub_en> <question_en>

Writes ops/brand/social/out/ayar-day-<n>-<ar|en>.png and the HTML sources.
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 2000

PALETTES = [
    ("#0b1114", "#16202a", "#c75a38", "#e0a184"),
    ("#121009", "#241d12", "#b8862f", "#f0cf9a"),
    ("#0d1117", "#1b2430", "#3f6f8f", "#a9c6d4"),
    ("#140d14", "#2a1a24", "#8f4468", "#d9a8bd"),
    ("#0d1410", "#1b2a20", "#4f7a52", "#b6d2b4"),
    ("#141016", "#2b1f2e", "#6b4a8f", "#c9b0d9"),
]


def background(seed: int) -> str:
    """Procedural background: palette from the seed, two radial lights, grain."""
    top, bottom, accent, soft = PALETTES[seed % len(PALETTES)]
    a = int(accents(seed, 0))
    b = int(accents(seed, 1))
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{ background: linear-gradient(158deg, {top} 0%, {bottom} 100%); overflow:hidden; }}
  .halo1 {{ position:absolute; width:1200px; height:1200px; left:{a}px; top:{b}px;
    background: radial-gradient(circle, {accent}33 0%, transparent 62%); }}
  .halo2 {{ position:absolute; width:900px; height:900px; right:{b}px; bottom:{a}px;
    background: radial-gradient(circle, {soft}2c 0%, transparent 60%); }}
  .bands {{ position:absolute; inset:0; opacity:.5;
    background: repeating-linear-gradient(90deg, transparent 0 63px, rgba(244,241,232,.05) 63px 64px),
                repeating-linear-gradient(0deg, transparent 0 83px, rgba(244,241,232,.04) 83px 84px); }}
  .grain {{ position:absolute; inset:0; opacity:.18;
    background-image:url("data:image/png;base64,{grain(seed)}"); }}
  .frame {{ position:absolute; inset:72px; border:1px solid rgba(244,241,232,.16); }}
</style></head>
<body>
  <div class="halo1"></div><div class="halo2"></div>
  <div class="bands"></div><div class="grain"></div><div class="frame"></div>
</body></html>"""


def accents(seed: int, k: int) -> int:
    h = hashlib.sha256(f"{seed}-{k}".encode()).hexdigest()
    return int(h[:8], 16) % 900 + 40


def grain(seed: int) -> str:
    import base64
    import zlib

    rng = hashlib.sha256(str(seed).encode()).digest()
    w = h = 48
    raw = b"".join(b"\x00" + bytes(rng[(i * 7 + j) % len(rng)] for j in range(w * 3)) for i in range(h))
    def chunk(tag, data):
        c = struct_pack(tag, data)
        return c
    import struct

    def struct_pack(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += struct_pack(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += struct_pack(b"IDAT", zlib.compress(raw, 6))
    png += struct_pack(b"IEND", b"")
    return base64.b64encode(png).decode()


def html(lang: str, day: int, c: dict, bg: str) -> str:
    rtl = lang == "ar"
    ltr = "" if rtl else """
  body { font-family:'Inter','Noto Sans',sans-serif; }
  .kicker { letter-spacing:.16em; }
"""
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{ font-family:'Noto Kufi Arabic',sans-serif; overflow:hidden; }}
  .bg {{ position:absolute; inset:0; }}
  .content {{ position:absolute; right:150px; left:150px; top:220px; z-index:3; color:#f4f1e8; }}
  .kicker {{ font-size:26px; color:#e0a184; margin-bottom:44px; }}
  h1 {{ font-size:96px; font-weight:700; line-height:1.26; letter-spacing:-.015em; }}
  .sub {{ margin-top:34px; font-size:38px; line-height:1.6; color:rgba(244,241,232,.86); max-width:1400px; }}
  .q {{ position:absolute; right:150px; left:150px; bottom:470px; z-index:3;
        font-size:38px; color:#f4f1e8; border-top:1px solid rgba(244,241,232,.2); padding-top:28px; }}
  .day {{ position:absolute; left:150px; bottom:150px; z-index:3; font-size:24px;
          color:rgba(244,241,232,.55); letter-spacing:.14em; }}
{ltr}{SIGNATURE_CSS}
</style></head>
<body>
  <div class="bg">{bg}</div>
  <div class="content">
    <div class="kicker">AYAR · DAY {day:02d}</div>
    <h1>{c['h1']}</h1>
    <p class="sub">{c['sub']}</p>
  </div>
  <div class="q">{c['q']}</div>
  <div class="day">AYAR.ORPIN.VERCEL.APP</div>
  {signature(True)}
</body></html>"""


def render(lang: str, day: int, c: dict, bg_html: str) -> pathlib.Path:
    h = html(lang, day, c, bg_html)
    src = HERE / f"day{day:02d}_{lang}.html"
    src.write_text(h, encoding="utf-8")
    out = OUT / f"ayar-day-{day:02d}{'' if lang == 'ar' else '-en'}.png"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        pg.set_content(h, wait_until="load")
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(out))
        b.close()
    return out


def main() -> None:
    if len(sys.argv) < 8:
        print("usage: build_card_day.py <day> <h1_ar> <sub_ar> <q_ar> <h1_en> <sub_en> <q_en>")
        raise SystemExit(2)
    day = int(sys.argv[1])
    args = sys.argv[2:]
    ar = {"h1": args[0], "sub": args[1], "q": args[2]}
    en = {"h1": args[3], "sub": args[4], "q": args[5]}
    bg = background(day)
    for lang, c in (("ar", ar), ("en", en)):
        out = render(lang, day, c, bg)
        print(f"WROTE {out}")


if __name__ == "__main__":
    main()