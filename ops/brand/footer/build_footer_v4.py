#!/usr/bin/env python3
"""Marqab email footer — v4, RTL instrument sheet.

Same instrument language as v3, mirrored for Arabic reading order: the brand, claim,
contacts and source line sit on the right and read right-to-left; the bench panel sits on
the left; the matrix rows start at the right edge; the top rule is green at the right.
The wordmark is set in Noto Kufi Arabic at 700.

Out: ops/brand/footer/v4/marqab-footer{,@2x}.png|jpg
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent / "v4"
HERE.mkdir(parents=True, exist_ok=True)
W, H = 600, 222

HTML = """<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:600px;height:222px}
body{font-family:'Inter',system-ui,sans-serif;color:#14201d;-webkit-font-smoothing:antialiased}
.frame{position:relative;width:600px;height:222px;overflow:hidden;background:#f8f6f0;direction:rtl}

/* engineering paper */
.grid{position:absolute;inset:0;
  background-image:linear-gradient(to right, rgba(20,32,29,.05) 1px, transparent 1px),
                   linear-gradient(to bottom, rgba(20,32,29,.05) 1px, transparent 1px);
  background-size:12px 12px;
  -webkit-mask-image:linear-gradient(255deg, rgba(0,0,0,.85), rgba(0,0,0,.25) 62%, rgba(0,0,0,.06));
          mask-image:linear-gradient(255deg, rgba(0,0,0,.85), rgba(0,0,0,.25) 62%, rgba(0,0,0,.06))}
.topline{position:absolute;top:0;left:0;right:0;height:2px;
  background:linear-gradient(to left,#14624f 0%,#14624f 22%,#b4482c 22%,#b4482c 26%,rgba(20,32,29,.12) 26%,rgba(20,32,29,.12) 100%)}

/* ---- right column (reading side) ---- */
.brand{position:absolute;right:30px;top:26px;display:flex;align-items:center;gap:11px}
.mark{width:24px;height:24px;color:#14201d}
.logo{font-family:'Noto Kufi Arabic',serif;font-weight:700;font-size:27px;line-height:.9;
  letter-spacing:-.9px;color:#0f1b18}

.tag{position:absolute;right:30px;top:64px;font-family:'IBM Plex Mono',monospace;font-size:7.6px;
  letter-spacing:.2em;text-transform:uppercase;color:#14624f;direction:ltr;text-align:right}
.tag i{font-style:normal;color:#a8a597}

.claim{position:absolute;right:30px;top:84px;width:262px;font-family:'Noto Kufi Arabic',serif;
  font-size:10.5px;line-height:1.95;color:#25322c;direction:rtl;text-align:right}

.contacts{position:absolute;right:30px;top:138px;display:flex;flex-direction:column;gap:9px}
.row{display:flex;align-items:center;gap:8px;direction:ltr;
  font-family:'IBM Plex Mono',monospace;font-size:8.4px;color:#2e3b35;letter-spacing:-.01em}
.row .sq{width:5px;height:5px;background:#b4482c;flex:0 0 5px}
.row .sq.g{background:#14624f}

.stamp{position:absolute;right:30px;bottom:15px;font-family:'IBM Plex Mono',monospace;font-size:7px;
  letter-spacing:.2em;text-transform:uppercase;color:#8b8778;direction:ltr;text-align:right}
.stamp b{color:#14624f;font-weight:600}

/* ---- instrument panel, mirrored to the left ---- */
.panel{position:absolute;left:24px;top:24px;width:262px;height:174px;background:#fffdf8;
  border:1px solid rgba(20,32,29,.16)}
.tick{position:absolute;width:7px;height:7px;border-color:#b4482c;border-style:solid;border-width:0}
.tick.tl{left:-1px;top:-1px;border-left-width:1.5px;border-top-width:1.5px}
.tick.tr{right:-1px;top:-1px;border-right-width:1.5px;border-top-width:1.5px}
.tick.bl{left:-1px;bottom:-1px;border-left-width:1.5px;border-bottom-width:1.5px}
.tick.br{right:-1px;bottom:-1px;border-right-width:1.5px;border-bottom-width:1.5px}

.phead{position:absolute;left:12px;right:12px;top:9px;display:flex;justify-content:space-between;
  align-items:baseline;font-family:'IBM Plex Mono',monospace;font-size:6.7px;letter-spacing:.18em;
  text-transform:uppercase;color:#8b8778}
.phead .lbl{direction:ltr}
.phead .ar{font-family:'Noto Kufi Arabic',serif;font-size:7.4px;letter-spacing:0;color:#5f6a64;
  font-weight:500;line-height:1}
.prule{position:absolute;left:12px;right:12px;top:24px;height:1px;background:rgba(20,32,29,.12)}

.matrix{position:absolute;left:12px;top:32px;right:12px}
.mrow{display:flex;align-items:center;height:22px}
.mrow .lab{width:46px;font-family:'Noto Kufi Arabic',serif;font-size:8px;color:#4d5a53;
  direction:rtl;text-align:right;padding-left:10px;margin-left:6px}
.cells{display:flex;gap:4px;flex:1;align-items:center}
.cell{flex:1;height:11px;border:1px solid rgba(20,32,29,.18)}
.cell.on{background:#2f7a63;border-color:#2f7a63}
.cell.hot{background:#b4482c;border-color:#b4482c}
.cell.soft{background:#c8ded4;border-color:#c8ded4}

.pfoot{position:absolute;left:12px;right:12px;bottom:10px;display:flex;justify-content:space-between;
  align-items:baseline;font-family:'IBM Plex Mono',monospace;font-size:6.5px;letter-spacing:.15em;
  text-transform:uppercase;color:#a8a597}
.pfoot .lbl{direction:ltr}
.pfoot .ar{font-family:'Noto Kufi Arabic',serif;font-size:7.2px;letter-spacing:0;text-transform:none}
.ruler{position:absolute;right:64px;left:12px;bottom:22px;height:5px;
  background-image:linear-gradient(to left, rgba(20,32,29,.22) 1px, transparent 1px);
  background-size:11px 5px;border-bottom:1px solid rgba(20,32,29,.22)}
</style></head><body>
<div class="frame">
  <div class="grid"></div><div class="topline"></div>

  <div class="brand">
    <svg class="mark" viewBox="0 0 28 28" fill="none">
      <rect x="1" y="1" width="26" height="26" rx="7" stroke="currentColor" stroke-width="1.3" opacity=".38"/>
      <path d="M8.5 20.5V13M14 20.5V9.5M19.5 20.5V15" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="14" cy="5.6" r="1.7" fill="#b4482c"/>
    </svg>
    <span class="logo">مرقب</span>
  </div>

  <div class="tag">MARQAB <i>·</i> ARABIC AI TEST BENCH</div>

  <p class="claim">نختبر الذكاء الاصطناعي على العربية كما تُقال في المكالمة والرسالة، وننشر ما يصمد فقط.</p>

  <div class="contacts">
    <div class="row"><span class="sq"></span><span>raqeeb@euphoriaexperiences.com</span></div>
    <div class="row"><span class="sq g"></span><span>marqab-orpin.vercel.app</span></div>
  </div>

  <div class="stamp"><b>NO SCORE</b> WITHOUT A SOURCE · <b>NO RANK</b> FOR SALE</div>

  <div class="panel">
    <span class="tick tl"></span><span class="tick tr"></span><span class="tick bl"></span><span class="tick br"></span>
    <div class="phead"><span class="ar">شبكة الاختبار</span><span class="lbl">Bench grid / 05 channels</span></div>
    <div class="prule"></div>

    <div class="matrix">
      <div class="mrow"><span class="lab">نجدي</span><div class="cells">
        <span class="cell on"></span><span class="cell on"></span><span class="cell"></span>
        <span class="cell on"></span><span class="cell soft"></span><span class="cell"></span><span class="cell on"></span></div></div>
      <div class="mrow"><span class="lab">حجازي</span><div class="cells">
        <span class="cell on"></span><span class="cell"></span><span class="cell on"></span>
        <span class="cell on"></span><span class="cell on"></span><span class="cell soft"></span><span class="cell"></span></div></div>
      <div class="mrow"><span class="lab">خليجي</span><div class="cells">
        <span class="cell soft"></span><span class="cell on"></span><span class="cell on"></span>
        <span class="cell"></span><span class="cell on"></span><span class="cell on"></span><span class="cell on"></span></div></div>
      <div class="mrow"><span class="lab">عربيزي</span><div class="cells">
        <span class="cell on"></span><span class="cell soft"></span><span class="cell"></span>
        <span class="cell on"></span><span class="cell"></span><span class="cell on"></span><span class="cell on"></span></div></div>
      <div class="mrow"><span class="lab">مختلط</span><div class="cells">
        <span class="cell"></span><span class="cell on"></span><span class="cell hot"></span>
        <span class="cell on"></span><span class="cell on"></span><span class="cell"></span><span class="cell on"></span></div></div>
    </div>

    <div class="ruler"></div>
    <div class="pfoot"><span class="ar">كل صف بمصدره</span><span class="lbl">Evidence per row</span></div>
  </div>
</div>
</body></html>
"""


def main() -> None:
    src = HERE / "footer.html"
    src.write_text(HTML, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scale, name in ((2, "marqab-footer@2x.png"), (1, "marqab-footer.png")):
            pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            pg.goto(src.as_uri())
            pg.wait_for_timeout(350)
            pg.screenshot(path=str(HERE / name))
            pg.close()
        b.close()
    from PIL import Image
    im = Image.open(HERE / "marqab-footer@2x.png").convert("RGB")
    im.resize((W, H), Image.LANCZOS).save(HERE / "marqab-footer.jpg", quality=94, subsampling=0, optimize=True)
    print("wrote v4:", *(p.name for p in sorted(HERE.glob("marqab-footer*"))))


if __name__ == "__main__":
    main()
