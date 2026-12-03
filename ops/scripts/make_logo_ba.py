from PIL import Image, ImageDraw

before = Image.open("/home/euphoria/ayar/ops/state/logo-scheme-dark.png")   # 108x54 faint
after_full = Image.open("/home/euphoria/ayar/ops/state/logo-route-tools-dark.png")  # 1920x70

# after: crop the brand area (x~400..560, y 0..70) from the /tools/ header
after = after_full.crop((390, 2, 620, 64)).resize((before.width, before.height), Image.LANCZOS)

pad = 14
W = before.width
H = before.height * 2 + pad * 3 + 22
canvas = Image.new("RGB", (W, H), (246, 244, 238))
d = ImageDraw.Draw(canvas)
y = 20
d.text((4, 4), "BEFORE (dark mode)", fill=(150, 40, 40))
canvas.paste(before, (0, y))
y += before.height + pad
d.text((4, y - 14), "AFTER (dark mode)", fill=(20, 98, 79))
canvas.paste(after, (0, y + 6))
canvas.save("/home/euphoria/ayar/ops/state/logo-before-after.png")
print("saved", canvas.size)
