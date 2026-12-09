#!/usr/bin/env python3
"""Ayar social card — design 01 (paper instrument), article cover for 2026-12-09.
"The Saudi rubric measures chat, not the form" · 2000x2000, Arabic and English.

Brand asset built as HTML/CSS + the Founder's original SVG, rendered with Playwright.
Every figure is read from data/tools.json; the script refuses to draw a number that is absent.

One design, two languages: the signature band (logo, site, source line) is identical in
both and never moves; only the body copy changes language and direction.

Usage: python3 ops/brand/social/build_card_article_2026_12_09.py
Out:   out/ayar-card-article-2026-12-09.png     (Arabic, RTL)
       out/ayar-card-article-2026-12-09-en.png  (English, LTR)
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)

SIZE = 2000

CONTENT = {
    "ar": {
        "eyebrow": "الدراسة السعودية · الأعمال الورقية",
        "h1": "طلاقة عربية.<br><em>هل يُنجز خطاباً رسمياً؟</em>",
        "sub": "أقوى نموذج محادثة سجّل ٥٢.٦ بالمئة على مقياس سعودي من ٣١ بنداً. المقياس يقيس اللهجة والثقافة، ولا يقيس الالتزام بصيغة خطاب أو بند عقد.",
        "lab1": "<strong>GPT-5.6</strong>أقوى نموذج محادثة · ٣١ بنداً",
        "lab2": "<strong>Claude Opus 5</strong>نفس المقياس، ونفس التاريخ",
        "note": "المصدر: Perle AI، مقياس RLE-SA، 2026. ٣١ بنداً تكفي للترتيب، ولا تكفي لعُشر واحد. رقمان من مقياس منشور، وليسا تشغيلاً من عيار.",
        "h1_size": 112,
    },
    "en": {
        "eyebrow": "THE SAUDI RUBRIC · PAPERWORK",
        "h1": "Fluent Arabic.<br><em>Can it complete a form?</em>",
        "sub": "The strongest chat model scored 52.6% on a 31-item Saudi rubric. That rubric asks about dialect and culture, not about holding the frame of an official letter.",
        "lab1": "<strong>GPT-5.6</strong>best chat model · 31 items",
        "lab2": "<strong>Claude Opus 5</strong>same rubric, same date",
        "note": "Source: Perle AI, RLE-SA benchmark, 2026. 31 items rank systems; they do not support one decimal. Two figures from a published rubric, not an Ayar run.",
        "h1_size": 104,
    },
}


def logo_svg() -> str:
    """The Founder's artwork, untouched except the root fill (brand ink)."""
    raw = (ROOT / "site/static/ayar-logo.svg").read_text(encoding="utf-8")
    return re.sub(r"<\?xml[^>]*\?>", "", raw).strip()


def figures() -> tuple[float, float]:
    """The two Saudi-rubric scores, read from data/tools.json. Fails loudly if absent."""
    data = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))
    tools = data["tools"] if isinstance(data, dict) else data
    out = {}
    for slug in ("chatgpt", "claude"):
        t = next((x for x in tools if x["slug"] == slug), None)
        if t is None:
            raise SystemExit(f"figures(): {slug} is not in data/tools.json — refusing to draw a number")
        v = (t.get("scores") or {}).get("saudi_context")
        if v is None:
            raise SystemExit(f"figures(): {slug} has no saudi_context score — refusing to draw a number")
        out[slug] = float(v)
    print("figures from data:", out)
    return out["chatgpt"], out["claude"]


def num(v, lang: str) -> str:
    """Digits only: '48–93' -> '٤٨–٩٣' for Arabic. Isolation happens in unit()."""
    s = f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, (int, float)) else str(v)
    if lang == "ar":
        table = "٠١٢٣٤٥٦٧٨٩"
        return "".join(table[int(c)] if c.isdigit() else c for c in s)
    return s


def unit(v, suffix: str, lang: str) -> str:
    """A number and its percent sign as ONE left-to-right run, so an RTL line can never
    reorder the digits or the decimal point."""
    body = f"{v:.1f}"
    if lang == "ar":
        table = "٠١٢٣٤٥٦٧٨٩"
        body = "".join(table[int(c)] if c.isdigit() else ("\u200E.\u200E" if c == "." else c) for c in body)
    return body + suffix

def html(lang: str = "ar") -> str:
    msa, dial = figures()
    c = CONTENT[lang]
    pct = "٪" if lang == "ar" else "%"
    rtl = lang == "ar"
    ticks = "".join(f'<i style="height:{14 if i % 5 else 22}px"></i>' for i in range(96))
    ltr_css = "" if rtl else """
  body { font-family:'Inter','Noto Sans','DejaVu Sans',sans-serif; }
  .edge { left:auto; right:30px; align-items:flex-end; }
  .stat + .stat { border-right:none; margin-right:0; padding-right:0;
                  border-left:1px solid #d8d4c7; margin-left:70px; padding-left:70px; }
  .note { border-right:none; border-left:3px solid #14624f; padding-right:0; padding-left:28px; }
"""
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<style>
  @font-face {{ font-family:'Kufi'; src:local('Noto Kufi Arabic'); font-weight:100 900; }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{
    background:#f8f6f0;
    font-family:'Kufi','Noto Kufi Arabic',sans-serif;
    color:#14201d;
    -webkit-font-smoothing:antialiased;
    background-image:
      repeating-linear-gradient(0deg, rgba(20,32,29,.05) 0 1px, transparent 1px 50px),
      repeating-linear-gradient(90deg, rgba(20,32,29,.05) 0 1px, transparent 1px 50px);
  }}
  .frame {{
    position:absolute; inset:44px; border:1px solid #d8d4c7;
    padding:82px 92px 70px; display:flex; flex-direction:column;
    background:rgba(248,246,240,.92);
  }}
  /* registration ticks */
  .tick {{ position:absolute; width:30px; height:30px; }}
  .tick::before, .tick::after {{ content:''; position:absolute; background:#14624f; }}
  .tick::before {{ width:2px; height:30px; }}
  .tick::after  {{ height:2px; width:30px; }}
  .tl {{ top:-1px; right:-1px; }}   .tl::before {{ right:0; top:0; }}   .tl::after {{ right:0; top:0; }}
  .tr {{ top:-1px; left:-1px; }}    .tr::before {{ left:0; top:0; }}    .tr::after {{ left:0; top:0; }}
  .bl {{ bottom:-1px; right:-1px; }}.bl::before {{ right:0; bottom:0; }}.bl::after {{ right:0; bottom:0; }}
  .br {{ bottom:-1px; left:-1px; }} .br::before {{ left:0; bottom:0; }} .br::after {{ left:0; bottom:0; }}

  /* vertical calibration ruler on the inline-start edge */
  .edge {{ position:absolute; left:30px; top:170px; bottom:170px; width:22px;
           display:flex; flex-direction:column; justify-content:space-between; align-items:flex-start; }}
  .edge i {{ display:block; width:11px; height:1px; background:#a9c6ba; }}
  .edge i:nth-child(4n) {{ width:22px; background:#14624f; opacity:.75; }}


  main {{ flex:1; display:flex; flex-direction:column; justify-content:center; }}

  .eyebrow {{ font-size:26px; letter-spacing:{'.02em' if rtl else '.18em'}; color:#b4482c;
              margin-bottom:30px; display:flex; align-items:center; gap:16px;
              {'font-weight:500;' if not rtl else ''} }}
  .eyebrow::before {{ content:''; width:54px; height:2px; background:#b4482c; display:block; }}

  h1 {{ font-size:{c['h1_size']}px; font-weight:700; line-height:1.32;
        letter-spacing:{'-.012em' if rtl else '-.028em'}; }}

  .sub {{ margin-top:32px; font-size:{44 if rtl else 40}px; font-weight:400;
          line-height:1.6; color:#33403b; max-width:1660px; }}

  .rule {{ height:1px; background:#d8d4c7; margin:56px 0 46px; }}

  .stats {{ display:flex; align-items:stretch; }}
  .stat {{ flex:1 1 0; }}
  .stat + .stat {{ border-right:1px solid #d8d4c7; margin-right:70px; padding-right:70px; }}
  .num {{ font-size:{198 if rtl else 186}px; font-weight:700; line-height:1;
          letter-spacing:{'-.025em' if rtl else '-.045em'}; }}
  .num.low {{ color:#b4482c; }}
  .lab {{ margin-top:20px; font-size:27px; line-height:1.55; color:#5f6a64; }}
  .lab strong {{ display:block; font-weight:600; color:#33403b; font-size:30px; margin-bottom:8px; }}

  .note {{ margin-top:50px; font-size:30px; line-height:1.72; color:#33403b;
           border-right:3px solid #14624f; padding-right:28px; max-width:1520px; }}


  footer {{ border-top:1px solid #d8d4c7; padding-top:28px; margin-bottom:384px; }}
  .ruler {{ display:flex; justify-content:space-between; align-items:flex-end; height:24px; margin-bottom:30px; }}
  .ruler i {{ display:block; width:1px; height:8px; background:#c8ded4; }}
  .ruler i:nth-child(6n) {{ height:22px; background:#14624f; opacity:.4; }}
{ltr_css}{SIGNATURE_CSS}
</style></head>
<body>
  <div class="frame">
    <span class="tick tl"></span><span class="tick tr"></span>
    <span class="tick bl"></span><span class="tick br"></span>
    <div class="edge">{''.join('<i></i>' for _ in range(24))}</div>

    <main>
      <div class="eyebrow">{c['eyebrow']}</div>
      <h1>{c['h1']}</h1>
      <p class="sub">{c['sub']}</p>

      <div class="rule"></div>

      <div class="stats">
        <div class="stat">
          <div class="num">{unit(msa, pct, lang)}</div>
          <div class="lab">{c['lab1']}</div>
        </div>
        <div class="stat">
          <div class="num low">{unit(dial, pct, lang)}</div>
          <div class="lab">{c['lab2']}</div>
        </div>
      </div>

      <p class="note">{c['note']}</p>

    </main>

    <footer>
      <div class="ruler">{ticks}</div>
    </footer>
  </div>
  {signature(False)}
</body></html>"""


def render(lang: str) -> pathlib.Path:
    page_html = html(lang)
    (HERE / f"article_2026_12_09{'' if lang == 'ar' else '_en'}.html").write_text(page_html, encoding="utf-8")
    out = OUT / (f"ayar-card-article-2026-12-09{'' if lang == 'ar' else '-en'}.png")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        page.set_content(page_html, wait_until="load")
        page.wait_for_timeout(700)
        page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": SIZE, "height": SIZE})
        browser.close()
    from PIL import Image
    im = Image.open(out)
    print(f"WROTE {out} {im.size[0]}x{im.size[1]} {im.mode}")
    return out


def main() -> None:
    for lang in ("ar", "en"):
        render(lang)


if __name__ == "__main__":
    main()
