#!/usr/bin/env python3
"""Pull judged frames out of the three rendered reels for the eye pass."""
import pathlib
import subprocess

from PIL import Image

FR = pathlib.Path(__file__).resolve().parent / "frames"
OUT = pathlib.Path(__file__).resolve().parent / "out"
REELS = {
    "cinema": "ayar-reel-01-cinema.mp4",
    "instrument": "ayar-reel-02-instrument.mp4",
    "kinetic": "ayar-reel-03-kinetic.mp4",
}
TIMES = [1.6, 5.2, 8.0, 11.6, 17.6]


def grab(mp4: pathlib.Path, t: float, dest: pathlib.Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", str(t), "-i", str(mp4), "-frames:v", "1", str(dest)], check=True)


def main() -> None:
    FR.mkdir(exist_ok=True)
    for name, f in REELS.items():
        for t in TIMES:
            grab(OUT / f, t, FR / f"{name}_{t}.png")
        grab(OUT / f, 21.10, FR / f"{name}_end.png")
        sheet = Image.new("RGB", (1080, 1920))
        picks = [1.6, 5.2, 11.6, 21.1]
        for i, t in enumerate(picks):
            p = FR / (f"{name}_{t}.png" if t < 21 else f"{name}_end.png")
            sheet.paste(Image.open(p).resize((540, 960), Image.LANCZOS), ((i % 2) * 540, (i // 2) * 960))
        sheet.save(FR / f"sheet_{name}.png")
        Image.open(FR / f"{name}_end.png").crop((0, 1000, 1080, 1450)).save(FR / f"sig_{name}.png")
    print("frames + sheets written")


if __name__ == "__main__":
    main()
