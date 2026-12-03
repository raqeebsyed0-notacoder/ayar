import asyncio, json
from playwright.async_api import async_playwright

ROUTES = ["/en/", "/tools/", "/ar/"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for route in ROUTES:
            ctx = await b.new_context(viewport={"width":1920,"height":1040}, color_scheme="dark")
            pg = await ctx.new_page()
            await pg.goto("https://ayar-orpin.vercel.app" + route, wait_until="domcontentloaded")
            await pg.wait_for_selector("img.brand-logo", state="attached", timeout=15000)
            await pg.wait_for_timeout(700)
            d = await pg.evaluate("""() => {
              const img = document.querySelector('img.brand-logo');
              const r = img.getBoundingClientRect();
              return {src: img.currentSrc.split('/').pop(), box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                      dir: document.documentElement.dir, pictures: document.querySelectorAll('a.brand picture').length};
            }""")
            print(route, json.dumps(d))
            await pg.screenshot(path="/home/euphoria/ayar/ops/state/logo-route-"+route.strip("/").replace("/","-")+"-dark.png",
                                clip={"x":0,"y":0,"width":1920,"height":70})
            await ctx.close()
        await b.close()

asyncio.run(main())
