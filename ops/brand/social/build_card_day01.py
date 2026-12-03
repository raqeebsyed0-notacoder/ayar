#!/usr/bin/env python3
"""Ayar social card — Day 01 "The Dialect Gap" · 2000x2000.

Brand asset built as HTML/CSS + the Founder's original SVG, rendered with Playwright.
Never generates artwork: the logo is his file, inlined byte-for-byte apart from the
root fill, and every figure is read from data/tools.json.

Usage: python3 ops/brand/social/build_card_day01.py
Out:   ops/brand/social/out/ayar-card-day01-2000.png
"""
from __future__ import annotations

import json
import pathlib
import re

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

SIZE = 2000


def logo_svg() -> str:
    """The Founder's artwork, untouched except the root fill (brand ink)."""
    raw = (ROOT / "site/static/ayar-logo.svg").read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>", "", raw).strip()
    return raw


def figures() -> tuple[str, str]:
    """Read the two published figures from the data layer; never typed by hand."""
    data = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))
    tools = data["tools"] if isinstance(data, dict) else data
    falcon = next(t for t in tools if t["slug"] == "falcon-h1-arabic")
    msa = float(falcon["scores"]["msa"])
    dial = float(falcon["scores"]["gulf_dialect"])
    ar = "٠١٢٣٤٥٦٧٨٩"

    def ar_num(v: float) -> str:
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return "".join(ar[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)

    return ar_num(msa), ar_num(dial)


def html() -> str:
    msa_ar, dial_ar = figures()
    logo = logo_svg()
    ticks = "".join(
        f'<i style="height:{14 if i % 5 else 22}px"></i>' for i in range(96)
    )
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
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

  /* vertical calibration ruler on the left edge */
  .edge {{ position:absolute; left:30px; top:170px; bottom:170px; width:22px;
           display:flex; flex-direction:column; justify-content:space-between; align-items:flex-start; }}
  .edge i {{ display:block; width:11px; height:1px; background:#a9c6ba; }}
  .edge i:nth-child(4n) {{ width:22px; background:#14624f; opacity:.75; }}

  header {{ display:flex; justify-content:space-between; align-items:baseline;
            border-bottom:1px solid #d8d4c7; padding-bottom:24px; }}
  .mono {{ font-family:'IBM Plex Mono','DejaVu Sans Mono',monospace; direction:ltr; unicode-bidi:isolate;
           font-size:23px; letter-spacing:.2em; color:#5f6a64; text-transform:uppercase; }}
  .mono b {{ color:#14624f; font-weight:600; }}

  main {{ flex:1; display:flex; flex-direction:column; justify-content:center; }}

  .eyebrow {{ font-size:26px; letter-spacing:.02em; color:#b4482c; margin-bottom:30px;
              display:flex; align-items:center; gap:16px; }}
  .eyebrow::before {{ content:''; width:54px; height:2px; background:#b4482c; display:block; }}

  h1 {{ font-size:108px; font-weight:700; line-height:1.32; letter-spacing:-.012em; }}

  .sub {{ margin-top:32px; font-size:45px; font-weight:400; line-height:1.6; color:#33403b;
          max-width:1460px; }}

  .rule {{ height:1px; background:#d8d4c7; margin:56px 0 46px; }}

  .stats {{ display:flex; align-items:stretch; }}
  .stat {{ flex:1 1 0; }}
  .stat + .stat {{ border-right:1px solid #d8d4c7; margin-right:70px; padding-right:70px; }}
  .num {{ font-size:198px; font-weight:700; line-height:1; letter-spacing:-.025em; }}
  .num.low {{ color:#b4482c; }}
  .lab {{ margin-top:20px; font-size:27px; line-height:1.55; color:#5f6a64; }}
  .lab strong {{ display:block; font-weight:600; color:#33403b; font-size:30px; margin-bottom:8px; }}

  .note {{ margin-top:50px; font-size:30px; line-height:1.72; color:#33403b;
           border-right:3px solid #14624f; padding-right:28px; max-width:1520px; }}

  .varieties {{ margin-top:52px; display:flex; align-items:center; flex-wrap:nowrap;
                font-size:31px; color:#33403b; }}
  .varieties span {{ padding:0 26px; white-space:nowrap; }}
  .varieties span:first-child {{ padding-right:0; }}
  .varieties i {{ width:5px; height:5px; background:#b4482c; border-radius:50%; display:block; flex:0 0 auto; }}
  .varieties .lead {{ color:#5f6a64; font-size:28px; padding-right:0; padding-left:30px; }}

  footer {{ border-top:1px solid #d8d4c7; padding-top:28px; }}
  .ruler {{ display:flex; justify-content:space-between; align-items:flex-end; height:24px; margin-bottom:30px; }}
  .ruler i {{ display:block; width:1px; height:8px; background:#c8ded4; }}
  .ruler i:nth-child(6n) {{ height:22px; background:#14624f; opacity:.4; }}
  .foot {{ display:flex; align-items:flex-end; justify-content:space-between; gap:54px; }}
  .url {{ font-family:'IBM Plex Mono',monospace; direction:ltr;
          unicode-bidi:isolate; font-size:23px; letter-spacing:.1em; color:#8a948e; padding-bottom:10px; }}
  .src {{ margin-top:26px; font-size:26px; color:#5f6a64; line-height:1.66; direction:rtl; text-align:right; }}
  .src b {{ color:#33403b; font-weight:600; }}
  .mark {{ width:300px; flex:0 0 auto; }}
  .mark svg {{ width:100%; height:auto; display:block; }}
</style></head>
<body>
  <div class="frame">
    <span class="tick tl"></span><span class="tick tr"></span>
    <span class="tick bl"></span><span class="tick br"></span>
    <div class="edge">{''.join('<i></i>' for _ in range(24))}</div>

    <header>
      <div class="mono"><b>AYAR</b> / عيار &nbsp;·&nbsp; DIALECT GAP V0.1</div>
      <div class="mono">BENCH NOTE 01 / 30</div>
    </header>

    <main>
      <div class="eyebrow">النتيجة التي صنعت عيار</div>
      <h1>اللوحة تقيس الفصحى.<br>عميلك يكتب بلهجته.</h1>
      <p class="sub">أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين.</p>

      <div class="rule"></div>

      <div class="stats">
        <div class="stat">
          <div class="num">{msa_ar}٪</div>
          <div class="lab"><strong>المتوسط العام</strong>فالكون H1 العربية · لوحة عربية مفتوحة</div>
        </div>
        <div class="stat">
          <div class="num low">{dial_ar}٪</div>
          <div class="lab"><strong>تقريباً · مقياس اللهجة</strong>الأداء على الكلام السعودي والخليجي</div>
        </div>
      </div>

      <p class="note">رقمان من اختبارين مختلفين، وليسا ترتيباً. الرقم العام لا يخبرك بما سيحدث في مكالمة من جدة.</p>

      <div class="varieties">
        <span class="lead">نقيس:</span><span>نجدي</span><i></i><span>حجازي</span><i></i><span>خليجي</span><i></i><span>عربيزي</span><i></i><span>مخلوط</span>
      </div>
    </main>

    <footer>
      <div class="ruler">{ticks}</div>
      <div class="foot">
        <div class="mark">{logo}</div>
        <div class="url">ayar-orpin.vercel.app</div>
      </div>
      <div class="src">
        <b>المصدر:</b> معيار عيار <bdi>v0.1</bdi> · ١ ديسمبر ٢٠٢٦<br>
        أرقام منشورة، ليست تشغيلاً من عيار. لا درجة بدون مصدر وتاريخ.
      </div>
    </footer>
  </div>
</body></html>"""


def main() -> None:
    page_html = html()
    src = pathlib.Path(__file__).resolve().parent / "day01.html"
    src.write_text(page_html, encoding="utf-8")
    out = OUT / "ayar-card-day01-2000.png"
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


if __name__ == "__main__":
    main()
