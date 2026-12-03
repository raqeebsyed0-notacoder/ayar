#!/usr/bin/env python3
"""Brand visuals for Ayar posts, with two backends.

  1. the agent's own image tool — call `image_generate` (fal-backed, provisioned by the
     platform, no key to manage) and then save the result here with --from-url. That is the
     preferred path for illustrations and photos.
  2. fal.ai direct — only if FAL_KEY happens to be in the environment.
  2. local   — PIL render of a typographic card in the Ayar palette, zero cost,
     deterministic, no network. Used whenever FAL_KEY is missing or the call fails.

  python3 ops/scripts/make_visual.py --from-url https://...png --out ops/state/hero.png
  python3 ops/scripts/make_visual.py --kicker "THE DIALECT GAP" \
      --title "Nothing clears 60% on the Arabic customers actually speak" \
      --sub "Falcon-H1 leads MSA at 75.4%. On Gulf dialect it scores in the low 50s." \
      --out ops/state/card.png

A card always carries the evidence line, never a slogan without a source.
"""
from __future__ import annotations
import argparse, os, sys, textwrap
from pathlib import Path

W = H = 1200
PAPER = (246, 244, 238)
INK = (20, 32, 29)
MUTED = (104, 115, 109)
CORAL = (180, 72, 44)
LINE = (223, 220, 209)
GREEN = (20, 98, 79)

FONT_CANDIDATES = [
    os.path.expanduser("~/.fonts/euphoria/Inter.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int):
    from PIL import ImageFont
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_card(kicker: str, title: str, sub: str, out: Path, source: str | None) -> Path:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # tower mark: three bars + a coral signal dot, the same geometry as the site logo
    for i, (x, h) in enumerate([(84, 54), (108, 78), (132, 40)]):
        d.rounded_rectangle([x, 96 - h, x + 12, 96], radius=6, fill=INK)
    d.ellipse([104, 18, 116, 30], fill=CORAL)

    d.text((84, 140), kicker.upper(), font=_font(26), fill=MUTED)

    y = 210
    for line in textwrap.wrap(title, width=26)[:6]:
        d.text((84, y), line, font=_font(72), fill=INK)
        y += 84

    y += 30
    for line in textwrap.wrap(sub, width=48)[:5]:
        d.text((84, y), line, font=_font(32), fill=MUTED)
        y += 46

    d.line([84, H - 190, W - 84, H - 190], fill=LINE, width=2)
    if source:
        for line in textwrap.wrap(source, width=64)[:2]:
            d.text((84, H - 160), line, font=_font(24), fill=MUTED)
            y2 = H - 160 + 34
    d.text((84, H - 96), "AYAR", font=_font(34), fill=GREEN)
    tag = "independent · dated · sourced"
    tag_font = _font(24)
    tw = d.textlength(tag, font=tag_font)
    d.text((W - 84 - tw, H - 96), tag, font=tag_font, fill=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def render_fal(prompt: str, out: Path) -> Path | None:
    key = os.environ.get("FAL_KEY")
    if not key:
        return None
    try:
        import fal_client
        os.environ["FAL_KEY"] = key
        url = fal_client.run("fal-ai/flux/schnell", arguments={
            "prompt": prompt + ", flat editorial illustration, paper texture, muted palette, no text",
            "image_size": "square_hd", "num_images": 1,
        })["images"][0]["url"]
        import urllib.request
        out.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, out)
        return out
    except Exception as e:
        print(f"fal failed ({str(e)[:80]}); falling back to the local card")
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kicker", default="THE DIALECT GAP")
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", default="")
    ap.add_argument("--source", default="ayar-orpin.vercel.app · Dialect Gap v0.1, 1 Dec 2026")
    ap.add_argument("--out", default="ops/state/card.png")
    ap.add_argument("--mode", choices=["card", "fal"], default="card")
    ap.add_argument("--from-url", help="save an image produced elsewhere (e.g. the image_generate tool)")
    a = ap.parse_args()
    out = Path(a.out)
    if a.from_url:
        import urllib.request
        out.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(a.from_url, out)
        print(f"saved {out} ({out.stat().st_size // 1024} KB)")
        return 0
    if not a.title:
        sys.exit("give --title, or --from-url to save an image produced elsewhere")
    if a.mode == "fal":
        res = render_fal(a.title, out)
        if res:
            print(f"fal image -> {res}")
            return 0
        print("no FAL_KEY — local render instead")
    print(f"card -> {render_card(a.kicker, a.title, a.sub, out, a.source)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
