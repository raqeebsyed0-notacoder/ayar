from PIL import Image, ImageDraw

items = [("ENGLISH  /en/  —  wordmark right", "/home/euphoria/ayar/ops/state/pinned-en-1440.png"),
         ("ARABIC  /ar/  —  wordmark right", "/home/euphoria/ayar/ops/state/pinned-ar-1440.png")]
imgs = [(lab, Image.open(p).convert("RGB")) for lab, p in items]
W = imgs[0][1].width
lab_h, pad = 20, 12
H = sum(i.height for _, i in imgs) + lab_h * len(imgs) + pad * (len(imgs) + 1)
c = Image.new("RGB", (W, H), (246, 244, 238))
d = ImageDraw.Draw(c)
y = pad
for lab, im in imgs:
    d.text((6, y), lab, fill=(20, 98, 79)); y += lab_h
    c.paste(im, (0, y)); y += im.height + pad
c.save("/home/euphoria/ayar/ops/state/logo-pinned-proof.png")
print("saved", c.size)
