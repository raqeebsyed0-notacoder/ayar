import asyncio, json
from playwright.async_api import async_playwright

URL = "https://ayar-orpin.vercel.app/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1920,"height":1040})
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        pos = await pg.evaluate("""() => {
          const img = document.querySelector('img.brand-logo');
          const r = img.getBoundingClientRect();
          const cs = getComputedStyle(img);
          const a = document.querySelector('a.brand');
          const ar = a.getBoundingClientRect();
          const wrap = document.querySelector('header .wrap');
          return {img:[r.x,r.y,r.width,r.height], anchor:[ar.x,ar.y,ar.width,ar.height],
                  wrap:[wrap.getBoundingClientRect().x, wrap.getBoundingClientRect().width],
                  orderBrand: getComputedStyle(a).order,
                  navFirst: (()=>{const n=document.querySelector('nav.main'); const nr=n.getBoundingClientRect(); return [nr.x,nr.width];})()};
        }""")
        print(json.dumps(pos))
        x,y,w,h = pos["img"]
        await pg.screenshot(path="/home/euphoria/ayar/ops/state/logo-live-brand.png",
                            clip={"x":max(0,x-40),"y":max(0,y-15),"width":w+80,"height":h+30})
        await pg.screenshot(path="/home/euphoria/ayar/ops/state/logo-live-header.png",
                            clip={"x":0,"y":0,"width":1920,"height":110})
        await b.close()

asyncio.run(main())
