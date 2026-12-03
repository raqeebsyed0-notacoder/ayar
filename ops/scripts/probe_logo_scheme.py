import asyncio, json
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for scheme in ("light","dark"):
            ctx = await b.new_context(viewport={"width":1600,"height":900}, color_scheme=scheme)
            pg = await ctx.new_page()
            await pg.goto(URL, wait_until="networkidle")
            await pg.wait_for_timeout(900)
            d = await pg.evaluate("""() => {
              const img = document.querySelector('img.brand-logo');
              const r = img.getBoundingClientRect();
              return {currentSrc: img.currentSrc.split('/').pop(),
                      box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                      bodyBg: getComputedStyle(document.body).backgroundColor,
                      htmlScheme: getComputedStyle(document.documentElement).colorScheme,
                      prefersDark: matchMedia('(prefers-color-scheme: dark)').matches};
            }""")
            print(scheme, json.dumps(d))
            x,y,w,h = d["box"]
            await pg.screenshot(path=f"/home/euphoria/ayar/ops/state/logo-scheme-{scheme}.png",
                                clip={"x":max(0,x-30),"y":max(0,y-12),"width":w+60,"height":h+24})
            await ctx.close()
        await b.close()

asyncio.run(main())
