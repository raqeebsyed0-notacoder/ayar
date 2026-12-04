#!/usr/bin/env python3
"""Ayar reel VO — Day 1 calendar line, Saudi Arabic voice, timed segments.

Generates one mp3 per segment, measures real durations with ffprobe, concatenates
with the declared gaps, and writes vo/timeline.json so the compositions are timed
to the audio that actually exists rather than to an estimate.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
VO = HERE / "vo"

SCRIPT = {
    "voice": os.environ.get("AYAR_VOICE", "ar-SA-ZariyahNeural"),
    "rate": os.environ.get("AYAR_RATE", "-2%"),
    "pitch": os.environ.get("AYAR_PITCH", "+0Hz"),
    "segments": [
        {"id": "s1", "ar": "اللوحة تقيس الفصحى.", "en": "The board scores MSA.", "gap_after": 0.45},
        {"id": "s2", "ar": "عميلك يكتب بلهجته.", "en": "Your customer writes in dialect.", "gap_after": 0.75},
        {"id": "s3", "ar": "أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين.",
         "en": "The best Arabic model on the overall average. In dialect, it is close to a guess.",
         "gap_after": 0.85},
        {"id": "s4", "ar": "أي لهجة تكتب بها رسائل عملائك؟", "en": "Which dialect do your customer messages use?",
         "gap_after": 0.30},
    ],
}


def dur(path: pathlib.Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def tts_text(s: str) -> str:
    """edge-tts returns no audio for this voice when the line ends in '؟' — strip punctuation
    from the spoken input only; the on-screen copy keeps it."""
    return s.replace("؟", "").replace("?", "").strip()


def main() -> None:
    VO.mkdir(parents=True, exist_ok=True)
    print("voice:", SCRIPT["voice"], SCRIPT["rate"], SCRIPT["pitch"])
    timeline, t = [], 0.0
    for seg in SCRIPT["segments"]:
        slug = SCRIPT["voice"].split("-")[1].lower()
        mp3 = VO / f"{slug}-{seg['id']}.mp3"
        if not mp3.exists() or mp3.stat().st_size == 0:
            subprocess.run([
                "edge-tts", "--voice", SCRIPT["voice"], "--rate", SCRIPT["rate"],
                "--pitch", SCRIPT["pitch"], "--text", tts_text(seg["ar"]), "--write-media", str(mp3),
            ], check=True, capture_output=True)
        d = dur(mp3)
        timeline.append({**seg, "start": round(t, 3), "dur": round(d, 3), "end": round(t + d, 3)})
        t += d + seg["gap_after"]

    total = round(t + 0.9, 3)  # tail hold for the signature
    (VO / "timeline.json").write_text(
        json.dumps({"voice": SCRIPT["voice"], "segments": timeline, "duration": total},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    # one continuous VO track with the declared gaps
    inputs, filt, n = [], [], 0
    for seg in timeline:
        inputs += ["-i", str(VO / f"{SCRIPT['voice'].split('-')[1].lower()}-{seg['id']}.mp3")]
        filt.append(f"[{n}:a]adelay={int(seg['start']*1000)}|{int(seg['start']*1000)}[a{n}]")
        n += 1
    mix = "".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0[m]"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
                    "-filter_complex", ";".join(filt + [mix]), "-map", "[m]",
                    "-t", str(total), "-c:a", "pcm_s16le", str(VO / "vo.wav")], check=True)

    print(json.dumps({"duration": total,
                      "segments": [{"id": s["id"], "start": s["start"], "dur": s["dur"]} for s in timeline]},
                     ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
