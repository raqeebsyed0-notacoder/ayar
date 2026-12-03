import asyncio
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/tools/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":390,"height":844}, is_mobile=False)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(700)
        d = await pg.evaluate("""() => {
          const img=document.querySelector('img.brand-logo'); const r=img.getBoundingClientRect();
          const w=document.querySelector('header.site .wrap').getBoundingClientRect();
          return {logo:[Math.round(r.width),Math.round(r.height)], x:Math.round(r.x), y:Math.round(r.y), wrapH:Math.round(w.height)};
        }""")
        print("mobile390 current:", d)
        await pg.screenshot(path="/home/euphoria/ayar/ops/state/logo-mobile-current.png",
                            clip={"x":0,"y":0,"width":390,"height":80})
        await b.close()
asyncio.run(main())
