#!/usr/bin/env python3
"""Measure the header logo at mobile width to find why it renders tiny."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9333")
    ctx = b.contexts[0]
    page = ctx.new_page()
    page.set_viewport_size({"width": 390, "height": 844})
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.clearBrowserCache")
    for url in ("https://ayar-orpin.vercel.app/en/", "https://ayar-orpin.vercel.app/ar/"):
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(900)
        info = page.evaluate("""(() => {
          const img = document.querySelector('.brand-logo');
          const brand = document.querySelector('.brand');
          const wrap = document.querySelector('header.site .wrap');
          const r = img.getBoundingClientRect();
          const cs = getComputedStyle(img);
          const pr = img.parentElement.getBoundingClientRect();
          return {
            imgW: Math.round(r.width), imgH: Math.round(r.height),
            natural: [img.naturalWidth, img.naturalHeight],
            css: {h: cs.height, w: cs.width, maxW: cs.maxWidth, objectFit: cs.objectFit},
            pictureW: Math.round(pr.width), pictureH: Math.round(pr.height),
            brandW: Math.round(brand.getBoundingClientRect().width),
            brandH: Math.round(brand.getBoundingClientRect().height),
            wrapW: Math.round(wrap.getBoundingClientRect().width),
            brandLeft: Math.round(brand.getBoundingClientRect().left),
            brandRight: Math.round(brand.getBoundingClientRect().right),
          };
        })()""")
        print(url.split('app')[1], info)
    page.close()
