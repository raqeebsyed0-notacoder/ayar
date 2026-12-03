import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, url, vp in [
            ("ar-1440", "https://ayar-orpin.vercel.app/ar/", {"width":1440,"height":900}),
            ("en-1440", "https://ayar-orpin.vercel.app/en/", {"width":1440,"height":900}),
            ("ar-900",  "https://ayar-orpin.vercel.app/ar/", {"width":900,"height":900}),
            ("ar-390",  "https://ayar-orpin.vercel.app/ar/", {"width":390,"height":844}),
            ("en-390",  "https://ayar-orpin.vercel.app/en/", {"width":390,"height":844}),
        ]:
            ctx = await b.new_context(viewport=vp)
            pg = await ctx.new_page()
            await pg.goto(url, wait_until="networkidle")
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=f"/home/euphoria/ayar/ops/state/hdr-{name}.png",
                                clip={"x":0,"y":0,"width":vp["width"],"height":90})
            await ctx.close()
        await b.close()
asyncio.run(main())
