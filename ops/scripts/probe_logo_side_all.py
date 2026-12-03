import asyncio, json, glob, os
from playwright.async_api import async_playwright

BASE = "https://ayar-orpin.vercel.app"

def routes(prefix):
    out = []
    for p in sorted(glob.glob("/home/euphoria/ayar/dist" + prefix + "/**/index.html", recursive=True)):
        rel = p.replace("/home/euphoria/ayar/dist", "").replace("index.html", "")
        out.append(rel)
    return out

AR = routes("/ar")
EN = [r for r in routes("") if not r.startswith("/ar") and not r.startswith("/en")]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1600,"height":900})
        pg = await ctx.new_page()
        bad = []
        rows = []
        for group, rts, expect in (("ar", AR, "right"), ("en", EN, "left")):
            for r in rts:
                await pg.goto(BASE + r, wait_until="domcontentloaded")
                try:
                    await pg.wait_for_selector("img.brand-logo", state="attached", timeout=10000)
                except Exception:
                    bad.append((r, "no brand logo element")); continue
                d = await pg.evaluate("""() => {
                  const img=document.querySelector('img.brand-logo');
                  const a=img.closest('a'); const r=img.getBoundingClientRect();
                  const w=document.querySelector('header.site .wrap').getBoundingClientRect();
                  return {dir: document.documentElement.dir || document.documentElement.getAttribute('dir'),
                          bx: Math.round(r.x), br: Math.round(r.right), wl: Math.round(w.x), wr: Math.round(w.right),
                          bl: Math.round(a.getBoundingClientRect().x), w: Math.round(r.width), h: Math.round(r.height)};
                }""")
                side = "right" if d["br"] - d["wl"] > d["wr"] - d["br"] else "left"
                rows.append((group, r, d["dir"], side, d["bx"], d["w"], d["h"]))
                if side != expect or (group=="ar" and d["dir"] != "rtl"):
                    bad.append((r, d))
        import json
        open("/home/euphoria/ayar/ops/state/logo_side_scan.json","w").write(json.dumps({"rows":rows,"bad":bad}, ensure_ascii=False))
        print("checked", len(rows), "arabic", len(AR), "english", len(EN))
        from collections import Counter
        print("side histogram:", Counter([(row[0],row[3]) for row in rows]))
        print("sizes:", Counter([(row[5],row[6]) for row in rows]))
        print("DEFECTS:", len(bad))
        for x in bad[:20]:
            print("  ", x)
        await b.close()

asyncio.run(main())
