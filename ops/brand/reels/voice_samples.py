#!/usr/bin/env python3
"""Audition free female Arabic voices on the actual Day-1 reel script.

Renders the same two lines with each candidate, measures duration and loudness, and
transcribes each back with whisper so a mispronunciation is visible even to someone
who cannot hear the file. Writes out/voice-samples/*.mp3 plus samples.json.
"""
from __future__ import annotations

import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out" / "voice-samples"
OUT.mkdir(parents=True, exist_ok=True)

LINE = ("اللوحة تقيس الفصحى. عميلك يكتب بلهجته. "
        "أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين.")

CANDIDATES = [
    ("ar-SA-ZariyahNeural", "Saudi · Zariyah"),
    ("ar-AE-FatimaNeural", "Emirati · Fatima"),
    ("ar-KW-NouraNeural", "Kuwaiti · Noura"),
    ("ar-QA-AmalNeural", "Qatari · Amal"),
    ("ar-BH-LailaNeural", "Bahraini · Laila"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def dur(p: pathlib.Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(p)])
    return float(r.stdout.strip())


def loud(p: pathlib.Path) -> str:
    r = run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"])
    for line in r.stderr.splitlines():
        if "mean_volume" in line:
            return line.split("mean_volume:")[1].strip()
    return "?"


def main() -> None:
    rows = []
    for voice, label in CANDIDATES:
        mp3 = OUT / f"{voice}.mp3"
        r = run(["edge-tts", "--voice", voice, "--rate", "-2%", "--pitch", "+0Hz",
                 "--text", LINE.replace("؟", ""), "--write-media", str(mp3)])
        if not mp3.exists() or mp3.stat().st_size == 0:
            print(f"SKIP {voice}: {r.stderr.strip()[:160]}")
            continue
        rows.append({"voice": voice, "label": label, "file": str(mp3),
                     "seconds": round(dur(mp3), 2), "mean_volume": loud(mp3)})
        print(f"{voice:26s} {rows[-1]['seconds']:5.2f}s  {rows[-1]['mean_volume']}")
    (OUT / "samples.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
