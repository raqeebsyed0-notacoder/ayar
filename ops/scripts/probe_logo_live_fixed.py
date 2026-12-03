import asyncio, json
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = await b.new_context(viewport={"width":1920,"height":1040}, color_scheme=scheme)
            pg = await ctx.new_page()
            await pg.goto(URL, wait_until="domcontentloaded")
            await pg.wait_for_selector("img.brand-logo", state="attached", timeout=15000)
            await pg.wait_for_timeout(900)
            d = await pg.evaluate("""() => {
              const img = document.querySelector('img.brand-logo');
              const r = img.getBoundingClientRect();
              return {src: img.currentSrc.split('/').pop(), complete: img.complete,
                      box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                      pictures: document.querySelectorAll('a.brand picture').length,
                      build: (document.body.innerText.match(/build[^\\n]{0,40}/i)||[''])[0]};
            }""")
            print(scheme, json.dumps(d, ensure_ascii=False))
            x,y,w,h = d["box"]
            await pg.screenshot(path=f"/home/euphoria/ayar/ops/state/logo-live-fixed-{scheme}.png",
                                clip={"x":max(0,x-50),"y":max(0,y-14),"width":w+100,"height":h+28})
            await ctx.close()
        await b.close()

asyncio.run(main())
