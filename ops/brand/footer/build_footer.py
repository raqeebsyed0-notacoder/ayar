#!/usr/bin/env python3
"""Render the Marqab email footer banner.

Output (ops/brand/footer/):
  marqab-footer@2x.png   1200x444  — retina source, drop into email as @2x
  marqab-footer.png       600x222  — the delivered size
  marqab-footer.jpg       600x222  — JPEG for clients that block PNG-on-CID

The banner is drawn, not generated: every glyph is real type (Noto Kufi Arabic +
Inter), so the wordmark, the Arabic and the address cannot come out misspelled
the way an image model renders lettering.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
W, H = 600, 222

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
:root{
  --paper:#f6f4ee; --ink:#14201d; --line:#dfdcd1; --muted:#5f6a64;
  --accent:#14624f; --accent-2:#2f8a70; --coral:#b4482c; --sand:#e7e2d5;
}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:600px;height:222px}
body{background:var(--paper);font-family:'Inter',system-ui,sans-serif;color:var(--ink);
     -webkit-font-smoothing:antialiased}
.frame{position:relative;width:600px;height:222px;overflow:hidden;background:var(--paper)}

/* left plate — the dark field, cut on the diagonal */
.edge{position:absolute;inset:0 40% 0 0;background:var(--coral);opacity:.75;
       clip-path:polygon(0 0, 88% 0, 100% 100%, 0 100%);transform:translateX(1.6px)}
.plate{position:absolute;inset:0 40% 0 0;background:var(--ink);
       clip-path:polygon(0 0, 88% 0, 100% 100%, 0 100%)}

.brand{position:absolute;left:30px;top:26px;display:flex;align-items:center;gap:11px}
.mark{width:30px;height:30px;display:block;color:#bce7d6}
.ar{font-family:'Noto Kufi Arabic',serif;font-size:27px;font-weight:600;color:#f2f6f0;
    line-height:1;direction:rtl;letter-spacing:-.5px}
.latin{font-size:9.5px;letter-spacing:.3em;text-transform:uppercase;color:#8fa89d;
       font-weight:600;margin-left:2px}

.rule{position:absolute;left:30px;right:22%;top:78px;height:1px;
      background:linear-gradient(90deg,rgba(255,255,255,.18),rgba(255,255,255,0))}

.claim{position:absolute;left:30px;top:92px;width:250px}
.claim .en{font-size:11px;line-height:1.45;color:#d7e2da;letter-spacing:.005em}


.contact{position:absolute;left:30px;top:146px;display:flex;flex-direction:column;gap:7px}
.row{display:flex;align-items:center;gap:8px;font-size:10.5px;color:#c8d6cd;letter-spacing:.01em}
.row svg{width:12px;height:12px;flex:0 0 12px;color:#7fc9ad}
.row .val{font-family:'Inter',sans-serif}
.mail{color:#e9f2ec}

.stamp{position:absolute;left:30px;bottom:18px;font-size:9px;letter-spacing:.16em;
       text-transform:uppercase;color:#f0a184;font-weight:600}

/* right field — what the bench measures, drawn as scored bars */
.chart{position:absolute;left:398px;right:26px;top:34px;bottom:34px}
.chart .label{font-size:7.5px;letter-spacing:.2em;text-transform:uppercase;color:#9a9583;
              font-weight:600}
.chart .sub{position:absolute;left:0;right:0;bottom:0;font-family:'Noto Kufi Arabic',serif;
            font-size:9.5px;color:#767361;direction:rtl;text-align:right}
.baseline{position:absolute;left:0;right:0;top:92px;height:1px;background:var(--line)}
.bars{position:absolute;left:0;right:0;top:0;height:92px;display:flex;align-items:flex-end;
      gap:9px;padding-right:2px}
.bar{flex:1;background:var(--accent);border-radius:2px 2px 0 0;position:relative;opacity:.92}
.bar.b2{background:var(--accent-2)}
.bar.hot{background:var(--coral)}
.bar::after{content:"";position:absolute;left:0;right:0;top:-4px;height:1.5px;
            background:currentColor;color:inherit;opacity:0}
.ticks{position:absolute;left:0;right:0;top:98px;display:flex;gap:9px;padding-right:2px}
.tick{flex:1;text-align:center;font-family:'Noto Kufi Arabic',serif;font-size:8.5px;
      color:#7d7a69;direction:rtl}
.grid{position:absolute;left:0;right:0;top:0;height:92px;
      background-image:linear-gradient(to bottom,rgba(20,32,29,.07) 1px,transparent 1px);
      background-size:100% 23px;pointer-events:none}
</style></head><body>
<div class="frame">
  <div class="edge"></div>
  <div class="plate"></div>

  <div class="brand">
    <svg class="mark" viewBox="0 0 28 28" fill="none">
      <rect x="1" y="1" width="26" height="26" rx="7" stroke="currentColor" stroke-width="1.4" opacity=".45"/>
      <path d="M8.5 20.5V13M14 20.5V9.5M19.5 20.5V15" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/>
      <circle cx="14" cy="5.6" r="1.7" fill="#df7956"/>
    </svg>
    <span class="ar">مرقب</span>
    <span class="latin">Marqab</span>
  </div>

  <div class="rule"></div>

  <div class="claim">
    <p class="en">An independent test bench for AI on the Arabic<br>people actually speak.</p>
  </div>

  <div class="contact">
    <div class="row">
      <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4">
        <rect x="1.4" y="3.2" width="13.2" height="9.6" rx="1.6"/><path d="m2 4.4 6 4.2 6-4.2"/>
      </svg>
      <span class="val mail">raqeeb@euphoriaexperiences.com</span>
    </div>
    <div class="row">
      <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4">
        <circle cx="8" cy="8" r="6.4"/><path d="M1.6 8h12.8M8 1.6c2.2 2 3.2 4.1 3.2 6.4S10.2 12.4 8 14.4C5.8 12.4 4.8 10.3 4.8 8S5.8 3.6 8 1.6"/>
      </svg>
      <span class="val">marqab-orpin.vercel.app</span>
    </div>
  </div>

  <div class="stamp">No score without a source</div>

  <div class="chart">
    <div class="label">What we measure</div>
    <div class="sub">الفصحى ليست المقياس</div>
    <div class="grid"></div>
    <div class="bars">
      <div class="bar" style="height:34%"></div>
      <div class="bar b2" style="height:52%"></div>
      <div class="bar" style="height:27%"></div>
      <div class="bar b2" style="height:64%"></div>
      <div class="bar hot" style="height:82%"></div>
    </div>
    <div class="baseline"></div>
    <div class="ticks">
      <span class="tick">نجدي</span><span class="tick">حجازي</span>
      <span class="tick">خليجي</span><span class="tick">عربيزي</span>
      <span class="tick">متنقّل</span>
    </div>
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
            pg.screenshot(path=str(HERE / name), clip={"x": 0, "y": 0, "width": W, "height": H})
            pg.close()
        b.close()
    # a JPEG copy for clients that inline PNG badly
    from PIL import Image
    im = Image.open(HERE / "marqab-footer@2x.png").convert("RGB")
    im.resize((W, H), Image.LANCZOS).save(HERE / "marqab-footer.jpg", quality=94, subsampling=0, optimize=True)
    print("wrote", *(p.name for p in sorted(HERE.glob("marqab-footer*"))))


if __name__ == "__main__":
    main()
