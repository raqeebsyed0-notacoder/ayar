#!/usr/bin/env python3
"""Ayar social card — Sample 3 "the door" · duotone split poster · 2000x2000, AR + EN.

Direction: deep-green field, hard vertical split, photograph printed as a two-ink duotone
panel, type on colour. One design, two languages: the signature band is identical in both
and never moves; only the body copy changes language and reading direction.

Usage: python3 ops/brand/social/build_card_03.py
"""
from __future__ import annotations

import base64
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 2000

DARK = (11, 46, 38)      # shadow ink
LIGHT = (242, 238, 227)  # paper highlight

CONTENT = {
    "ar": {
        "h1": "عميلك يكتب نجدي.<br><em>اللوحة تقيس فصحى.</em>",
        "sub": "نفس النموذج، نتيجة مختلفة بحسب من يسأل: الفصحى في اللوحة، واللهجة في المحادثة.",
        "lab1": "المتوسط العام<br>لوحة عربية مفتوحة",
        "lab2": "تقريباً · مقياس اللهجة المنشور<br>الكلام السعودي والخليجي",
        "h1_size": 79,
        "sub_size": 42,
        "num_size": 104,
    },
    "en": {
        "h1": "Your customer writes Najdi.<br><em>The board scores MSA.</em>",
        "sub": "Same model, different result depending on who asks: MSA on the board, dialect in the conversation.",
        "lab1": "Overall average<br>open Arabic leaderboard",
        "lab2": "Roughly guessing · published dialect scale<br>Saudi and Gulf speech",
        "h1_size": 60,
        "sub_size": 34,
        "num_size": 96,
    },
}


def duotone(src: pathlib.Path, dst: pathlib.Path) -> pathlib.Path:
    """Two-ink print: luminance mapped between a deep green and paper."""
    g = Image.open(src).convert("L")
    g = g.point(lambda v: min(255, max(0, int((v - 128) * 1.18 + 128))))
    chans = []
    for c in range(3):
        lo, hi = DARK[c], LIGHT[c]
        chans.append(g.point(lambda v, lo=lo, hi=hi: int(lo + (hi - lo) * (v / 255.0))))
    Image.merge("RGB", (chans[0], chans[1], chans[2])).save(dst)
    return dst


def data_uri(path: pathlib.Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def figures() -> tuple[float, float]:
    data = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))
    tools = data["tools"] if isinstance(data, dict) else data
    f = next(t for t in tools if t["slug"] == "falcon-h1-arabic")
    return float(f["scores"]["msa"]), float(f["scores"]["gulf_dialect"])


def num(v: float, lang: str) -> str:
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    if lang == "ar":
        table = "٠١٢٣٤٥٦٧٨٩"
        return "".join(table[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)
    return s


def html(lang: str = "ar") -> str:
    msa, dial = figures()
    c = CONTENT[lang]
    pct = "٪" if lang == "ar" else "%"
    rtl = lang == "ar"
    photo = data_uri(duotone(HERE / "img/door.png", HERE / "img/door-duotone.png"))
    ltr = "" if rtl else """
  body { font-family:'Inter','Noto Sans','DejaVu Sans',sans-serif; }
  h1 { letter-spacing:-.028em; }
"""
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{ font-family:'Noto Kufi Arabic',sans-serif; background:#0b2e26; overflow:hidden; }}
  .panel {{ position:absolute; top:0; left:0; width:44%; height:100%;
            background:url('{photo}') center/cover no-repeat; }}
  .panel::after {{ content:''; position:absolute; left:0; right:0; bottom:0; height:340px;
                  background:linear-gradient(to top, rgba(11,46,38,.97) 0%, rgba(11,46,38,.86) 45%,
                                              rgba(11,46,38,0) 100%); }}
  .edge {{ position:absolute; top:0; left:44%; width:1px; height:100%;
           background:rgba(242,238,227,.28); }}
  .sheet {{ position:absolute; top:0; right:0; width:56%; height:100%;
            padding:104px 136px 96px 110px; display:flex; flex-direction:column; color:#f2eee3; }}
  main {{ flex:1; display:flex; flex-direction:column; justify-content:center; }}
  h1 {{ font-size:{c['h1_size']}px; font-weight:700; line-height:1.40; letter-spacing:-.015em; }}
  h1 em {{ font-style:normal; color:#e8836a; }}
  .sub {{ margin-top:38px; font-size:{c['sub_size']}px; line-height:1.66; color:rgba(242,238,227,.82); }}
  .pair {{ margin-top:76px; display:flex; flex-direction:column; gap:34px; }}
  .row {{ display:flex; flex-direction:column; align-items:flex-start; gap:12px;
          padding-bottom:30px; border-bottom:1px solid rgba(242,238,227,.18); }}
  .row b {{ font-size:{c['num_size']}px; font-weight:700; line-height:1; letter-spacing:-.02em; }}
  .row b.low {{ color:#e8836a; }}
  .row span {{ font-size:28px; line-height:1.5; color:rgba(242,238,227,.72); max-width:840px; }}
{ltr}{SIGNATURE_CSS}
</style></head>
<body>
  <div class="panel"></div>
  <div class="edge"></div>

  <div class="sheet">
    <main>
      <h1>{c['h1']}</h1>
      <p class="sub">{c['sub']}</p>

      <div class="pair">
        <div class="row"><b>{num(msa, lang)}{pct}</b><span>{c['lab1']}</span></div>
        <div class="row"><b class="low">{num(dial, lang)}{pct}</b><span>{c['lab2']}</span></div>
      </div>
    </main>

  </div>
  {signature(True)}
</body></html>"""


def render(lang: str) -> None:
    h = html(lang)
    (HERE / f"card_03{'' if lang == 'ar' else '_en'}.html").write_text(h, encoding="utf-8")
    out = OUT / (f"ayar-card-03-split-2000{'' if lang == 'ar' else '-en'}.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        pg.set_content(h, wait_until="load")
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(out))
        b.close()
    im = Image.open(out)
    print(f"WROTE {out} {im.size[0]}x{im.size[1]}")


def main() -> None:
    for lang in ("ar", "en"):
        render(lang)


if __name__ == "__main__":
    main()
