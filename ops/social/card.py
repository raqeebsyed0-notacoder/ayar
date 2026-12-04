#!/usr/bin/env python3
"""Render one day of the Ayar series on the approved paper template.

The design, palette and the brand lock are fixed; only the words change. Every card
imports the mark from brand_lock so no day can drift the logo.

    from card import render
    render(headline, sub, out_path, kicker="من قياس عيار", figures=[...], note="")
"""
from __future__ import annotations

import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "brand" / "social"))
from brand_lock import SIGNATURE_CSS, signature  # noqa: E402

SIZE = 2000


def _fig(figures) -> str:
    if not figures:
        return ""
    cells = []
    for i, (value, label, detail) in enumerate(figures[:2]):
        cls = "num low" if i else "num"
        cells.append(
            f'<div class="stat"><div class="{cls}">{value}٪</div>'
            f'<div class="lab"><strong>{label}</strong>{detail}</div></div>'
        )
    return '<div class="rule"></div><div class="stats">' + "".join(cells) + "</div>"


def build_html(headline: str, sub: str, kicker: str, figures=None, note: str = "",
               question: str = "") -> str:
    ticks = "".join(f'<i style="height:{14 if i % 5 else 22}px"></i>' for i in range(96))
    h = headline.replace("\n", "<br>")
    n = len(headline.replace("\n", " "))
    hsize = 108 if figures else (142 if n <= 30 else 118 if n <= 45 else 104)
    note_html = f'<p class="note">{note}</p>' if note else ""
    tail = ""
    if not figures and question:
        tail = f'<div class="rule"></div><p class="q">{question}</p>'
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
  @font-face {{ font-family:'Kufi'; src:local('Noto Kufi Arabic'); font-weight:100 900; }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body {{ width:{SIZE}px; height:{SIZE}px; }}
  body {{
    background:#f8f6f0; font-family:'Kufi','Noto Kufi Arabic',sans-serif; color:#14201d;
    -webkit-font-smoothing:antialiased;
    background-image:
      repeating-linear-gradient(0deg, rgba(20,32,29,.05) 0 1px, transparent 1px 50px),
      repeating-linear-gradient(90deg, rgba(20,32,29,.05) 0 1px, transparent 1px 50px);
  }}
  .frame {{ position:absolute; inset:44px; border:1px solid #d8d4c7;
            padding:82px 92px 70px; display:flex; flex-direction:column;
            background:rgba(248,246,240,.92); }}
  .tick {{ position:absolute; width:30px; height:30px; }}
  .tick::before, .tick::after {{ content:''; position:absolute; background:#14624f; }}
  .tick::before {{ width:2px; height:30px; }}
  .tick::after  {{ height:2px; width:30px; }}
  .tl {{ top:-1px; right:-1px; }}   .tl::before {{ right:0; top:0; }}   .tl::after {{ right:0; top:0; }}
  .tr {{ top:-1px; left:-1px; }}    .tr::before {{ left:0; top:0; }}    .tr::after {{ left:0; top:0; }}
  .bl {{ bottom:-1px; right:-1px; }}.bl::before {{ right:0; bottom:0; }}.bl::after {{ right:0; bottom:0; }}
  .br {{ bottom:-1px; left:-1px; }} .br::before {{ left:0; bottom:0; }} .br::after {{ left:0; bottom:0; }}
  .edge {{ position:absolute; left:30px; top:170px; bottom:170px; width:22px;
           display:flex; flex-direction:column; justify-content:space-between; align-items:flex-start; }}
  .edge i {{ display:block; width:11px; height:1px; background:#a9c6ba; }}
  .edge i:nth-child(4n) {{ width:22px; background:#14624f; opacity:.75; }}
  main {{ flex:1; display:flex; flex-direction:column; justify-content:center; }}
  .eyebrow {{ font-size:26px; letter-spacing:.02em; color:#b4482c; margin-bottom:30px;
              display:flex; align-items:center; gap:16px; }}
  .eyebrow::before {{ content:''; width:54px; height:2px; background:#b4482c; display:block; }}
  h1 {{ font-size:{hsize}px; font-weight:700; line-height:{'1.32' if figures else '1.28'}; letter-spacing:-.012em; }}
  .q {{ font-size:52px; font-weight:600; line-height:1.5; color:#b4482c; max-width:1500px; }}
  .sub {{ margin-top:32px; font-size:44px; font-weight:400; line-height:1.6; color:#33403b;
          max-width:1500px; }}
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
  footer {{ border-top:1px solid #d8d4c7; padding-top:28px; margin-bottom:384px; }}
  .ruler {{ display:flex; justify-content:space-between; align-items:flex-end; height:24px; margin-bottom:30px; }}
  .ruler i {{ display:block; width:1px; height:8px; background:#c8ded4; }}
  .ruler i:nth-child(6n) {{ height:22px; background:#14624f; opacity:.4; }}
{SIGNATURE_CSS}
</style></head>
<body>
  <div class="frame">
    <span class="tick tl"></span><span class="tick tr"></span>
    <span class="tick bl"></span><span class="tick br"></span>
    <div class="edge">{''.join('<i></i>' for _ in range(24))}</div>
    <main>
      <div class="eyebrow">{kicker}</div>
      <h1>{h}</h1>
      <p class="sub">{sub}</p>
      {_fig(figures)}
      {tail}
      {note_html}
    </main>
    <footer><div class="ruler">{ticks}</div></footer>
  </div>
  {signature(False)}
</body></html>"""


def render(headline: str, sub: str, out: pathlib.Path, kicker: str = "من قياس عيار",
           figures=None, note: str = "", question: str = "") -> pathlib.Path:
    html = build_html(headline, sub, kicker, figures, note, question)
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(out))
        b.close()
    return out
