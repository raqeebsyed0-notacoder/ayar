#!/usr/bin/env python3
"""Marqab email footer — v2, editorial specimen.

Idea: the left half is a printed field-guide page (paper, wordmark, claim,
contacts); the right half is a dark specimen plate holding the five varieties
the bench actually reads, cut on a slanted edge. No score bars this time: a
chart in a footer implies numbers, and Marqab does not publish numbers it has
not measured. The specimen sheet carries the same idea without a false claim.

Output: ops/brand/footer/v2/*.png|jpg at 600x222 and 1200x444.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent / "v2"
HERE.mkdir(parents=True, exist_ok=True)
W, H = 600, 222

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:600px;height:222px}
body{font-family:'Inter',system-ui,sans-serif;color:#14201d;-webkit-font-smoothing:antialiased}
.frame{position:relative;width:600px;height:222px;overflow:hidden;
  background:radial-gradient(120% 150% at 6% 0%, #fcfaf4 0%, #f6f4ee 58%, #eeebe0 100%)}

.dots{position:absolute;left:0;top:0;width:352px;height:222px;opacity:.8;
  background-image:radial-gradient(rgba(20,32,29,.5) 0.8px, transparent 1px);
  background-size:12px 12px;
  -webkit-mask-image:radial-gradient(75% 80% at 8% 22%, rgba(0,0,0,.45), transparent 68%);
          mask-image:radial-gradient(75% 80% at 8% 22%, rgba(0,0,0,.45), transparent 68%)}

.plate{position:absolute;top:0;right:0;bottom:0;width:266px;background:#0d221c;
  clip-path:polygon(44px 0, 100% 0, 100% 100%, 0 100%)}
.plate .hair{position:absolute;top:0;bottom:0;left:44px;width:1.5px;background:#b4482c;opacity:.55;
  transform:skewX(-11.4deg);transform-origin:top left}
.plate .grain{position:absolute;inset:0;opacity:.16;
  background-image:radial-gradient(#9ed8c1 0.7px, transparent 0.9px);background-size:10px 10px;
  -webkit-mask-image:linear-gradient(112deg, rgba(0,0,0,.85), transparent 68%);
          mask-image:linear-gradient(112deg, rgba(0,0,0,.85), transparent 68%)}

/* ---- left page ---- */
.brand{position:absolute;left:32px;top:27px;display:flex;align-items:center;gap:11px}
.mark{width:26px;height:26px;color:#14201d}
.wordmark{display:flex;flex-direction:column}
.ar{font-family:'Noto Kufi Arabic',serif;font-weight:600;font-size:30px;line-height:.95;
  letter-spacing:-1px;color:#0f1b18}
.latin{font-size:8px;letter-spacing:.44em;text-transform:uppercase;color:#7b857f;
  font-weight:700;margin-top:5px}

.masthead{position:absolute;left:32px;right:270px;top:78px;height:1px;
  background:linear-gradient(90deg,rgba(20,32,29,.22),rgba(20,32,29,0))}
.en{position:absolute;left:32px;top:88px;width:300px;font-size:9px;line-height:1.5;
  color:#6c766f;letter-spacing:.02em;text-transform:none}

.claim{position:absolute;left:32px;top:110px;width:300px;
  font-family:'Noto Kufi Arabic',serif;font-size:11.5px;line-height:1.95;color:#26332d;
  direction:rtl;text-align:right}

.contacts{position:absolute;left:32px;top:158px;display:flex;flex-direction:column;gap:8px}
.row{display:flex;align-items:center;gap:7px;font-size:9px;color:#33403b;letter-spacing:.005em}
.row svg{width:10.5px;height:10.5px;color:#14624f;flex:0 0 10.5px}

.stamp{position:absolute;left:32px;bottom:16px;font-size:7px;letter-spacing:.2em;
  text-transform:uppercase;color:#b4482c;font-weight:700}
.stamp::before{content:"";display:inline-block;width:13px;height:1px;background:#b4482c;
  vertical-align:middle;margin-right:6px;opacity:.75}

/* ---- dark specimen plate ---- */
.cap{position:absolute;right:24px;top:28px;width:200px;text-align:right;direction:rtl;
  font-family:'Noto Kufi Arabic',serif;font-size:8.5px;color:#6f8a7d;letter-spacing:.02em}
.rows{position:absolute;right:24px;top:50px;width:200px}
.srow{display:flex;align-items:center;justify-content:space-between;height:26px;
  border-bottom:1px solid rgba(238,244,236,.09)}
.srow:last-child{border-bottom:0}
.srow .n{font-family:'Noto Kufi Arabic',serif;font-size:13px;color:#edf3ec;direction:rtl}
.srow .t{display:block;width:38px;height:1px;background:rgba(238,244,236,.2)}
.srow.hot .n{color:#f4b096}
.srow.hot .t{background:#b4482c;width:52px}
.foot{position:absolute;right:24px;bottom:16px;width:200px;text-align:right;direction:rtl;
  font-family:'Noto Kufi Arabic',serif;font-size:8.5px;color:#8aa79a}
.foot b{color:#dfeae3;font-weight:600}
</style></head><body>
<div class="frame">
  <div class="dots"></div>

  <div class="plate">
    <div class="grain"></div><div class="hair"></div>
  </div>

  <div class="brand">
    <svg class="mark" viewBox="0 0 28 28" fill="none">
      <rect x="1" y="1" width="26" height="26" rx="7" stroke="currentColor" stroke-width="1.3" opacity=".38"/>
      <path d="M8.5 20.5V13M14 20.5V9.5M19.5 20.5V15" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="14" cy="5.6" r="1.7" fill="#b4482c"/>
    </svg>
    <span class="wordmark"><span class="ar">مرقب</span><span class="latin">Marqab</span></span>
  </div>

  <div class="masthead"></div>
  <p class="en">An independent test bench for AI on the Arabic people actually speak.</p>
  <p class="claim">نقيس الذكاء الاصطناعي على العربية كما تُقال في المكالمة والرسالة، لا كما تُكتب في التقرير.</p>

  <div class="contacts">
    <div class="row">
      <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5">
        <rect x="1.4" y="3.2" width="13.2" height="9.6" rx="1.6"/><path d="m2 4.4 6 4.2 6-4.2"/>
      </svg>
      <span>raqeeb@euphoriaexperiences.com</span>
    </div>
    <div class="row">
      <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5">
        <circle cx="8" cy="8" r="6.3"/><path d="M1.7 8h12.6M8 1.7c2.1 2 3.1 4 3.1 6.3S10.1 12.3 8 14.3C5.9 12.3 4.9 10.3 4.9 8S5.9 3.7 8 1.7"/>
      </svg>
      <span>marqab-orpin.vercel.app</span>
    </div>
  </div>

  <div class="stamp">No score without a source</div>

  <div class="cap">ما نقيسه</div>
  <div class="rows">
    <div class="srow"><span class="t"></span><span class="n">نجدي</span></div>
    <div class="srow"><span class="t"></span><span class="n">حجازي</span></div>
    <div class="srow"><span class="t"></span><span class="n">خليجي</span></div>
    <div class="srow"><span class="t"></span><span class="n">عربيزي</span></div>
    <div class="srow hot"><span class="t"></span><span class="n">مختلط</span></div>
  </div>

  <div class="foot"><b>الفصحى ليست المقياس.</b></div>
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
    print("wrote v2:", *(p.name for p in sorted(HERE.glob("marqab-footer*"))))


if __name__ == "__main__":
    main()
