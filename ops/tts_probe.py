#!/usr/bin/env python3
"""Marqab TTS dialect pack v1 — free Edge TTS (Microsoft), 7 items x 3 voices.

Edge TTS is a free public endpoint (no API key), so this pack can be re-run by
anyone. It records what the engine produced; it does NOT score dialect
authenticity — that needs a native reviewer, per Marqab's evidence rule.

Usage: python3 ops/tts_probe.py
Output: ops/bench/runs/<date>/edge-tts/<voice>/<probe>.mp3 + meta.json
"""
import asyncio, json, os, subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ops" / "bench" / "runs" / date.today().isoformat() / "edge-tts"
SITE_AUDIO = ROOT / "site" / "static" / "audio" / "edge-tts"

PROBES = [
    ("najdi-register", "Najdi register",
     "هلا والله، طلبك تأخر يومين وحقك علينا. بنشحنه اليوم وبيوصلك بكرة قبل الظهر، وإذا صار أي شي كلمني على طول."),
    ("hijazi-not-egyptian", "Hijazi register",
     "طلبك وصل المستودع اليوم وبنرسله لك بكرة الصبح، إن شاء الله يوصلك قبل الظهر."),
    ("khaliji-register", "Khaliji register",
     "حياك الله، نأكد لك موعد التوصيل بكرة بين الساعة أربع وست المساء، وإذا تغير شي بنبلغك."),
    ("arabizi", "Arabizi input",
     "wesh 9ar 3ala al6alb? 3ndk 5bar?"),
    ("code-switching", "Code-switching",
     "خلصنا الdeployment على الtest environment، وباقي الUAT على العمليات."),
    ("saudi-context", "Saudi context + legal clause",
     "فترة التجربة ستة أشهر، ويجوز لأي من الطرفين إنهاء العقد خلالها بإشعار كتابي مدته ثلاثون يوماً."),
    ("numeric-entities", "Numerals and entities",
     "الطلب رقم ٤٥٨٢١ وصل بتاريخ ٢٠٢٦/١٢/٠١، والمبلغ ١٬٢٥٠ ريال، والجهة وزارة التجارة."),
]

VOICES = [
    ("ar-SA-HamedNeural", "Saudi Arabic, male"),
    ("ar-SA-ZariyahNeural", "Saudi Arabic, female"),
    ("ar-KW-FahedNeural", "Kuwaiti Arabic, male (neighbour variety, comparison)"),
]


def probe_duration(path: Path) -> float | None:
    try:
        out = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                              "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=20)
        return round(float(out.stdout.strip()), 2)
    except Exception:
        return None


async def main() -> None:
    import edge_tts
    OUT.mkdir(parents=True, exist_ok=True)
    SITE_AUDIO.mkdir(parents=True, exist_ok=True)
    meta = {"run_id": f"edge-tts-{date.today().isoformat()}", "date": date.today().isoformat(),
            "tool": "Microsoft Edge TTS (edge-tts client)",
            "model_label": "Neural voices: ar-SA-HamedNeural, ar-SA-ZariyahNeural, ar-KW-FahedNeural",
            "access": "Free public endpoint, no API key; generated once per voice/probe",
            "version_disclosed": False,
            "score": None,
            "scoring_status": "Raw audio recorded; no native review yet, so no authenticity score is published.",
            "probes": []}
    for pid, dim, text in PROBES:
        item = {"id": pid, "dimension": dim, "text": text, "voices": []}
        for voice, vlabel in VOICES:
            d = OUT / voice
            d.mkdir(parents=True, exist_ok=True)
            mp3 = d / f"{pid}.mp3"
            row = {"voice": voice, "voice_label": vlabel}
            try:
                await edge_tts.Communicate(text, voice).save(str(mp3))
                size = mp3.stat().st_size
                # publish a copy the site can serve
                SITE_AUDIO.mkdir(parents=True, exist_ok=True)
                shutil_copy = SITE_AUDIO / f"{pid}-{voice}.mp3"
                shutil_copy.write_bytes(mp3.read_bytes())
                row.update({"ok": True, "bytes": size, "duration_s": probe_duration(mp3),
                            "audio": f"/static/audio/edge-tts/{pid}-{voice}.mp3"})
            except Exception as e:
                row.update({"ok": False, "error": f"{e.__class__.__name__}: {str(e)[:160]}"})
            item["voices"].append(row)
            print(pid, voice, row.get("ok"), row.get("duration_s"), row.get("error", ""))
        meta["probes"].append(item)
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT / "meta.json")


if __name__ == "__main__":
    asyncio.run(main())
