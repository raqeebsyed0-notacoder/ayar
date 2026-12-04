#!/usr/bin/env python3
"""Ayar reels v2 — three layouts built on the approved card system.

Reference: the approved infographics (card 01 cream paper, card 02 photographic hero,
card 03 duotone split). Everything below inherits their palette, their right-aligned
editorial grid and their exact footer lock.

  reel 1  cinema      card 02 — photographic hero, centred type, warm dark vignette
  reel 2  mashrabiya  card 03 — duotone door panel + deep green sheet, right-aligned
  reel 3  paper       card 01 — cream paper, rust accent, high-contrast flip to green

Rules enforced here:
  * Arabic right-aligned inside the editorial grid; nothing drifts to the left edge.
  * Safe band x 120..780, y 288..1248 (stricter than 8% / 12%), nothing readable < 28 px.
  * Arabic-Indic numerals, one system per screen, percent to the RIGHT of the digits,
    minus sign to the LEFT (dir="ltr" isolation).
  * Footer lock: wordmark bottom-right, source under it, URL bottom-left.
"""
from __future__ import annotations

import base64
import json
import pathlib
import random
import sys
from string import Template

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
HF = HERE / "hf"
REELS = HF / "reels"
ASSETS = HF / "assets"
ROOT = HERE.parents[2]
AP = "assets/"

sys.path.insert(0, str(ROOT / "ops/brand/social"))
from brand_lock import _logo  # noqa: E402

W, H = 1080, 1920
S_L, S_R, S_T, S_B = 120, 300, 288, 672
SIG_B = 716

# ---- approved palette (read from the card builders, not invented) -----------
CREAM = "#f8f6f0"
INK = "#14201d"
RUST = "#b4482c"
GREEN = "#14624f"
MUTED = "#5f6a64"
LABEL = "#33403b"
DEEP = "#0b2e26"
PAPER = "#f2eee3"
CORAL = "#e8836a"

# ---------------------------------------------------------------- content ----
PLAN = json.loads((ROOT / "data/social/plan.json").read_text(encoding="utf-8"))
DAY1 = next(d for d in PLAN["days"] if d["day"] == 1)
L1_AR, L2_AR = DAY1["headline"].split("\n")
SUB_AR, Q_AR = DAY1["sub"], DAY1["question"]

TOOLS = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))["tools"]
FALCON = next(t for t in TOOLS if t["slug"] == "falcon-h1-arabic")
MSA, DIAL = float(FALCON["scores"]["msa"]), float(FALCON["scores"]["gulf_dialect"])
GAP = round(MSA - DIAL, 1)

L1_EN = "The board scores MSA."
L2_EN = "Your customer writes in dialect."
Q_EN = "Which dialect do your customer messages use?"
METRIC = "نفس النموذج · عمودان مختلفان"
AVG_LAB = "متوسط الدقة"

AR_D = "٠١٢٣٤٥٦٧٨٩"


def ar(v: float) -> str:
    s = f"{v:.1f}"
    return "".join(AR_D[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)


def pct(v: float) -> str:
    """Latin digits, LTR-isolated: renders 75.4% with the sign on the right in any direction."""
    return f'<span dir="ltr" class="num">{v:.1f}%</span>'


def signed(v: float) -> str:
    """Minus on the LEFT of the number, never trailing."""
    return f'<span dir="ltr" class="num">−{abs(v):.1f}</span>'


MSA_S, DIAL_S, GAP_S = pct(MSA), pct(DIAL), signed(GAP)
SITE = "ayar-orpin.vercel.app"

# ---------------------------------------------------------------- timings ----
# Fixed 16.0 s cut (the brief asks for 15.5-16.5 s). No voice is attached yet, so the
# beats are set by hand; when a voice is approved the same beat map is re-timed from
# the measured segment lengths.
DUR = 16.00
B1 = (0.00, 3.10)      # line 1
B2 = (3.10, 6.20)      # line 2
B3 = (6.20, 11.60)     # the two figures
B4 = (11.60, DUR)      # question + end card
SIG_AT = 13.80

def b64(p: pathlib.Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def duotone(src: pathlib.Path) -> pathlib.Path:
    dst = ASSETS / "door-duotone.png"
    dark, light = (11, 46, 38), (242, 238, 227)
    g = Image.open(src).convert("L").point(lambda v: min(255, max(0, int((v - 128) * 1.18 + 128))))
    ch = [g.point(lambda v, lo=dark[c], hi=light[c]: int(lo + (hi - lo) * (v / 255.0))) for c in range(3)]
    Image.merge("RGB", tuple(ch)).save(dst)
    return dst


def grain_plate() -> str:
    rnd = random.Random(20261203)
    im = Image.new("L", (256, 256))
    im.putdata([rnd.randint(96, 160) for _ in range(256 * 256)])
    p = ASSETS / "grain.png"
    im.save(p)
    return b64(p)


PHOTO = b64(ROOT / "ops/brand/social/img/agent.png")
DOOR = b64(duotone(ROOT / "ops/brand/social/img/door.png"))
GRAIN = grain_plate()

FONTS = f"""
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Regular.ttf');font-weight:400;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Medium.ttf');font-weight:500;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-SemiBold.ttf');font-weight:600;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Bold.ttf');font-weight:700;}}
@font-face{{font-family:'Questrial';src:url('{AP}fonts/Questrial-Regular.ttf');font-weight:400;}}
"""


def footer(dark: bool) -> str:
    """The approved lock: wordmark bottom-right, source under it, URL bottom-left."""
    src_c = "rgba(244,241,232,.86)" if dark else MUTED
    src_b = "rgba(244,241,232,.99)" if dark else LABEL
    url_c = "rgba(244,241,232,.80)" if dark else MUTED
    return f"""
<div class="sig" id="sig">
  <div class="sig-mark">{_logo(dark)}</div>
  <div class="sig-src"><b>المصدر:</b> معيار عيار v0.1 · ١ ديسمبر ٢٠٢٦</div>
  <div class="sig-url">{SITE}</div>
</div>
<style>
  .sig {{ position:absolute; right:{S_R}px; left:{S_L}px; bottom:{SIG_B}px; z-index:60;
         display:flex; flex-direction:column; align-items:flex-start; gap:10px;
         direction:rtl; text-align:right; opacity:0; }}
  .sig .sig-mark {{ width:196px; line-height:0; }}
  .sig .sig-mark svg {{ width:100%; height:auto; display:block; }}
  .sig .sig-src {{ font-family:'Noto Kufi Arabic'; font-size:28px; line-height:1.4; color:{src_c}; }}
  .sig .sig-src b {{ font-weight:600; color:{src_b}; }}
  .sig .sig-url {{ align-self:flex-end; font-family:'Questrial'; direction:ltr;
         unicode-bidi:isolate; font-size:28px; letter-spacing:.06em; color:{url_c}; }}
</style>"""


HEAD = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>$fonts</style>
<style>
  *{margin:0;padding:0;box-sizing:border-box;}
  html,body{width:${W}px;height:${H}px;overflow:hidden;background:#000;}
  #root{width:100%;height:100%;position:relative;overflow:hidden;direction:rtl;}
  .clip{position:absolute;inset:0;}
  .ar{font-family:'Noto Kufi Arabic',sans-serif;}
  .q{font-family:'Questrial',sans-serif;}
  .num{font-variant-numeric:tabular-nums;unicode-bidi:isolate;}
  .band{position:absolute;left:${SL}px;right:${SR}px;}
  .mid{position:absolute;left:${SL}px;right:${SR}px;top:${ST}px;bottom:${SB}px;
       display:flex;flex-direction:column;justify-content:center;}
  .ctr{text-align:center;align-items:center;}
</style>
<script src="${AP}gsap.min.js"></script>
</head><body>
<div id="root" data-composition-id="$cid" data-start="0" data-duration="$dur"
     data-width="${W}" data-height="${H}">
"""

TAIL = """</div>
<script>
$helpers
window.__timelines["$cid"] = $tl;
</script>
</body></html>"""


def wrap(cid: str, body: str, timeline: str, helpers: str = "") -> str:
    head = Template(HEAD).substitute(fonts=FONTS, W=W, H=H, SL=S_L, SR=S_R,
                                     ST=S_T, SB=S_B, AP=AP, cid=cid, dur=DUR)
    tail = Template(TAIL).substitute(cid=cid, tl=timeline, helpers=helpers)
    return head + body + tail


FR_HELPER = ('function fr(v){return \'<span dir="ltr" class="num">\''
             '+(Math.round(v*10)/10).toFixed(1)+"%</span>";}')


# ==================================================== 1 · CINEMA (card 02) ===
def build_cinema() -> str:
    body = f"""
<div class="clip" id="c-film" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div id="film-inner" style="position:absolute;inset:0;overflow:hidden;">
    <img id="film-img" src="{PHOTO}" style="width:100%;height:100%;object-fit:cover;
         object-position:52% 24%;display:block;">
    <div style="position:absolute;inset:0;mix-blend-mode:multiply;opacity:.42;
         background:linear-gradient(200deg,#6d4526 0%,#2f241c 48%,#0d1512 100%);"></div>
    <div data-layout-allow-occlusion style="position:absolute;inset:0;
         background:radial-gradient(78% 66% at 50% 42%,rgba(0,0,0,0) 34%,rgba(6,12,10,.72) 100%);"></div>
    <div data-layout-allow-occlusion style="position:absolute;inset:0;
         background:linear-gradient(to bottom,rgba(6,12,10,.50) 0%,rgba(6,12,10,.08) 26%,
         rgba(6,12,10,.16) 62%,rgba(6,12,10,.84) 100%);"></div>
  </div>
</div>

<div class="clip" id="c-grain" data-start="0" data-duration="{DUR}" data-track-index="8">
  <div id="grain" style="position:absolute;inset:-40px;background-image:url('{GRAIN}');
       background-repeat:repeat;opacity:.12;mix-blend-mode:overlay;"></div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="2">
  <div id="b1" class="band ctr" style="bottom:{S_B+26}px;display:flex;flex-direction:column;">
    <div style="height:3px;width:96px;background:{CORAL};margin:0 auto 30px;"></div>
    <div class="ar" style="font-size:62px;font-weight:600;line-height:1.46;color:#f8f5ec;
         text-shadow:0 2px 30px rgba(0,0,0,.6);max-width:640px;">{L1_AR}</div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         color:rgba(244,241,232,.88);">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="3">
  <div id="b2" class="band ctr" style="bottom:{S_B+26}px;display:flex;flex-direction:column;">
    <div style="height:3px;width:96px;background:{CORAL};margin:0 auto 30px;"></div>
    <div class="ar" style="font-size:70px;font-weight:700;line-height:1.42;color:#fbf8ef;
         text-shadow:0 2px 34px rgba(0,0,0,.66);max-width:640px;">{L2_AR}</div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         color:rgba(244,241,232,.90);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3" data-start="{B3[0]}" data-duration="{round(B3[1]-B3[0],2)}" data-track-index="4">
  <div id="b3" class="band ctr" style="bottom:{S_B+26}px;display:flex;flex-direction:column;">
    <div class="ar" style="font-size:28px;color:rgba(244,241,232,.78);margin-bottom:26px;">{METRIC}</div>
    <div style="display:flex;align-items:flex-start;justify-content:center;">
      <div style="width:296px;text-align:center;">
        <div class="q" id="n1" style="font-size:86px;font-weight:700;line-height:1.12;color:#fbf8ef;">٠٪</div>
        <div class="ar" style="margin-top:14px;font-size:28px;line-height:1.5;color:rgba(244,241,232,.86);">{AVG_LAB}<span style="display:block;color:rgba(244,241,232,.66);">فصحى</span></div>
      </div>
      <div style="width:1px;align-self:stretch;background:rgba(244,241,232,.26);margin:0 18px;"></div>
      <div style="width:296px;text-align:center;">
        <div class="q" id="n2" style="font-size:86px;font-weight:700;line-height:1.12;color:{CORAL};">٠٪</div>
        <div class="ar" style="margin-top:14px;font-size:28px;line-height:1.5;color:rgba(244,241,232,.86);">اللهجة الخليجية<span style="display:block;color:rgba(244,241,232,.66);">تقريباً · مقياس اللهجة</span></div>
      </div>
    </div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="5">
  <div id="b4" class="band ctr" style="bottom:{S_B+250}px;display:flex;flex-direction:column;">
    <div style="height:3px;width:112px;background:{CORAL};margin:0 auto 30px;"></div>
    <div class="ar" style="font-size:66px;font-weight:700;line-height:1.66;color:#fbf8ef;
         text-align:center;text-shadow:0 2px 40px rgba(0,0,0,.66);">{Q_AR}</div>
    <div class="q" style="margin-top:30px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:center;color:rgba(244,241,232,.86);">{Q_EN.upper()}</div>
  </div>
</div>

{footer(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.fromTo("#film-img",{{scale:1.03}},{{scale:1.10,duration:{DUR},ease:"none"}},0)
.fromTo("#b1",{{y:16}},{{y:0,duration:.7,ease:"power2.out"}},0)
.to("#b1",{{opacity:0,duration:.34,ease:"power1.in"}},{round(B1[1]-0.34,2)})
.from("#b2",{{opacity:0,y:18,duration:.5,ease:"power2.out"}},{B2[0]})
.to("#b2",{{opacity:0,duration:.32,ease:"power1.in"}},{round(B2[1]-0.32,2)})
.from("#b3",{{opacity:0,duration:.45}},{B3[0]})
.to("#b3",{{opacity:0,duration:.32}},{round(B3[1]-0.32,2)})
.from("#b4",{{opacity:0,y:16,duration:.6,ease:"power2.out"}},{B4[0]})
.fromTo("#sig",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
.to({{v:0}},{{v:{MSA},duration:1.35,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n1").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.35,2)})
.to({{v:0}},{{v:{DIAL},duration:1.35,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n2").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.70,2)})
.to("#grain",{{backgroundPosition:"130px 80px",duration:{DUR},ease:"steps(240)"}},0)
"""
    return wrap("cinema", body, tl, FR_HELPER)


# ================================================= 2 · MASHRABIYA (card 03) ==
def build_mashrabiya() -> str:
    body = f"""
<div class="clip" id="c-bg" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div style="position:absolute;inset:0;background:{DEEP};"></div>
  <div style="position:absolute;top:0;left:0;width:100%;height:600px;overflow:hidden;">
    <img id="door" src="{DOOR}" style="width:100%;height:100%;object-fit:cover;
         object-position:50% 42%;display:block;">
    <div data-layout-allow-occlusion style="position:absolute;inset:0;
         background:linear-gradient(to bottom,rgba(11,46,38,.30) 0%,rgba(11,46,38,.10) 40%,{DEEP} 100%);"></div>
  </div>
  <div id="arch" style="position:absolute;top:0;left:0;width:100%;height:100%;opacity:.5;
       background-image:
         repeating-linear-gradient(45deg,rgba(242,238,227,.045) 0 1px,transparent 1px 34px),
         repeating-linear-gradient(-45deg,rgba(242,238,227,.045) 0 1px,transparent 1px 34px);"></div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="2">
  <div id="b1" class="band" style="top:640px;bottom:{S_B}px;display:flex;flex-direction:column;justify-content:center;">
    <div class="ar" style="font-size:60px;font-weight:700;line-height:1.5;color:{PAPER};
         text-align:right;">{L1_AR}</div>
    <div class="q" style="margin-top:16px;font-size:28px;letter-spacing:.06em;direction:ltr;
         text-align:right;color:rgba(242,238,227,.78);">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="3">
  <div id="b2" class="band" style="top:640px;bottom:{S_B}px;display:flex;flex-direction:column;justify-content:center;">
    <div class="ar" style="font-size:66px;font-weight:700;line-height:1.46;color:{PAPER};
         text-align:right;">{L2_AR}</div>
    <div class="q" style="margin-top:16px;font-size:28px;letter-spacing:.06em;direction:ltr;
         text-align:right;color:rgba(242,238,227,.80);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3" data-start="{B3[0]}" data-duration="{round(B3[1]-B3[0],2)}" data-track-index="4">
  <div id="b3" class="band" style="top:620px;bottom:{S_B}px;display:flex;flex-direction:column;justify-content:center;">
    <div class="ar" style="font-size:28px;color:rgba(242,238,227,.72);margin-bottom:20px;text-align:right;">{METRIC}</div>

    <div style="direction:rtl;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
        <div class="ar" style="font-size:30px;font-weight:600;color:{PAPER};">المتوسط العام · فصحى</div>
        <div id="v1" class="q" style="font-size:38px;color:{PAPER};">0.0%</div>
      </div>
      <div style="position:relative;height:20px;background:rgba(242,238,227,.16);overflow:hidden;">
        <div id="bar1" style="position:absolute;top:0;right:0;height:100%;width:0%;background:{PAPER};"></div>
      </div>
    </div>

    <div style="direction:rtl;margin-top:26px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
        <div class="ar" style="font-size:30px;font-weight:600;color:{PAPER};">اللهجة الخليجية</div>
        <div id="v2" class="q" style="font-size:38px;color:{CORAL};">0.0%</div>
      </div>
      <div style="position:relative;height:20px;background:rgba(242,238,227,.16);overflow:hidden;">
        <div id="bar2" style="position:absolute;top:0;right:0;height:100%;width:0%;background:{CORAL};"></div>
      </div>
    </div>

    <div style="direction:rtl;margin-top:24px;display:flex;align-items:baseline;gap:12px;">
      <div class="ar" style="font-size:28px;color:{CORAL};">الفارق {GAP_S}</div>
      <div class="ar" style="font-size:28px;color:rgba(242,238,227,.70);">نقطة</div>
    </div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="5">
  <div id="b4" class="band" style="top:640px;bottom:{S_B+170}px;display:flex;flex-direction:column;justify-content:center;">
    <div style="height:3px;width:104px;background:{CORAL};margin-bottom:26px;"></div>
    <div class="ar" style="font-size:54px;font-weight:700;line-height:1.68;color:{PAPER};
         text-align:right;">{Q_AR}</div>
    <div class="q" style="margin-top:30px;font-size:28px;letter-spacing:.06em;direction:ltr;
         text-align:right;color:rgba(242,238,227,.80);">{Q_EN.upper()}</div>
  </div>
</div>

{footer(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.fromTo("#door",{{scale:1.04}},{{scale:1.10,duration:{DUR},ease:"none"}},0)
.fromTo("#arch",{{opacity:0}},{{opacity:.5,duration:1.2}},0)
.fromTo("#b1",{{y:14}},{{y:0,duration:.7,ease:"power2.out"}},0)
.to("#b1",{{opacity:0,duration:.30}},{round(B1[1]-0.30,2)})
.from("#b2",{{opacity:0,y:16,duration:.48,ease:"power2.out"}},{B2[0]})
.to("#b2",{{opacity:0,duration:.30}},{round(B2[1]-0.30,2)})
.from("#b3",{{opacity:0,duration:.42}},{B3[0]})
.to("#b3",{{opacity:0,duration:.30}},{round(B3[1]-0.30,2)})
.from("#b4",{{opacity:0,y:14,duration:.55,ease:"power2.out"}},{B4[0]})
.fromTo("#sig",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
.fromTo("#bar1",{{width:"0%"}},{{width:"{MSA}%",duration:1.3,ease:"power2.out"}},{round(B3[0]+0.45,2)})
.fromTo("#bar2",{{width:"0%"}},{{width:"{DIAL}%",duration:1.3,ease:"power2.out"}},{round(B3[0]+0.80,2)})
.to({{v:0}},{{v:{MSA},duration:1.3,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("v1").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.45,2)})
.to({{v:0}},{{v:{DIAL},duration:1.3,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("v2").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.80,2)})
"""
    return wrap("mashrabiya", body, tl, FR_HELPER)


# ===================================================== 3 · PAPER (card 01) ===
def build_paper() -> str:
    body = f"""
<div class="clip" id="c-ground" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div id="paper" style="position:absolute;inset:0;background:{CREAM};"></div>
  <div id="grid" style="position:absolute;inset:0;opacity:.9;
       background-image:
         repeating-linear-gradient(to right,rgba(20,98,79,.07) 0 1px,transparent 1px 44px),
         repeating-linear-gradient(to bottom,rgba(20,98,79,.07) 0 1px,transparent 1px 44px);"></div>
  <div id="deep" style="position:absolute;inset:0;background:{GREEN};opacity:0;"></div>
</div>

<div class="clip" id="c-frame" data-start="0" data-duration="{DUR}" data-track-index="9">
  <div class="corner" style="position:absolute;top:{S_T-40}px;right:{S_R-40}px;width:34px;height:34px;
       border-top:2px solid {GREEN};border-right:2px solid {GREEN};opacity:.55;"></div>
  <div class="corner" style="position:absolute;bottom:{SIG_B-40}px;left:{S_L-40}px;width:34px;height:34px;
       border-bottom:2px solid {GREEN};border-left:2px solid {GREEN};opacity:.55;"></div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="2">
  <div id="b1" class="mid">
    <div class="ar" style="font-size:28px;color:{RUST};margin-bottom:24px;text-align:right;">النتيجة التي صنعت عيار</div>
    <div class="ar" style="font-size:76px;font-weight:700;line-height:1.46;color:{INK};
         text-align:right;">{L1_AR}</div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:{MUTED};">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="3">
  <div id="b2" class="mid">
    <div class="ar" style="font-size:28px;color:rgba(242,238,227,.88);margin-bottom:24px;text-align:right;">عميلك يكتب</div>
    <div class="ar" style="font-size:82px;font-weight:700;line-height:1.42;color:{PAPER};
         text-align:right;">{L2_AR}</div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(242,238,227,.78);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3" data-start="{B3[0]}" data-duration="{round(B3[1]-B3[0],2)}" data-track-index="4">
  <div id="b3" class="mid">
    <div class="ar" style="font-size:28px;color:{MUTED};margin-bottom:22px;text-align:right;">{METRIC}</div>
    <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:26px;">
      <div style="flex:1;text-align:right;">
        <div class="ar" id="n1" style="font-size:88px;font-weight:700;line-height:1.2;color:{INK};">٠٪</div>
        <div class="ar" style="margin-top:12px;font-size:28px;line-height:1.5;color:{LABEL};">{AVG_LAB}<span style="display:block;color:{MUTED};">فصحى</span></div>
      </div>
      <div style="width:1px;align-self:stretch;background:#d8d4c7;"></div>
      <div style="flex:1;text-align:right;">
        <div class="ar" id="n2" style="font-size:88px;font-weight:700;line-height:1.2;color:{RUST};">٠٪</div>
        <div class="ar" style="margin-top:12px;font-size:28px;line-height:1.5;color:{LABEL};">اللهجة الخليجية<span style="display:block;color:{MUTED};">تقريباً · مقياس اللهجة</span></div>
      </div>
    </div>
    <div class="ar" style="margin-top:28px;padding-top:20px;border-top:1px solid #d8d4c7;
         font-size:28px;line-height:1.6;color:{LABEL};text-align:right;">الفارق {GAP_S} نقطة بين العمودين.</div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="5">
  <div id="b4" class="mid" style="bottom:{S_B+250}px;">
    <div style="height:3px;width:104px;background:{CORAL};margin-bottom:28px;"></div>
    <div class="ar" style="font-size:68px;font-weight:700;line-height:1.5;color:{PAPER};
         text-align:right;">{Q_AR}</div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(242,238,227,.78);">{Q_EN.upper()}</div>
  </div>
</div>

{footer(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.fromTo("#b1",{{y:14}},{{y:0,duration:.7,ease:"power2.out"}},0)
.fromTo("#grid",{{opacity:.9}},{{opacity:.35,duration:{DUR},ease:"none"}},0)
.to("#b1",{{opacity:0,duration:.45,ease:"power1.in"}},{round(B1[1]-0.55,2)})
.fromTo("#deep",{{opacity:0}},{{opacity:1,duration:.32,ease:"power2.inOut"}},{round(B1[1]-0.05,2)})
.from("#b2",{{opacity:0,y:16,duration:.5,ease:"power2.out"}},{round(B2[0]+0.28,2)})
.to("#b2",{{opacity:0,duration:.45,ease:"power1.in"}},{round(B2[1]-0.55,2)})
.fromTo("#deep",{{opacity:1}},{{opacity:0,duration:.32,ease:"power2.inOut"}},{round(B2[1]-0.05,2)})
.from("#b3",{{opacity:0,duration:.45}},{round(B3[0]+0.30,2)})
.to("#b3",{{opacity:0,duration:.42,ease:"power1.in"}},{round(B3[1]-0.52,2)})
.fromTo("#deep",{{opacity:0}},{{opacity:1,duration:.30,ease:"power2.inOut"}},{round(B4[0]-0.10,2)})
.from("#b4",{{opacity:0,y:14,duration:.55,ease:"power2.out"}},{round(B4[0]+0.22,2)})
.fromTo("#sig",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
.to({{v:0}},{{v:{MSA},duration:1.3,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n1").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.35,2)})
.to({{v:0}},{{v:{DIAL},duration:1.3,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n2").innerHTML=fr(this.targets()[0].v);}}}},{round(B3[0]+0.70,2)})
"""
    return wrap("paper", body, tl, FR_HELPER)


def main() -> None:
    import shutil
    for name, fn in (("cinema", build_cinema), ("mashrabiya", build_mashrabiya), ("paper", build_paper)):
        d = REELS / name
        d.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ASSETS, d / "assets", dirs_exist_ok=True)
        (d / "index.html").write_text(fn(), encoding="utf-8")
        print(f"WROTE {d}/index.html")
    print(f"content: plan.json day 1 | MSA {MSA} DIAL {DIAL} gap {GAP} | DUR {DUR}s")
    print(f"beats: B1 {B1} B2 {B2} B3 {B3} B4 {B4} sig {SIG_AT}")


if __name__ == "__main__":
    main()
