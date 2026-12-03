from PIL import Image, ImageDraw

ar = Image.open("/home/euphoria/ayar/ops/state/hdr-ar-1440.png").convert("RGB")
en = Image.open("/home/euphoria/ayar/ops/state/hdr-en-1440.png").convert("RGB")
W = 1440
pad = 10
lab = 20
H = ar.height + en.height + pad * 3 + lab * 2
c = Image.new("RGB", (W, H), (246, 244, 238))
d = ImageDraw.Draw(c)
y = 0
d.text((6, y + 4), "ARABIC  /ar/  —  dir=rtl  —  logo right", fill=(20, 98, 79)); y += lab
c.paste(ar, (0, y)); y += ar.height + pad
d.text((6, y + 4), "ENGLISH  /en/  —  dir=ltr  —  logo left", fill=(20, 98, 79)); y += lab
c.paste(en, (0, y))
c.save("/home/euphoria/ayar/ops/state/logo-direction-proof.png")
print("saved", c.size)
