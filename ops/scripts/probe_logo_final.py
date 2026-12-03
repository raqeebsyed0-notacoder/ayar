import asyncio, json
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, url, vp, clip in [
            ("desktop-tools", "https://ayar-orpin.vercel.app/tools/", {"width":1920,"height":1040}, (300,0,1200,72)),
            ("desktop-ar",    "https://ayar-orpin.vercel.app/ar/",    {"width":1920,"height":1040}, (700,0,1200,72)),
            ("mobile",        "https://ayar-orpin.vercel.app/tools/", {"width":390,"height":844},  (0,0,390,80)),
        ]:
            for scheme in (["dark","light"] if name == "desktop-tools" else ["dark"]):
                ctx = await b.new_context(viewport=vp, color_scheme=scheme)
                pg = await ctx.new_page()
                await pg.goto(url, wait_until="domcontentloaded")
                await pg.wait_for_selector("img.brand-logo", state="attached", timeout=15000)
                await pg.wait_for_timeout(900)
                d = await pg.evaluate("""() => {
                  const img=document.querySelector('img.brand-logo'); const r=img.getBoundingClientRect();
                  const w=document.querySelector('header.site .wrap').getBoundingClientRect();
                  return {logo:[Math.round(r.width),Math.round(r.height)], y:Math.round(r.y),
                          wrapH:Math.round(w.height), src:img.currentSrc.split('/').pop(), complete:img.complete};
                }""")
                print(name, scheme, json.dumps(d))
                out = f"/home/euphoria/ayar/ops/state/logo-final-{name}-{scheme}.png"
                await pg.screenshot(path=out, clip={"x":clip[0],"y":clip[1],"width":clip[2],"height":clip[3]})
                await ctx.close()
        await b.close()
asyncio.run(main())
