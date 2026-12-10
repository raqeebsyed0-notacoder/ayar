#!/usr/bin/env python3
"""Ayar social card — new direction "voice" · cinema frame · 2000x2000, AR + EN.

Layout: dark cinema frame, a static waveform band across the middle, two figure
columns (Gulf error range, MSA error range), headline and one question, and the
signature band locked by brand_lock. One design, two languages: only the body
copy changes language and reading direction.

Usage: python3 ops/brand/social/build_card_voice.py
"""
from __future__ import annotations

import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 2000

CONTENT = {
    "ar": {
        "kicker": "من قياس عيار · الصوت",
        "h1": "الصوت أضعف حلقة:<br>٤٨٪ إلى ٩٣٪ من كلمات الخليجي أخطأها النظام.",
        "sub": "في مجموعة اختبار سعودية واحدة، مقابل ١٩٪ إلى ٦٦٪ في الفصحى. الفرق يظهر أول ما يتكلم العميل.",
        "q": "هل جرّبت تحويل كلامك على تسجيلاتك؟",
        "lab1": "الخليجي · خطأ الكلمات",
        "lab2": "الفصحى · خطأ الكلمات",
        "h1_size": 104,
        "sub_size": 40,
        "q_size": 40,
        "sub_max": 1300,
    },
    "en": {
        "kicker": "MEASURED BY AYAR · VOICE",
        "h1": "Voice is the weakest link:<br>48% to 93% of Gulf words wrong.",
        "sub": "In one Saudi test set, against 19% to 66% in MSA. The gap shows the moment the customer speaks.",
        "q": "Have you transcribed your own recordings?",
        "lab1": "Gulf · word error",
        "lab2": "MSA · word error",
        "h1_size": 84,
        "sub_size": 36,
        "q_size": 36,
        "sub_max": 1500,
    },
}


def num_ar(s: str) -> str:
    table = "٠١٢٣٤٥٦٧٨٩"
    return "".join(table[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)


def html(lang: str) -> str:
    c = CONTENT[lang]
    rtl = lang == "ar"
    h1 = c["h1"] if lang == "ar" else c["h1"]
    if lang == "ar":
        h1 = num_ar("48") + "٪ إلى " + num_ar("93") + " من كلمات الخليجي أخطأها النظام."
        h1 = "الصوت أضعف حلقة:<br>" + h1
        sub = c["sub"]
        q = c["q"]
        lab1, lab2 = c["lab1"], c["lab2"]
        kicker = c["kicker"]
    else:
        h1 = c["h1"]
        sub = c["sub"]
        q = c["q"]
        lab1, lab2 = c["lab1"], c["lab2"]
        kicker = c["kicker"]

    waveform = """
  <svg class="wave" viewBox="0 0 1700 120" preserveAspectRatio="none" aria-hidden="true">
    """ + "".join(
        f'<rect x="{i*9}" y="{60 - (18 if (i % 5) else -10)}" width="5" height="{120 - (120 - (60 - (18 if (i % 5) else -10)))}" rx="2.5" fill="rgba(244,241,232,0.35)"/>'
        for i in range(190)
    ) + """
  </svg>"""

    ltr = "" if rtl else """
  body { font-family:'Inter','Noto Sans',sans-serif; }
  .kicker { letter-spacing:.16em; }
"""

    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{ font-family:'Noto Kufi Arabic',sans-serif; background:#0b1114; overflow:hidden; }}
  .bg {{ position:absolute; inset:0;
    background:
      radial-gradient(1100px 800px at 18% 12%, rgba(199,90,56,.22), transparent 60%),
      radial-gradient(900px 700px at 85% 88%, rgba(64,110,120,.20), transparent 62%),
      linear-gradient(160deg, #0b1114 0%, #0e171b 55%, #0a0f12 100%); }}
  .wave {{ position:absolute; left:120px; right:120px; top:560px; height:120px; opacity:.9; }}
  .frame {{ position:absolute; inset:72px; border:1px solid rgba(244,241,232,.14); }}
  .content {{ position:absolute; right:140px; left:140px; top:210px; z-index:3; color:#f4f1e8; }}
  .kicker {{ font-size:26px; color:#e0a184; margin-bottom:44px; letter-spacing:.02em; }}
  h1 {{ font-size:{c['h1_size']}px; font-weight:700; line-height:1.28; letter-spacing:-.015em; }}
  .sub {{ margin-top:36px; font-size:{c['sub_size']}px; line-height:1.6; color:rgba(244,241,232,.84); max-width:{c['sub_max']}px; }}
  .figs {{ position:absolute; left:140px; right:140px; top:800px; display:flex; gap:60px; z-index:3; }}
  .fig {{ flex:1; border-top:2px solid rgba(224,161,132,.7); padding-top:22px; }}
  .fig b {{ display:block; font-size:74px; font-weight:700; line-height:1; color:#f4f1e8; }}
  .fig span {{ display:block; margin-top:16px; font-size:26px; color:rgba(244,241,232,.72); }}
  .q {{ position:absolute; right:140px; left:140px; bottom:470px; z-index:3;
        font-size:{c['q_size']}px; color:#f4f1e8; border-top:1px solid rgba(244,241,232,.18); padding-top:28px; }}
  .ltr{{}}
{ltr}{SIGNATURE_CSS}
</style></head>
<body>
  <div class="bg"></div>
  <div class="frame"></div>
  <div class="content">
    <div class="kicker">{kicker}</div>
    <h1>{h1}</h1>
    <p class="sub">{sub}</p>
  </div>
  {waveform}
  <div class="figs">
    <div class="fig"><b>{num_ar("48") if rtl else "48"}–{num_ar("93") if rtl else "93"}</b><span>{lab1}</span></div>
    <div class="fig"><b>{num_ar("19") if rtl else "19"}–{num_ar("66") if rtl else "66"}</b><span>{lab2}</span></div>
  </div>
  <div class="q">{q}</div>
  {signature(True)}
</body></html>"""


def render(lang: str) -> None:
    h = html(lang)
    (HERE / f"card_voice{'' if lang == 'ar' else '_en'}.html").write_text(h, encoding="utf-8")
    out = OUT / (f"ayar-card-voice-2000{'' if lang == 'ar' else '-en'}.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        pg.set_content(h, wait_until="load")
        pg.wait_for_timeout(900)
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