import asyncio, json
from playwright.async_api import async_playwright

BASE = "https://ayar-orpin.vercel.app"
SAMPLES = {
    "ar": ["/ar/", "/ar/tools/", "/ar/tools/humain-chat/", "/ar/prompts/", "/ar/prompts/zatca-invoice-description/", "/ar/context/zatca/", "/ar/sponsor/", "/ar/newsletter/", "/ar/methodology/"],
    "en": ["/", "/tools/", "/tools/humain-chat/", "/prompts/", "/prompts/zatca-invoice-description/", "/context/zatca/", "/sponsor/", "/newsletter/", "/methodology/"],
}
WIDTHS = [390, 768, 900, 1100, 1440, 1920]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        bad, n = [], 0
        for width in WIDTHS:
            ctx = await b.new_context(viewport={"width": width, "height": 900})
            pg = await ctx.new_page()
            for group, rts in SAMPLES.items():
                for r in rts:
                    await pg.goto(BASE + r, wait_until="domcontentloaded")
                    try:
                        await pg.wait_for_selector("img.brand-logo", state="attached", timeout=10000)
                    except Exception:
                        bad.append((width, r, "no logo")); continue
                    d = await pg.evaluate("""() => {
                      const img=document.querySelector('img.brand-logo');
                      const r=img.getBoundingClientRect();
                      const w=document.querySelector('header.site .wrap').getBoundingClientRect();
                      const wrap=document.querySelector('header.site .wrap');
                      const cs=getComputedStyle(wrap);
                      return {bx:Math.round(r.x), br:Math.round(r.right), wl:Math.round(w.x), wr:Math.round(w.right),
                              wrapW:Math.round(cs.width), w:Math.round(r.width), h:Math.round(r.height),
                              logoY:Math.round(r.y), wrapH:Math.round(w.height), dir:document.documentElement.dir};
                    }""")
                    n += 1
                    at_right = (d["br"] - d["wl"]) > (d["wr"] - d["br"])
                    want_right = (group == "ar")
                    ok = (at_right == want_right) and (d["dir"] == ("rtl" if group == "ar" else "ltr"))
                    if not ok:
                        bad.append((width, r, group, d))
        print("checks:", n, "defects:", len(bad))
        for x in bad[:15]:
            print("  ", x)
        await b.close()

asyncio.run(main())
