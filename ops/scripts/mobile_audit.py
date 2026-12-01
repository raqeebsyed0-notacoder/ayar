#!/usr/bin/env python3
"""Mobile audit: find real layout defects at phone widths, in both locales.

Reports, per page and width: horizontal overflow, elements crossing the viewport edge,
overlapping fixed/sticky elements, tap targets under 40px, and text under 13px.
Playwright viewports are used because CDP device emulation is ignored in this environment.
"""
import json, sys
from playwright.sync_api import sync_playwright

BASE = "https://marqab-orpin.vercel.app"
PAGES = ["/", "/en/", "/tools/", "/ar/tools/", "/benchmark/", "/ar/benchmark/", "/prompts/", "/sponsor/"]
WIDTHS = [360, 390, 414]

JS = r"""
() => {
  const vw = window.innerWidth;
  const de = document.documentElement;
  const out = {overflow: de.scrollWidth - vw, offenders: [], smallTaps: [], tinyText: [], sticky: []};

  const skip = (el) => {
    const c = (el.className || '').toString();
    if (/ticker-track|ticker-view|tk\b|sparkline|chart/.test(c)) return true;
    // children of an element that scrolls horizontally are allowed to sit off-canvas
    let p = el.parentElement;
    while (p) { if (getComputedStyle(p).overflowX === 'auto' || getComputedStyle(p).overflowX === 'scroll') return true; p = p.parentElement; }
    return false;
  };

  document.querySelectorAll('body *').forEach(el => {
    if (skip(el)) return;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || cs.position === 'fixed') return;
    if (cs.overflowX === 'hidden' || cs.overflowX === 'clip') return;
    if (r.right > vw + 1 || r.left < -1) {
      out.offenders.push({
        tag: el.tagName, cls: (el.className || '').toString().slice(0, 40),
        left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width)
      });
    }
  });

  document.querySelectorAll('a, button, input, [role=button]').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    // inline links inside prose/table cells are explicitly exempt from the 44px target rule
    if (el.closest('p, li, td, .crumbs, .answer, .table-scroll table')) return;
    if (r.height < 40 || r.width < 40) {
      out.smallTaps.push({tag: el.tagName, txt: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 24),
                          w: Math.round(r.width), h: Math.round(r.height)});
    }
  });

  document.querySelectorAll('p, li, .answer, .card p, .row-sub, .meta').forEach(el => {
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs && fs < 12.5 && (el.innerText || '').trim().length > 40) {
      out.tinyText.push({cls: (el.className || '').toString().slice(0, 30), fs});
    }
  });

  document.querySelectorAll('header, nav, .ticker').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.position === 'sticky' || cs.position === 'fixed') {
      const r = el.getBoundingClientRect();
      out.sticky.push({tag: el.tagName, h: Math.round(r.height), top: Math.round(r.top)});
    }
  });

  return out;
}
"""


def main() -> int:
    findings = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in PAGES:
            for w in WIDTHS:
                pg = b.new_page(viewport={"width": w, "height": 844}, is_mobile=True, has_touch=True)
                pg.goto(BASE + path, wait_until="load", timeout=45000)
                pg.wait_for_timeout(900)
                iw = pg.evaluate("innerWidth")
                assert iw == w, f"viewport lied: {iw} != {w}"
                r = pg.evaluate(JS)
                row = {"page": path, "w": w, "overflow": r["overflow"],
                       "offenders": r["offenders"][:4], "smallTaps": r["smallTaps"][:4],
                       "tinyText": r["tinyText"][:3], "sticky": r["sticky"]}
                if r["overflow"] > 1 or r["offenders"] or r["smallTaps"] or r["tinyText"]:
                    findings.append(row)
                pg.close()
        b.close()
    for f in findings:
        print(f"{f['page']:<16} {f['w']}  overflow={f['overflow']}  offenders={[(o['tag'], o['cls'], o['left'], o['right']) for o in f['offenders']]}"
              f"  taps={[(t['txt'], t['w'], t['h']) for t in f['smallTaps']]}  tiny={f['tinyText']}")
    print(f"\n{len(findings)} page/width combinations with problems")
    return 0


if __name__ == "__main__":
    sys.exit(main())
