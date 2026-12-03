import asyncio, json
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1440,"height":900})
        errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        info = await pg.evaluate("""() => {
          const a = document.querySelector('a.brand');
          const img = document.querySelector('img.brand-logo');
          const pic = document.querySelector('a.brand picture');
          const out = {hasBrand: !!a};
          if (a) { const r=a.getBoundingClientRect(); out.brandBox=[r.x,r.y,r.width,r.height]; out.brandCS=getComputedStyle(a).cssText ? {opacity:getComputedStyle(a).opacity, visibility:getComputedStyle(a).visibility, display:getComputedStyle(a).display} : null; }
          if (img) {
            const r = img.getBoundingClientRect();
            const cs = getComputedStyle(img);
            out.img = {box:[r.x,r.y,r.width,r.height], natural:[img.naturalWidth,img.naturalHeight], complete:img.complete,
                       currentSrc:img.currentSrc, opacity:cs.opacity, filter:cs.filter, visibility:cs.visibility,
                       display:cs.display, mixBlend:cs.mixBlendMode, height:cs.height, width:cs.width};
          }
          out.pictureHTML = pic ? pic.outerHTML.slice(0,200) : null;
          out.srcset = document.querySelector('a.brand source') ? document.querySelector('a.brand source').getAttribute('srcset') : null;
          // is the sad-image / broken state showing?
          out.innerText = a ? a.innerText : null;
          return out;
        }""")
        print(json.dumps(info, indent=2, ensure_ascii=False))
        # crop screenshot of header left
        await pg.screenshot(path="/home/euphoria/ayar/ops/state/logo-check-header.png", clip={"x":0,"y":0,"width":600,"height":70})
        # isolated render of the svg alone at 4x
        pg2 = await b.new_page(viewport={"width":600,"height":200})
        await pg2.goto(URL + "static/ayar-logo.svg", wait_until="load")
        await pg2.wait_for_timeout(500)
        await pg2.screenshot(path="/home/euphoria/ayar/ops/state/logo-check-raw.png")
        print("console errors:", errs[:5])
        await b.close()

asyncio.run(main())
