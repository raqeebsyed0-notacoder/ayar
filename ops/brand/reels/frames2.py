#!/usr/bin/env python3
"""Pull the brief's verification frames (00:01, 03, 05, 08, 11, 13, 15) from each reel."""
from __future__ import annotations

import pathlib
import subprocess

from PIL import Image

FR = pathlib.Path(__file__).resolve().parent / "frames"
OUT = pathlib.Path(__file__).resolve().parent / "out"
REELS = {"cinema": "reel-cinema.mp4", "mashrabiya": "reel-mashrabiya.mp4", "paper": "reel-paper.mp4"}
TIMES = [0.5, 1.0, 3.0, 5.0, 8.0, 11.0, 13.0, 15.0]


def grab(mp4: pathlib.Path, t: float, dest: pathlib.Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", str(t), "-i", str(mp4), "-frames:v", "1", str(dest)], check=True)


def main() -> None:
    FR.mkdir(exist_ok=True)
    for name, f in REELS.items():
        src = OUT / f
        if not src.exists():
            print("missing", src)
            continue
        for t in TIMES:
            grab(src, t, FR / f"{name}_{t:04.1f}.png")
        for i, t in enumerate([1.0, 5.0, 8.0, 15.0]):
            pass
        sheet = Image.new("RGB", (1080, 1920))
        for i, t in enumerate([1.0, 5.0, 8.0, 15.0]):
            p = FR / f"{name}_{t:04.1f}.png"
            sheet.paste(Image.open(p).resize((540, 960), Image.LANCZOS), ((i % 2) * 540, (i // 2) * 960))
        sheet.save(FR / f"sheet_{name}.png")
    print("frames written")


if __name__ == "__main__":
    main()
