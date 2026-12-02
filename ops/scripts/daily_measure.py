#!/usr/bin/env python3
"""Daily improvement pass measurement: one page, both locales, three widths.

Playwright viewports are used (CDP device emulation is ignored in this environment);
every width asserts window.innerWidth equals the requested value.

Collects: computed section/component padding, body-text font size and contrast
(alpha-composited against ancestors), document scrollWidth vs innerWidth, the
first paint h1, heading hierarchy, and any element whose right edge exceeds its
containing block.
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "https://marqab-orpin.vercel.app"
WIDTHS = [390, 768, 1440]

JS = r"""
() => {
  const vw = window.innerWidth;
  const de = document.documentElement;

  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1};
  };
  const over = (fg, bg) => ({
    r: fg.r * fg.a + bg.r * (1 - fg.a),
    g: fg.g * fg.a + bg.g * (1 - fg.a),
    b: fg.b * fg.a + bg.b * (1 - fg.a),
    a: 1
  });
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const effBg = (el) => {
    let bg = {r: 255, g: 255, b: 255, a: 1};
    const stack = [];
    let n = el;
    while (n && n !== document.documentElement) {
      const c = parse(getComputedStyle(n).backgroundColor);
      if (c && c.a > 0) stack.push(c);
      n = n.parentElement;
    }
    const htmlBg = parse(getComputedStyle(document.documentElement).backgroundColor);
    if (htmlBg && htmlBg.a > 0) stack.push(htmlBg);
    for (let i = stack.length - 1; i >= 0; i--) bg = over(stack[i], bg);
    return bg;
  };
  const ratio = (el) => {
    const cs = getComputedStyle(el);
    const fg = parse(cs.color);
    if (!fg) return null;
    const f = over(fg, effBg(el));
    const b = effBg(el);
    const L1 = lum(f), L2 = lum(b);
    const hi = Math.max(L1, L2), lo = Math.min(L1, L2);
    return Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100;
  };

  const out = {
    url: location.pathname,
    innerWidth: vw,
    scrollWidth: de.scrollWidth,
    overflow: de.scrollWidth - vw,
    dir: de.getAttribute('dir'),
    h1: null,
    headings: [],
    bodyText: [],
    sections: [],
    offenders: [],
    contrastFails: []
  };

  const h1 = document.querySelector('h1');
  if (h1) {
    const r = h1.getBoundingClientRect();
    out.h1 = {text: h1.innerText.trim().slice(0, 80), fs: parseFloat(getComputedStyle(h1).fontSize),
              top: Math.round(r.top), visible: r.height > 0 && r.width > 0};
  }
  document.querySelectorAll('h1,h2,h3,h4,h5,h6').forEach(h => {
    if (!(h.innerText || '').trim()) return;
    out.headings.push(h.tagName + ':' + h.innerText.trim().slice(0, 40));
  });

  document.querySelectorAll('section, .gap-band, .prompt-band, .subscribe-band, .ticker, .lab-callout, .stat-strip, .wrap, .hero, .band').forEach(el => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (r.height === 0) return;
    out.sections.push({
      tag: el.tagName, cls: (el.className || '').toString().slice(0, 40),
      padTop: cs.paddingTop, padBottom: cs.paddingBottom,
      padL: cs.paddingLeft, padR: cs.paddingRight,
      h: Math.round(r.height), w: Math.round(r.width),
      bg: cs.backgroundColor
    });
  });

  // body-text samples: prose paragraphs and the main card copy
  document.querySelectorAll('p, li, .answer, .card p, .row-sub, .meta, .small, .eyebrow').forEach(el => {
    const t = (el.innerText || '').trim();
    if (t.length < 12) return;
    const r = el.getBoundingClientRect();
    if (r.height === 0) return;
    const cs = getComputedStyle(el);
    const cr = ratio(el);
    const row = {tag: el.tagName, cls: (el.className || '').toString().slice(0, 30),
                 fs: parseFloat(cs.fontSize), color: cs.color, ratio: cr,
                 text: t.slice(0, 40)};
    out.bodyText.push(row);
    if (cr !== null && cr < 4.5) out.contrastFails.push(row);
  });

  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || cs.position === 'fixed') return;
    if (cs.overflowX === 'hidden' || cs.overflowX === 'clip') return;
    let p = el.parentElement;
    while (p) {
      const pcs = getComputedStyle(p);
      if (pcs.overflowX === 'auto' || pcs.overflowX === 'scroll') return;
      p = p.parentElement;
    }
    if (r.right > vw + 1) {
      out.offenders.push({tag: el.tagName, cls: (el.className || '').toString().slice(0, 40),
                          left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width)});
    }
  });

  return out;
}
"""


def measure(paths, widths=WIDTHS, tag="before"):
    results = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in paths:
            for w in widths:
                pg = b.new_page(viewport={"width": w, "height": 900})
                pg.goto(BASE + path, wait_until="networkidle")
                iw = pg.evaluate("innerWidth")
                assert iw == w, f"viewport ignored: asked {w}, got {iw}"
                data = pg.evaluate(JS)
                data["expectedWidth"] = w
                results.append(data)
                pg.close()
        b.close()
    return results


def summarise(results):
    for d in results:
        print(f"\n=== {d['url']} @ {d['expectedWidth']} (innerWidth {d['innerWidth']}, dir {d['dir']}) ===")
        print(f"scrollWidth {d['scrollWidth']}  overflow {d['overflow']}")
        if d["h1"]:
            print(f"h1 visible={d['h1']['visible']} fs={d['h1']['fs']} top={d['h1']['top']} :: {d['h1']['text']}")
        print("headings:", " | ".join(d["headings"][:10]))
        if d["overflow"] > 1 or d["offenders"]:
            print("OFFENDERS:", json.dumps(d["offenders"][:8], ensure_ascii=False))
        if d["contrastFails"]:
            print("CONTRAST < 4.5:", json.dumps(d["contrastFails"][:8], ensure_ascii=False))
        # component padding anomalies
        for s in d["sections"]:
            if s["padTop"] in ("72px",) or s["padBottom"] == "72px":
                print(f"  RHYTHM-PAD {s['tag']}.{s['cls']} pad={s['padTop']}/{s['padBottom']} h={s['h']} w={s['w']}")
        mins = sorted({bt["fs"] for bt in d["bodyText"]})
        print("body font sizes:", mins)


if __name__ == "__main__":
    paths = sys.argv[1:] or ["/", "/en/"]
    widths = [int(x) for x in (sys.argv[-1].split(",") if sys.argv[-1].count(",") else [])] or WIDTHS
    res = measure(paths)
    summarise(res)
    out = f"/home/euphoria/marqab/ops/state/daily_measure_{'-'.join(p.strip('/').replace('/', '_') or 'root' for p in paths)}.json"
    with open(out, "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print("\nwrote", out)
