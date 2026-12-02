#!/usr/bin/env python3
"""Broad, visible-only contrast + heading scan for one page at one width."""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "https://marqab-orpin.vercel.app"

JS = r"""
() => {
  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1};
  };
  const over = (f,b) => ({r:f.r*f.a+b.r*(1-f.a), g:f.g*f.a+b.g*(1-f.a), b:f.b*f.a+b.b*(1-f.a), a:1});
  const lum = c => { const q=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};
    return 0.2126*q(c.r)+0.7152*q(c.g)+0.0722*q(c.b); };
  const hex = c => '#'+[c.r,c.g,c.b].map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
  const effBg = el => {
    let bg={r:255,g:255,b:255,a:1}, stack=[], n=el;
    while(n && n!==document.documentElement){ const c=parse(getComputedStyle(n).backgroundColor); if(c&&c.a>0) stack.push(c); n=n.parentElement; }
    const h=parse(getComputedStyle(document.documentElement).backgroundColor); if(h&&h.a>0) stack.push(h);
    for(let i=stack.length-1;i>=0;i--) bg=over(stack[i],bg);
    return bg;
  };
  const visible = el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.opacity === '0') return false;
    return true;
  };
  const rows = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const t = (node.nodeValue || '').trim();
    if (t.length < 8) continue;
    const el = node.parentElement;
    if (!el || !visible(el)) continue;
    if (el.closest('[aria-hidden="true"], script, style, noscript')) continue;
    const cs = getComputedStyle(el);
    const fg = parse(cs.color); if (!fg) continue;
    const bg = effBg(el);
    const f = over(fg,bg);
    const L1=lum(f), L2=lum(bg), hi=Math.max(L1,L2), lo=Math.min(L1,L2);
    const cr = Math.round(((hi+0.05)/(lo+0.05))*100)/100;
    rows.push({tag:el.tagName, cls:(el.className||'').toString().slice(0,32), fs:parseFloat(cs.fontSize),
               fg:hex(fg), bg:hex(bg), ratio:cr, text:t.slice(0,44)});
  }
  const headings = [];
  document.querySelectorAll('h1,h2,h3,h4,h5,h6').forEach(h=>{
    if(!visible(h) || !(h.innerText||'').trim()) return;
    headings.push(h.tagName + ' ' + h.innerText.trim().slice(0,44));
  });
    rows.sort((a, b) => a.ratio - b.ratio)
    const dark = rows.filter(r => {
      const h = r.bg.replace('#', '');
      const q = v => { v = parseInt(v, 16) / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) };
      return 0.2126 * q(h.slice(0, 2)) + 0.7152 * q(h.slice(2, 4)) + 0.0722 * q(h.slice(4, 6)) < 0.15;
    })
    return {width: innerWidth, worst: rows.slice(0,12), fails: rows.filter(r=>r.ratio<4.5).length,
            total: rows.length, headings, overflow: document.documentElement.scrollWidth - innerWidth,
            darkRuns: dark.slice(0, 10)};
}
"""

path = sys.argv[1] if len(sys.argv) > 1 else "/"
for w in (int(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["390", "768", "1440"])):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": w, "height": 900})
        pg.goto(BASE + path, wait_until="networkidle")
        assert pg.evaluate("innerWidth") == w
        d = pg.evaluate(JS)
        b.close()
    print(f"\n== {path} @ {w}: overflow {d['overflow']}  text runs {d['total']}  below 4.5: {d['fails']}")
    for r in d["worst"][:6]:
        print(f"   {r['ratio']:>5} {r['fg']} on {r['bg']} {r['fs']:>5}px {r['tag']}.{r['cls']} :: {r['text']}")
    print("   headings:", " | ".join(d["headings"][:8]))
    if d.get("darkRuns"):
        print("   DARK-BG runs (muted token risk):")
        for r in d["darkRuns"][:6]:
            print(f"     {r['ratio']:>5} {r['fg']} on {r['bg']} {r['fs']:>5}px {r['tag']}.{r['cls']} :: {r['text']}")
