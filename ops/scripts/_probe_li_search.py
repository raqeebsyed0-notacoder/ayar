#!/usr/bin/env python3
"""Probe LinkedIn content search DOM structure."""
import json, sys, time
from playwright.sync_api import sync_playwright

q = sys.argv[1] if len(sys.argv) > 1 else "Arabic AI Saudi"
CDP = "http://127.0.0.1:9333"

pw = sync_playwright().start()
browser = pw.chromium.connect_over_cdp(CDP)
ctx = browser.contexts[0]
page = next((p for p in ctx.pages if "linkedin.com" in p.url), None)
if page is None:
    page = ctx.new_page()

url = ("https://www.linkedin.com/search/results/content/?keywords="
       + q.replace(" ", "%20"))
page.goto(url, wait_until="commit", timeout=60000)
time.sleep(8)
for _ in range(3):
    page.evaluate("() => window.scrollBy(0, 900)")
    time.sleep(2.5)

info = page.evaluate("""() => {
  const out = {url: location.href, title: document.title, cards: [], counts: {}};
  // count candidate containers
  const sels = ['div.feed-shared-update-v2', 'div[data-urn*="urn:li:activity"]',
                'div.scaffold-finite-scroll__content > div > div'];
  for (const s of sels) out.counts[s] = document.querySelectorAll(s).length;
  const nodes = document.querySelectorAll('div.feed-shared-update-v2, div[data-urn*="urn:li:activity"]');
  const seen = new Set();
  for (const n of nodes) {
    const urn = n.getAttribute('data-urn') || '';
    if (!urn || seen.has(urn)) continue;
    seen.add(urn);
    const t = (n.innerText || '').replace(/\\s+/g, ' ').trim();
    const a = n.querySelector('a[href*="/in/"], a[href*="/company/"]');
    out.cards.push({urn, author: a ? (a.innerText||'').trim().slice(0,60) : '', len: t.length, text: t.slice(0, 700)});
  }
  return out;
}""")
print(json.dumps(info, ensure_ascii=False, indent=2)[:6000])
browser.close(); pw.stop()
