import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8792"
ROUTES = ["/", "/ar/tools/", "/en/", "/tools/", "/benchmark/", "/ar/benchmark/", "/sponsor/", "/ar/sponsor/"]
WIDTHS = [390, 768, 900, 1440, 1920]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad = []
        for w in WIDTHS:
            ctx = await b.new_context(viewport={"width": w, "height": 900})
            pg = await ctx.new_page()
            for r in ROUTES:
                await pg.goto(BASE + r, wait_until="domcontentloaded")
                await pg.wait_for_selector("img.brand-logo", state="attached", timeout=10000)
                await pg.wait_for_timeout(150)
                d = await pg.evaluate("""() => {
                  const img=document.querySelector('img.brand-logo');
                  const a=img.getBoundingClientRect();
                  const wr=document.querySelector('header.site .wrap').getBoundingClientRect();
                  const nav=document.querySelector('nav.main').getBoundingClientRect();
                  const sr=document.querySelector('.nav-search').getBoundingClientRect();
                  return {dir:document.documentElement.dir,
                          logo:[Math.round(a.left),Math.round(a.right),Math.round(a.width),Math.round(a.height)],
                          wrap:[Math.round(wr.left),Math.round(wr.right)],
                          nav:[Math.round(nav.left),Math.round(nav.right),Math.round(nav.top)],
                          search:[Math.round(sr.left),Math.round(sr.right),Math.round(sr.top)],
                          sameRow: Math.abs(nav.top-a.top) < 40};
                }""")
                gap_right = d["wrap"][1] - d["logo"][1]
                at_right = gap_right < 40
                if not at_right:
                    bad.append((w, r, d))
                if w >= 1440:
                    print(w, r, d["dir"], "logo right-edge gap", gap_right, "| nav", d["nav"], "| search", d["search"])
            await ctx.close()
        print("checked", len(WIDTHS)*len(ROUTES), "defects:", len(bad))
        for x in bad[:10]:
            print("  ", x)
        await b.close()

asyncio.run(main())
