#!/usr/bin/env python3
"""Ayar reel voiceover v2 — Chatterbox multilingual, Arabic, timed segments.

  AYAR_TAKE=default|female|male   which timbre prompt to condition on
  writes vo/timeline.json, vo/vo.wav and per-segment wavs

Runs on CPU (~6-9 s per line); the GPU is occupied by other services.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import soundfile as sf

HERE = pathlib.Path(__file__).resolve().parent
VO = HERE / "vo"
SAMPLES = HERE / "out" / "voice-samples"

TAKE = os.environ.get("AYAR_TAKE", "default")
PROMPTS = {
    "default": None,
    "female": str(SAMPLES / "ar-SA-ZariyahNeural.mp3"),
    "male": str(HERE / "vo" / "s1.mp3"),
}

SEGMENTS = [
    {"id": "s1", "ar": "اللوحة تقيس الفصحى.", "gap_after": 0.40},
    {"id": "s2", "ar": "عميلك يكتب بلهجته.", "gap_after": 0.55},
    {"id": "s3", "ar": "أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين.", "gap_after": 0.60},
    {"id": "s4", "ar": "أي لهجة تكتب بها رسائل عملائك؟", "gap_after": 0.20},
]


def dur(p: pathlib.Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


def main() -> int:
    import chatterbox.mtl_tts as _mtl
    if getattr(_mtl, "perth", None) is not None and getattr(_mtl.perth, "PerthImplicitWatermarker", None) is None:
        class _NoWM:
            def apply_watermark(self, wav, *a, **k):
                return wav
        _mtl.perth = type("p", (), {"PerthImplicitWatermarker": staticmethod(lambda: _NoWM())})
    from chatterbox import ChatterboxMultilingualTTS

    print("take:", TAKE, "prompt:", PROMPTS[TAKE])
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    VO.mkdir(exist_ok=True)
    timeline, t = [], 0.0
    for seg in SEGMENTS:
        out = VO / f"cb{TAKE[0]}-{seg['id']}.wav"
        if not out.exists():
            kw = {"language_id": "ar", "exaggeration": 0.55, "cfg_weight": 0.45}
            if PROMPTS[TAKE]:
                kw["audio_prompt_path"] = PROMPTS[TAKE]
            wav = model.generate(seg["ar"], **kw)
            arr = wav.detach().cpu().numpy().squeeze() if hasattr(wav, "detach") else np.asarray(wav).squeeze()
            sf.write(str(out), arr.astype("float32"), model.sr)
        d = dur(out)
        timeline.append({**seg, "start": round(t, 3), "dur": round(d, 3), "end": round(t + d, 3)})
        t += d + seg["gap_after"]
        print(f"  {seg['id']} {d:.2f}s")

    total = round(t + 2.05, 3)
    (VO / "timeline.json").write_text(
        json.dumps({"engine": f"chatterbox:{TAKE}", "segments": timeline, "duration": total},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    inputs, filt = [], []
    for i, seg in enumerate(timeline):
        inputs += ["-i", str(VO / f"cb{TAKE[0]}-{seg['id']}.wav")]
        filt.append(f"[{i}:a]adelay={int(seg['start']*1000)}|{int(seg['start']*1000)}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(timeline))) + f"amix=inputs={len(timeline)}:normalize=0[m]"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
                    "-filter_complex", ";".join(filt + [mix]), "-map", "[m]",
                    "-t", str(total), "-c:a", "pcm_s16le", str(VO / "vo.wav")], check=True)
    print(json.dumps({"duration": total, "segments": [(s["id"], s["start"], s["dur"]) for s in timeline]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
