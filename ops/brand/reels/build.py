#!/usr/bin/env python3
"""Ayar Day-1 reels — three completely different directions, one content.

Content of record : data/social/plan.json day 1 (the 30-day calendar)
Figures           : data/tools.json  (falcon-h1-arabic MSA vs Gulf dialect)
Voice timings     : vo/timeline.json (real edge-tts durations, not estimates)
Vertical spec     : safe band x 120..1248? no: x 120..780, y 288..1248; readable >= 28px

Directions
  reel/cinema      documentary film — a framed film still, grain, viewfinder, subtitles
  reel/instrument  measurement instrument — grid, ruler, self-drawing readout
  reel/kinetic     kinetic editorial — giant Arabic type, ground flips, hard cuts

Usage: python3 build.py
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
ROOT = HERE.parents[2]                      # /home/euphoria/ayar
AP = "assets/"                              # each reel project carries its own copy

sys.path.insert(0, str(ROOT / "ops/brand/social"))
from brand_lock import _logo  # noqa: E402

W, H = 1080, 1920
# safe band on 1080x1920 (TikTok / Reels / Shorts clear area), tightened clear of
# the right action rail at every height: x 120..780, y 288..1248
S_L, S_R, S_T, S_B = 120, 300, 288, 672

# ---------------------------------------------------------------- content ----
PLAN = json.loads((ROOT / "data/social/plan.json").read_text(encoding="utf-8"))
DAY1 = next(d for d in PLAN["days"] if d["day"] == 1)
L1_AR, L2_AR = DAY1["headline"].split("\n")
SUB_AR, Q_AR = DAY1["sub"], DAY1["question"]

TOOLS = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))["tools"]
FALCON = next(t for t in TOOLS if t["slug"] == "falcon-h1-arabic")
MSA, DIAL = float(FALCON["scores"]["msa"]), float(FALCON["scores"]["gulf_dialect"])
GAP = round(MSA - DIAL, 1)
TESTED = FALCON["tested_on"]

L1_EN = "The board scores MSA."
L2_EN = "Your customer writes in dialect."
SUB_EN = "Best overall average. In dialect, close to a guess."
Q_EN = "Which dialect do your customer messages use?"

AR_D = "٠١٢٣٤٥٦٧٨٩"


def arn(v: float) -> str:
    s = f"{v:.1f}"
    return "".join(AR_D[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)


MSA_AR, DIAL_AR, GAP_AR = arn(MSA), arn(DIAL), arn(GAP)

# ---------------------------------------------------------------- timings ----
TL = json.loads((HERE / "vo/timeline.json").read_text(encoding="utf-8"))
SEG = {s["id"]: s for s in TL["segments"]}
DUR = round(TL["duration"] + 0.6, 2)
S1, S2, S3, S4 = SEG["s1"], SEG["s2"], SEG["s3"], SEG["s4"]
B1 = (0.00, round(S1["end"] + 0.22, 2))
B2 = (round(S2["start"] - 0.10, 2), round(S2["end"] + 0.28, 2))
B3 = (round(S3["start"] - 0.12, 2), round(S3["end"] + 0.20, 2))
B4 = (round(S4["start"] - 0.08, 2), round(DUR - 0.15, 2))
SIG_AT = round(DUR - 3.10, 2)
SIG_B = 716                                  # signature baseline, clear of every 9:16 UI


def b64(p: pathlib.Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def grain_plate() -> str:
    rnd = random.Random(20261203)
    im = Image.new("L", (256, 256))
    im.putdata([rnd.randint(96, 160) for _ in range(256 * 256)])
    p = ASSETS / "grain.png"
    im.save(p)
    return b64(p)


PHOTO, GRAIN = b64(ROOT / "ops/brand/social/img/agent.png"), grain_plate()

FONTS = f"""
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Regular.ttf');font-weight:400;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Medium.ttf');font-weight:500;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-SemiBold.ttf');font-weight:600;}}
@font-face{{font-family:'Noto Kufi Arabic';src:url('{AP}fonts/NotoKufiArabic-Bold.ttf');font-weight:700;}}
@font-face{{font-family:'Playfair Display';src:url('{AP}fonts/PlayfairDisplay-Black.ttf');font-weight:900;}}
@font-face{{font-family:'Questrial';src:url('{AP}fonts/Questrial-Regular.ttf');font-weight:400;}}
"""


def signature(dark: bool) -> str:
    """Brand band, 9:16 proportion of the 2000px lock, bottom of the safe band."""
    src_c = "rgba(244,241,232,.86)" if dark else "#55605a"
    src_b = "rgba(244,241,232,.99)" if dark else "#2c3833"
    url_c = "rgba(244,241,232,.80)" if dark else "#6c7772"
    return f"""
<div class="sig {'sg-dark' if dark else 'sg-light'}" id="sig">
  <div class="sig-mark">{_logo(dark)}</div>
  <div class="sig-src"><b>المصدر:</b> معيار عيار v0.1 · ١ ديسمبر ٢٠٢٦</div>
  <div class="sig-url">ayar-orpin.vercel.app</div>
</div>
<style>
  .sig {{ position:absolute; right:{S_R}px; left:{S_L}px; bottom:{SIG_B}px; z-index:40;
         display:flex; flex-direction:column; align-items:flex-start; gap:12px;
         direction:rtl; text-align:right; opacity:0; }}
  .sig .sig-mark {{ width:158px; line-height:0; }}
  .sig .sig-mark svg {{ width:100%; height:auto; display:block; }}
  .sig .sig-src {{ font-family:'Noto Kufi Arabic'; font-size:28px; line-height:1.42; color:{src_c}; }}
  .sig .sig-src b {{ font-weight:600; color:{src_b}; }}
  .sig .sig-url {{ align-self:flex-end; font-family:'Questrial'; direction:ltr; unicode-bidi:isolate;
         font-size:28px; letter-spacing:.06em; color:{url_c}; }}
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
  .band{position:absolute;left:${SL}px;right:${SR}px;}
  .mid{position:absolute;left:${SL}px;right:${SR}px;top:${ST}px;bottom:${SB}px;
       display:flex;flex-direction:column;justify-content:center;}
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


AFMT = ('function afmt(v){var s=(Math.round(v*10)/10).toFixed(1);'
        'var t="٠١٢٣٤٥٦٧٨٩";return s.replace(/[0-9]/g,function(c){return t[+c]}).replace(".","٫")+"٪";}')

# ============================================================ A · CINEMA =====
# A framed film still: the photograph sits in a 1080x860 window at the top (a 1.26:1
# crop of the 1024px source, so it is barely scaled), fading into a near-black field
# where the subtitle and the exhibit live. Nothing is set over the subject's face.
def build_cinema() -> str:
    body = f"""
<div class="clip" id="c-film" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div style="position:absolute;inset:0;background:#07100e;"></div>
  <div id="window" style="position:absolute;top:0;left:0;right:0;height:1248px;overflow:hidden;
       background:#07100e;">
    <img id="film-img" src="{PHOTO}" style="width:100%;height:100%;object-fit:cover;
         object-position:52% 22%;display:block;">
    <div id="grade-warm" style="position:absolute;inset:0;mix-blend-mode:multiply;opacity:.46;
         background:linear-gradient(200deg,#7a4a2a 0%,#3a2a20 45%,#101a17 100%);"></div>
    <div id="grade-cool" style="position:absolute;inset:0;mix-blend-mode:multiply;opacity:0;
         background:linear-gradient(200deg,#1d3a38 0%,#12241f 55%,#08120f 100%);"></div>
    <div data-layout-allow-occlusion style="position:absolute;inset:0;
         background:radial-gradient(80% 70% at 52% 34%,rgba(0,0,0,0) 38%,rgba(0,0,0,.52) 100%);"></div>
    <div data-layout-allow-occlusion style="position:absolute;left:0;right:0;bottom:0;height:660px;
         background:linear-gradient(to bottom,rgba(7,16,14,0) 0%,rgba(7,16,14,.55) 45%,#07100e 100%);"></div>
  </div>
  <div id="dim" style="position:absolute;inset:0;background:#07100e;opacity:0;"></div>
</div>

<div class="clip" id="c-grain" data-start="0" data-duration="{DUR}" data-track-index="8">
  <div id="grain" style="position:absolute;inset:-40px;background-image:url('{GRAIN}');
       background-repeat:repeat;opacity:.13;mix-blend-mode:overlay;"></div>
</div>

<div class="clip" id="c-frame" data-start="0" data-duration="{DUR}" data-track-index="9">
  <div id="rec" data-layout-allow-safe-zone style="position:absolute;top:44px;right:{S_R}px;
       display:flex;align-items:center;gap:14px;font-family:'Questrial';font-size:28px;
       letter-spacing:.14em;color:rgba(248,245,236,.98);text-shadow:0 2px 14px rgba(0,0,0,.75);direction:ltr;">
    <span style="width:11px;height:11px;border-radius:50%;background:#c75a38;display:block;"></span>AYAR / FIELD
  </div>
  <div class="corner" style="position:absolute;top:32px;left:{S_L}px;width:30px;height:30px;
       border-top:2px solid rgba(232,131,106,.72);border-left:2px solid rgba(232,131,106,.72);"></div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="2">
  <div id="b1" class="band" style="top:756px;direction:rtl;">
    <div style="height:3px;width:88px;background:#c75a38;margin-bottom:22px;"></div>
    <div class="ar" style="font-size:60px;font-weight:600;line-height:1.46;color:#f6f3ea;">{L1_AR}</div>
    <div class="q" style="margin-top:16px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(244,241,232,.84);">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="3">
  <div id="b2" class="band" style="top:756px;direction:rtl;">
    <div style="height:3px;width:88px;background:#e8836a;margin-bottom:22px;"></div>
    <div class="ar" style="font-size:68px;font-weight:700;line-height:1.40;color:#f8f5ec;">{L2_AR}</div>
    <div class="q" style="margin-top:16px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(244,241,232,.86);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3" data-start="{B3[0]}" data-duration="{round(B3[1]-B3[0],2)}" data-track-index="4">
  <div id="b3" class="band" style="top:612px;">
    <div id="exhibit" style="background:rgba(6,16,13,.94);border:1px solid rgba(244,241,232,.26);
         padding:32px 34px 28px;direction:rtl;">
      <div style="display:flex;align-items:center;justify-content:space-between;
           border-bottom:1px solid rgba(244,241,232,.22);padding-bottom:14px;margin-bottom:20px;">
        <div class="q" style="font-size:28px;letter-spacing:.08em;color:#f2bfab;">من قياس عيار</div>
        <div class="q" style="font-size:28px;color:rgba(244,241,232,.82);direction:ltr;">{TESTED}</div>
      </div>
      <div style="display:flex;gap:28px;align-items:flex-start;">
        <div style="flex:1;">
          <div id="n1" class="ar" style="font-size:84px;font-weight:700;line-height:1.05;color:#f6f3ea;">٠٪</div>
          <div class="ar" style="margin-top:8px;font-size:28px;line-height:1.5;color:rgba(244,241,232,.90);">المتوسط العام<span style="display:block">فصحى</span></div>
        </div>
        <div style="width:1px;align-self:stretch;background:rgba(244,241,232,.22);"></div>
        <div style="flex:1;">
          <div id="n2" class="ar" style="font-size:84px;font-weight:700;line-height:1.05;color:#ef9a80;">٠٪</div>
          <div class="ar" style="margin-top:8px;font-size:28px;line-height:1.5;color:rgba(244,241,232,.90);">اللهجة الخليجية<span style="display:block">مقياس اللهجة</span></div>
        </div>
      </div>
      <div class="ar" style="margin-top:18px;padding-top:16px;border-top:1px solid rgba(244,241,232,.22);
           font-size:28px;line-height:1.6;color:rgba(244,241,232,.94);">{SUB_AR}</div>
    </div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="5">
  <div id="b4" class="mid" style="top:{S_T+120}px;bottom:{S_B+250}px;direction:rtl;">
    <div style="height:3px;width:112px;background:#c75a38;margin:0 auto 32px;"></div>
    <div class="ar" style="font-size:72px;font-weight:700;line-height:1.46;color:#f8f5ec;
         text-align:center;">{Q_AR}</div>
    <div class="q" style="margin-top:22px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:center;color:rgba(244,241,232,.84);">{Q_EN.upper()}</div>
  </div>
</div>

<audio id="vo" src="assets/vo.wav" data-start="0"></audio>
<audio id="bed" src="assets/bed.wav" data-start="0"></audio>

{signature(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.fromTo("#film-img",{{scale:1.04}},{{scale:1.11,duration:{DUR},ease:"none"}},0)
.to("#grade-warm",{{opacity:.20,duration:2.2,ease:"sine.inOut"}},{B2[0]})
.to("#grade-cool",{{opacity:.42,duration:2.6,ease:"sine.inOut"}},{B2[0]})
.fromTo("#b1",{{y:14}},{{y:0,duration:.7,ease:"power2.out"}},0)
.to("#b1",{{opacity:0,y:-12,duration:.42,ease:"power2.in"}},{round(B1[1]-0.46,2)})
.from("#b2",{{opacity:0,y:20,duration:.58,ease:"power2.out"}},{round(B2[0]+0.04,2)})
.to("#b2",{{opacity:0,duration:.38,ease:"power1.in"}},{round(B2[1]-0.42,2)})
.from("#exhibit",{{opacity:0,y:34,duration:.68,ease:"power3.out"}},{round(B3[0]+0.04,2)})
.to("#b3",{{opacity:0,duration:.42}},{round(B3[1]-0.42,2)})
.to("#dim",{{opacity:.74,duration:.9,ease:"power2.inOut"}},{round(B4[0]-0.15,2)})
.from("#b4",{{opacity:0,y:18,duration:.68,ease:"power2.out"}},{round(B4[0]+0.12,2)})
.fromTo("#sig",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
.from("#rec, .corner",{{opacity:0,duration:.6,ease:"none"}},0.1)
.to({{v:0}},{{v:{MSA},duration:1.7,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n1").textContent=afmt(this.targets()[0].v);}}}},{round(B3[0]+0.40,2)})
.to({{v:0}},{{v:{DIAL},duration:1.7,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("n2").textContent=afmt(this.targets()[0].v);}}}},{round(B3[0]+0.80,2)})
.to("#grain",{{backgroundPosition:"140px 90px",duration:{DUR},ease:"steps(260)"}},0)
"""
    return wrap("cinema", body, tl, AFMT)


# ========================================================= B · INSTRUMENT ====
def build_instrument() -> str:
    body = f"""
<div class="clip" id="c-bg" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div style="position:absolute;inset:0;background:#0b2e26;"></div>
  <div id="grid" style="position:absolute;inset:0;opacity:.85;
       background-image:
         repeating-linear-gradient(to right,rgba(244,241,232,.06) 0 1px,transparent 1px 48px),
         repeating-linear-gradient(to bottom,rgba(244,241,232,.06) 0 1px,transparent 1px 48px);"></div>
  <div id="grid5" style="position:absolute;inset:0;opacity:.9;
       background-image:
         repeating-linear-gradient(to right,rgba(244,241,232,.11) 0 1px,transparent 1px 240px),
         repeating-linear-gradient(to bottom,rgba(244,241,232,.11) 0 1px,transparent 1px 240px);"></div>
  <div id="ruler" style="position:absolute;top:0;right:0;width:64px;height:100%;
       background:repeating-linear-gradient(to bottom,rgba(244,241,232,.32) 0 1px,transparent 1px 24px);"></div>
  <div style="position:absolute;top:0;right:63px;width:1px;height:100%;background:rgba(244,241,232,.20);"></div>
  <div id="beatbar" data-layout-allow-safe-zone style="position:absolute;top:0;right:0;
       height:4px;width:0%;background:#eb8f74;"></div>
  <div class="clip" id="c-scan" data-start="0" data-duration="{DUR}" data-track-index="1">
    <div id="scanline" style="position:absolute;left:0;right:0;height:2px;
         background:linear-gradient(to left,rgba(232,131,106,0),rgba(232,131,106,.9),rgba(232,131,106,0));"></div>
  </div>
</div>

<div class="clip" id="c-head" data-start="0" data-duration="{DUR}" data-track-index="2">
  <div id="head" class="band" style="top:{S_T+44}px;display:flex;flex-direction:column;
       align-items:flex-end;gap:24px;">
    <div class="ar" style="font-size:36px;line-height:1.55;font-weight:600;color:#f4f1e8;">عيار</div>
    <div class="q" style="font-size:28px;line-height:1.55;letter-spacing:.08em;
         color:rgba(244,241,232,.86);direction:ltr;text-align:right;">MEASURE v0.1 · {TESTED}</div>
  </div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="3">
  <div id="b1" class="mid" style="direction:rtl;top:{S_T+170}px;">
    <div class="q" style="font-size:28px;letter-spacing:.14em;color:#ef9a80;margin-bottom:20px;">01 / CLAIM</div>
    <div class="ar" style="font-size:76px;font-weight:700;line-height:1.40;color:#f4f1e8;">{L1_AR}</div>
    <div class="q" style="margin-top:18px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(244,241,232,.80);">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="4">
  <div id="b2" class="mid" style="direction:rtl;top:{S_T+170}px;">
    <div class="q" style="font-size:28px;letter-spacing:.14em;color:#ef9a80;margin-bottom:20px;">02 / REALITY</div>
    <div class="ar" style="font-size:82px;font-weight:700;line-height:1.36;color:#f4f1e8;">{L2_AR}</div>
    <div class="q" style="margin-top:18px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(244,241,232,.80);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3" data-start="{B3[0]}" data-duration="{round(B3[1]-B3[0],2)}" data-track-index="5">
  <div id="b3" class="mid" style="top:{S_T+150}px;bottom:{S_B+120}px;">
    <div style="direction:rtl;margin-bottom:32px;">
      <div class="q" style="font-size:28px;letter-spacing:.14em;color:#ef9a80;margin-bottom:10px;">03 / READOUT</div>
      <div class="ar" style="font-size:38px;font-weight:600;line-height:1.5;color:#f4f1e8;">نفس النموذج، عمودان مختلفان</div>
    </div>

    <div style="direction:rtl;margin-bottom:32px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">
        <div class="ar" style="font-size:30px;font-weight:600;color:#f4f1e8;">المتوسط العام · فصحى</div>
        <div id="v1" class="q" style="font-size:42px;color:#f4f1e8;direction:ltr;">0.0%</div>
      </div>
      <div style="position:relative;height:24px;background:rgba(244,241,232,.14);overflow:hidden;">
        <div id="bar1" style="position:absolute;top:0;right:0;height:100%;width:0%;
             background:linear-gradient(to left,#f4f1e8,rgba(244,241,232,.72));"></div>
      </div>
    </div>

    <div style="direction:rtl;margin-bottom:18px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">
        <div class="ar" style="font-size:30px;font-weight:600;color:#f4f1e8;">اللهجة الخليجية</div>
        <div id="v2" class="q" style="font-size:42px;color:#ef9a80;direction:ltr;">0.0%</div>
      </div>
      <div style="position:relative;height:24px;background:rgba(244,241,232,.14);overflow:hidden;">
        <div id="bar2" style="position:absolute;top:0;right:0;height:100%;width:0%;
             background:linear-gradient(to left,#c75a38,#ef9a80);"></div>
      </div>
    </div>

    <div style="position:relative;height:62px;direction:rtl;">
      <div id="gapbar" style="position:absolute;top:0;right:0;height:1px;
           background:rgba(239,154,128,.62);width:0%;"></div>
      <div id="gaptxt" class="ar" style="position:absolute;top:12px;right:0;font-size:28px;color:#ef9a80;">الفارق −{GAP_AR} نقطة</div>
    </div>

    <div style="position:relative;height:40px;border-top:1px solid rgba(244,241,232,.28);">
      <div class="q" style="position:absolute;top:8px;right:0;font-size:28px;color:rgba(244,241,232,.74);direction:ltr;">0</div>
      <div class="q" style="position:absolute;top:8px;right:50%;margin-right:-12px;font-size:28px;color:rgba(244,241,232,.74);direction:ltr;">50</div>
      <div class="q" style="position:absolute;top:8px;left:0;font-size:28px;color:rgba(244,241,232,.74);direction:ltr;">100</div>
    </div>

    <div class="ar" style="margin-top:24px;font-size:28px;line-height:1.66;color:rgba(244,241,232,.94);direction:rtl;">{SUB_AR}</div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="6">
  <div id="b4" class="mid" style="direction:rtl;bottom:{S_B+250}px;">
    <div class="q" style="font-size:28px;letter-spacing:.14em;color:#ef9a80;margin-bottom:24px;
         text-align:center;direction:ltr;">04 / OVER TO YOU</div>
    <div class="ar" style="font-size:74px;font-weight:700;line-height:1.46;color:#f4f1e8;text-align:center;">{Q_AR}</div>
    <div class="q" style="margin-top:22px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:center;color:rgba(244,241,232,.80);">{Q_EN.upper()}</div>
  </div>
</div>

<audio id="vo" src="assets/vo.wav" data-start="0"></audio>
<audio id="bed" src="assets/bed.wav" data-start="0"></audio>

{signature(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.from("#grid",{{opacity:0,duration:.9}},0)
.from("#grid5",{{opacity:0,duration:1.1}},0.1)
.from("#ruler",{{opacity:0,duration:.9}},0.2)
.from("#head",{{opacity:0,y:-14,duration:.7,ease:"power2.out"}},0.12)
.fromTo("#scanline",{{top:"-4%"}},{{top:"104%",duration:{DUR},ease:"none"}},0)
.fromTo("#beatbar",{{width:"0%"}},{{width:"100%",duration:{DUR},ease:"none"}},0)
.from("#b1 .q",{{opacity:0,y:-10,duration:.45,ease:"power2.out"}},0.30)
.to("#b1",{{opacity:0,duration:.34}},{round(B1[1]-0.36,2)})
.from("#b2",{{opacity:0,y:20,duration:.55,ease:"power2.out"}},{round(B2[0]+0.04,2)})
.to("#b2",{{opacity:0,duration:.34}},{round(B2[1]-0.36,2)})
.from("#b3",{{opacity:0,duration:.5}},{B3[0]})
.to("#b3",{{opacity:0,duration:.38}},{round(B3[1]-0.40,2)})
.fromTo("#bar1",{{width:"0%"}},{{width:"{MSA}%",duration:1.5,ease:"power2.out"}},{round(B3[0]+0.55,2)})
.fromTo("#bar2",{{width:"0%"}},{{width:"{DIAL}%",duration:1.5,ease:"power2.out"}},{round(B3[0]+0.95,2)})
.fromTo("#gapbar",{{width:"0%"}},{{width:"{GAP}%",duration:1.1,ease:"power2.out"}},{round(B3[0]+2.30,2)})
.to({{v:0}},{{v:{MSA},duration:1.5,ease:"power2.out",snap:{{v:0.1}},
  onUpdate:function(){{document.getElementById("v1").textContent=this.targets()[0].v.toFixed(1)+"%";}}}},{round(B3[0]+0.55,2)})
.to({{v:0}},{{v:{DIAL},duration:1.5,ease:"power2.out",snap:{{v:0.1}},
  onUpdate:function(){{document.getElementById("v2").textContent=this.targets()[0].v.toFixed(1)+"%";}}}},{round(B3[0]+0.95,2)})
.from("#gaptxt",{{opacity:0,duration:.5}},{round(B3[0]+2.20,2)})
.from("#b4",{{opacity:0,y:18,duration:.62,ease:"power2.out"}},{round(B4[0]+0.05,2)})
.fromTo("#sig",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
"""
    return wrap("instrument", body, tl)


# ============================================================ C · KINETIC ====
# Type is the subject. The ground flips paper -> green on the second line, the two
# figures arrive as hard cuts, then a seam splits the frame and the gap lands on it.
def build_kinetic() -> str:
    t3a = round(B3[0] + 0.05, 2)
    t_cut = round(B3[0] + 2.55, 2)
    t3c = round(B3[0] + 5.05, 2)
    body = f"""
<div class="clip" id="c-ground" data-start="0" data-duration="{DUR}" data-track-index="0">
  <div id="paper" style="position:absolute;inset:0;background:#f2eee3;"></div>
  <div id="green" style="position:absolute;inset:0;background:#0b2e26;opacity:0;"></div>
</div>

<div class="clip" id="c-b1" data-start="{B1[0]}" data-duration="{round(B1[1]-B1[0],2)}" data-track-index="2">
  <div id="b1" class="mid" style="direction:rtl;bottom:520px;">
    <div class="q" style="font-size:30px;letter-spacing:.20em;color:#78837d;margin-bottom:22px;">اللوحة</div>
    <div id="w1" class="ar" style="font-size:156px;font-weight:700;line-height:1.5;color:#0b2e26;">الفصحى</div>
    <div id="rule1" style="height:4px;background:#c75a38;width:0;margin-top:18px;"></div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:#5c6862;">{L1_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b2" data-start="{B2[0]}" data-duration="{round(B2[1]-B2[0],2)}" data-track-index="3">
  <div id="b2" class="mid" style="direction:rtl;bottom:520px;">
    <div class="q" style="font-size:30px;letter-spacing:.20em;color:rgba(244,241,232,.82);margin-bottom:22px;">عميلك يكتب</div>
    <div class="ar" id="w2" style="font-size:156px;font-weight:700;line-height:1.5;color:#f2eee3;">لهجته</div>
    <div id="rule2" style="height:4px;background:#e8836a;width:0;margin-top:18px;"></div>
    <div class="q" style="margin-top:20px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:right;color:rgba(244,241,232,.84);">{L2_EN.upper()}</div>
  </div>
</div>

<div class="clip" id="c-b3a" data-start="{t3a}" data-duration="{round(t_cut-t3a,2)}" data-track-index="4">
  <div id="b3a" class="mid" style="direction:rtl;">
    <div class="q" style="font-size:30px;letter-spacing:.16em;color:rgba(244,241,232,.84);">فصحى · المتوسط العام</div>
    <div id="k1" class="ar" style="margin-top:6px;font-size:210px;font-weight:700;line-height:1.4;color:#f2eee3;">٠٪</div>
  </div>
</div>

<div class="clip" id="c-b3b" data-start="{t_cut}" data-duration="{round(t3c-t_cut,2)}" data-track-index="5">
  <div id="b3b" class="mid" style="direction:rtl;">
    <div class="q" style="font-size:30px;letter-spacing:.16em;color:#78837d;">اللهجة الخليجية</div>
    <div id="k2" class="ar" style="margin-top:6px;font-size:210px;font-weight:700;line-height:1.4;color:#c75a38;">٠٪</div>
  </div>
</div>

<div class="clip" id="c-b3c" data-start="{t3c}" data-duration="{round(B3[1]-t3c,2)}" data-track-index="6">
  <div id="seam" style="position:absolute;top:0;left:52%;width:2px;height:100%;background:rgba(242,238,227,.42);"></div>
  <div id="b3c" class="mid" style="direction:rtl;">
    <div class="q" style="font-size:30px;letter-spacing:.16em;color:rgba(244,241,232,.82);margin-bottom:10px;">الفرق</div>
    <div class="ar" style="font-size:136px;font-weight:700;line-height:1.45;color:#e8836a;">−{GAP_AR}</div>
    <div class="ar" style="margin-top:14px;font-size:30px;line-height:1.55;color:rgba(244,241,232,.94);">نفس النموذج. عمودان مختلفان.</div>
  </div>
</div>

<div class="clip" id="c-b4" data-start="{B4[0]}" data-duration="{round(B4[1]-B4[0],2)}" data-track-index="7">
  <div id="b4" class="mid" style="direction:rtl;bottom:{S_B+250}px;">
    <div style="height:4px;width:112px;background:#c75a38;margin:0 auto 32px;"></div>
    <div class="ar" style="font-size:78px;font-weight:700;line-height:1.46;color:#f2eee3;text-align:center;">{Q_AR}</div>
    <div class="q" style="margin-top:22px;font-size:28px;letter-spacing:.10em;direction:ltr;
         text-align:center;color:rgba(244,241,232,.80);">{Q_EN.upper()}</div>
  </div>
</div>

<audio id="vo" src="assets/vo.wav" data-start="0"></audio>
<audio id="bed" src="assets/bed.wav" data-start="0"></audio>

{signature(True)}
"""
    tl = f"""gsap.timeline({{paused:true}})
.fromTo("#w1",{{y:16}},{{y:0,duration:1.0,ease:"power2.out"}},0)
.fromTo("#rule1",{{width:0}},{{width:"52%",duration:.55,ease:"power2.out"}},0.50)
.from("#b1 .q",{{opacity:0,duration:.45}},0.28)
.fromTo("#green",{{opacity:0}},{{opacity:1,duration:.34,ease:"power2.in"}},{B2[0]})
.fromTo("#w2",{{clipPath:"inset(100% 0% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.8,ease:"power4.out"}},{round(B2[0]+0.10,2)})
.fromTo("#rule2",{{width:0}},{{width:"52%",duration:.5,ease:"power2.out"}},{round(B2[0]+0.66,2)})
.from("#b2 .q",{{opacity:0,duration:.45}},{round(B2[0]+0.24,2)})
.from("#b3a",{{opacity:0,scale:.97,duration:.4,ease:"power3.out"}},{t3a})
.to({{v:0}},{{v:{MSA},duration:1.6,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("k1").textContent=afmt(this.targets()[0].v);}}}},{round(t3a+0.20,2)})
.to("#green",{{opacity:0,duration:0.01}},{t_cut})
.from("#b3b",{{opacity:0,scale:.97,duration:.38,ease:"power3.out"}},{t_cut})
.to({{v:0}},{{v:{DIAL},duration:1.5,ease:"power2.out",snap:{{v:0.1}},
   onUpdate:function(){{document.getElementById("k2").textContent=afmt(this.targets()[0].v);}}}},{round(t_cut+0.18,2)})
.to("#green",{{opacity:1,duration:.28,ease:"power2.inOut"}},{round(t3c-0.28,2)})
.from("#seam",{{scaleY:0,transformOrigin:"top center",duration:.45,ease:"power2.out"}},{t3c})
.from("#b3c",{{opacity:0,y:20,duration:.55,ease:"power2.out"}},{round(t3c+0.18,2)})
.from("#b4",{{opacity:0,y:20,duration:.62,ease:"power2.out"}},{round(B4[0]+0.08,2)})
.fromTo("#sig",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.55,ease:"power2.out"}},{SIG_AT})
"""
    return wrap("kinetic", body, tl, AFMT)


def main() -> None:
    import shutil
    for name, fn in (("cinema", build_cinema), ("instrument", build_instrument), ("kinetic", build_kinetic)):
        d = REELS / name
        d.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ASSETS, d / "assets", dirs_exist_ok=True)
        html = fn()
        (d / "index.html").write_text(html, encoding="utf-8")
        print(f"WROTE {d}/index.html {len(html)//1024}KB")
    print(f"content: plan.json day 1 | MSA {MSA} DIAL {DIAL} gap {GAP} | dur {DUR}s")
    print(f"beats: B1 {B1} B2 {B2} B3 {B3} B4 {B4} sig {SIG_AT}")


if __name__ == "__main__":
    main()
