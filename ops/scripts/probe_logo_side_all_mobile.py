import asyncio, json, glob
from playwright.async_api import async_playwright

BASE = "https://ayar-orpin.vercel.app"

def routes(prefix):
    return [p.replace("/home/euphoria/ayar/dist", "").replace("index.html", "")
            for p in sorted(glob.glob("/home/euphoria/ayar/dist" + prefix + "/**/index.html", recursive=True))]

AR = routes("/ar")
EN = [r for r in routes("") if not r.startswith("/ar") and not r.startswith("/en")]
# root "/" is the Arabic homepage by build design; classify by the page's own dir, not by path
ALL = [(r,) for r in AR] + [(r,) for r in EN]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad, n = [], 0
        for width in (390, 900):
            ctx = await b.new_context(viewport={"width": width, "height": 900})
            pg = await ctx.new_page()
            for (r,) in ALL:
                await pg.goto(BASE + r, wait_until="domcontentloaded")
                try:
                    await pg.wait_for_selector("img.brand-logo", state="attached", timeout=10000)
                except Exception:
                    bad.append((width, r, "no logo")); continue
                d = await pg.evaluate("""() => {
                  const img=document.querySelector('img.brand-logo');
                  const r=img.getBoundingClientRect();
                  const w=document.querySelector('header.site .wrap').getBoundingClientRect();
                  return {bx:Math.round(r.x), br:Math.round(r.right), wl:Math.round(w.x), wr:Math.round(w.right),
                          w:Math.round(r.width), h:Math.round(r.height), dir:document.documentElement.dir,
                          vw: window.innerWidth};
                }""")
                n += 1
                at_right = (d["br"] - d["wl"]) > (d["wr"] - d["br"])
                want_right = (d["dir"] == "rtl")
                if at_right != want_right:
                    bad.append((width, r, d))
        print("checks:", n, "defects:", len(bad))
        for x in bad[:20]:
            print("  ", x)
        await b.close()

asyncio.run(main())
