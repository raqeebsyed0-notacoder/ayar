#!/usr/bin/env python3
"""Ayar social card — Sample 2 "the customer" · photographic hero · 2000x2000, AR + EN.

Direction: full-bleed documentary photograph, type over image, dark scrim, light logo.
One design, two languages: the signature band never moves; only the body copy changes
language and reading direction.

Usage: python3 ops/brand/social/build_card_02.py
"""
from __future__ import annotations

import base64
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 2000

CONTENT = {
    "ar": {
        "kicker": "من قياس عيار",
        "h1": "رسالة عميلك تُكتب بلهجة.<br>هل يقرأها النموذج؟",
        "sub": "نقيس النجدي والحجازي والخليجي والعربيزي، بمصدر وتاريخ لكل رقم ننشره.",
        "lab1": "المتوسط العام · لوحة عربية مفتوحة",
        "lab2": "تقريباً · مقياس اللهجة<br>الكلام السعودي والخليجي",
        "h1_size": 126,
        "sub_size": 44,
        "sub_max": 1420,
    },
    "en": {
        "kicker": "MEASURED BY AYAR",
        "h1": "Your customer writes in dialect.<br>Does the model read it?",
        "sub": "We test Najdi, Hijazi, Khaliji and Arabizi, with a source and a date on every figure.",
        "lab1": "Overall average · open Arabic leaderboard",
        "lab2": "Roughly guessing · dialect scale<br>Saudi and Gulf speech",
        "h1_size": 98,
        "sub_size": 40,
        "sub_max": 1700,
    },
}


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
    photo = data_uri(HERE / "img/agent.png")
    ltr = "" if rtl else """
  body { font-family:'Inter','Noto Sans','DejaVu Sans',sans-serif; }
  .kicker { letter-spacing:.2em; font-weight:500; }
  .n span { max-width:640px; }
  h1 { letter-spacing:-.028em; }
"""
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{ font-family:'Noto Kufi Arabic',sans-serif; background:#0a1512; overflow:hidden; }}
  .photo {{ position:absolute; inset:0; background:url('{photo}') center/cover no-repeat; }}
  .scrim {{ position:absolute; inset:0;
    background:
      linear-gradient(to top, rgba(8,18,15,.97) 0%, rgba(8,18,15,.90) 26%,
                      rgba(8,18,15,.52) 48%, rgba(8,18,15,.06) 72%, rgba(8,18,15,0) 84%),
      linear-gradient(to left, rgba(8,18,15,0) 55%, rgba(8,18,15,.35) 100%),
      radial-gradient(1250px 950px at 0% 0%, rgba(8,18,15,.82) 0%,
                      rgba(8,18,15,.52) 45%, rgba(8,18,15,0) 74%); }}
  .data {{ position:absolute; top:150px; left:136px; z-index:3;
           display:flex; flex-direction:column; gap:44px; }}
  .n {{ display:flex; flex-direction:column; gap:10px; }}
  .n b {{ font-size:104px; font-weight:700; line-height:1; letter-spacing:-.02em;
          color:#f4f1e8; text-shadow:0 2px 30px rgba(0,0,0,.35); }}
  .n b.low {{ color:#ef9a80; }}
  .n span {{ font-size:24px; line-height:1.5; color:rgba(244,241,232,.72); max-width:390px; }}
  .content {{ position:absolute; right:136px; left:136px; bottom:540px; z-index:3; color:#f4f1e8; }}
  .kicker {{ display:flex; align-items:center; gap:18px; font-size:27px;
             color:#f0b8a4; letter-spacing:.02em; margin-bottom:38px; }}
  .kicker::before {{ content:''; width:64px; height:2px; background:#c75a38; }}
  h1 {{ font-size:{c['h1_size']}px; font-weight:700; line-height:1.3; letter-spacing:-.015em;
        text-shadow:0 2px 40px rgba(0,0,0,.45); }}
  .sub {{ margin-top:32px; font-size:{c['sub_size']}px; line-height:1.62; color:rgba(244,241,232,.86);
          max-width:{c['sub_max']}px; font-weight:400; }}
{ltr}{SIGNATURE_CSS}
</style></head>
<body>
  <div class="photo"></div>
  <div class="scrim"></div>
  <div class="data">
    <div class="n"><b>{num(msa, lang)}{pct}</b><span>{c['lab1']}</span></div>
    <div class="n"><b class="low">{num(dial, lang)}{pct}</b><span>{c['lab2']}</span></div>
  </div>

  <div class="content">
    <div class="kicker">{c['kicker']}</div>
    <h1>{c['h1']}</h1>
    <p class="sub">{c['sub']}</p>

  </div>
  {signature(True)}
</body></html>"""


def render(lang: str) -> None:
    h = html(lang)
    (HERE / f"card_02{'' if lang == 'ar' else '_en'}.html").write_text(h, encoding="utf-8")
    out = OUT / (f"ayar-card-02-photo-2000{'' if lang == 'ar' else '-en'}.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        pg.set_content(h, wait_until="load")
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out))
        b.close()
    from PIL import Image
    im = Image.open(out)
    print(f"WROTE {out} {im.size[0]}x{im.size[1]}")


def main() -> None:
    for lang in ("ar", "en"):
        render(lang)


if __name__ == "__main__":
    main()
