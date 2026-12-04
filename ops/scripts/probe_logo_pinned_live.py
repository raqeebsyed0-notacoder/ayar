import asyncio, json
from playwright.async_api import async_playwright

BASE = "https://ayar-orpin.vercel.app"
ROUTES = ["/", "/ar/tools/", "/en/", "/tools/", "/benchmark/", "/ar/benchmark/", "/sponsor/", "/ar/sponsor/"]
WIDTHS = [390, 768, 900, 1440, 1920]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad, n = [], 0
        for w in WIDTHS:
            ctx = await b.new_context(viewport={"width": w, "height": 900})
            pg = await ctx.new_page()
            for r in ROUTES:
                await pg.goto(BASE + r, wait_until="domcontentloaded")
                try:
                    await pg.wait_for_selector("img.brand-logo", state="attached", timeout=12000)
                except Exception:
                    bad.append((w, r, "no logo")); continue
                await pg.wait_for_timeout(120)
                d = await pg.evaluate("""() => {
                  const img=document.querySelector('img.brand-logo');
                  const a=img.getBoundingClientRect();
                  const wr=document.querySelector('header.site .wrap').getBoundingClientRect();
                  return {dir:document.documentElement.dir, gap: Math.round(wr.right-a.right), w:Math.round(a.width), h:Math.round(a.height)};
                }""")
                n += 1
                if d["gap"] > 40:
                    bad.append((w, r, d))
                if w in (1440, 390):
                    print(w, r, d)
            await ctx.close()
        print("checks", n, "defects", len(bad))
        for x in bad[:10]: print("  ", x)
        # visual proof
        for name, url, w in [("en-1440","/en/",1440), ("ar-1440","/ar/",1440), ("en-390","/en/",390), ("ar-390","/ar/",390)]:
            ctx = await b.new_context(viewport={"width": w, "height": 900})
            pg = await ctx.new_page()
            await pg.goto(BASE + url, wait_until="networkidle")
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"/home/euphoria/ayar/ops/state/pinned-{name}.png",
                                clip={"x":0,"y":0,"width":w,"height":92})
            await ctx.close()
        await b.close()

asyncio.run(main())
