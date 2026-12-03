import asyncio
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/tools/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1920,"height":1040})
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(800)
        for h in (30, 36, 40, 46, 52):
            await pg.add_style_tag(content=f"header.site .brand-logo{{height:{h}px !important}}")
            await pg.wait_for_timeout(250)
            box = await pg.evaluate("""() => {
              const img=document.querySelector('img.brand-logo'); const r=img.getBoundingClientRect();
              const w=document.querySelector('header.site .wrap').getBoundingClientRect();
              const nav=document.querySelector('nav.main').getBoundingClientRect();
              return {logo:[Math.round(r.width),Math.round(r.height)], logoY:Math.round(r.y),
                      wrapH:Math.round(w.height), navY:Math.round(nav.y), navH:Math.round(nav.height)};
            }""")
            print(h, box)
            await pg.screenshot(path=f"/home/euphoria/ayar/ops/state/logo-size-{h}.png",
                                clip={"x":390,"y":0,"width":780,"height":70})
        await b.close()

asyncio.run(main())
