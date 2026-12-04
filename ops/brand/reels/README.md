# Ayar reels — three directions, one content

Day 1 of the 30-day calendar, built as three completely different vertical reels for approval.

| File | Direction | Medium |
|---|---|---|
| `out/ayar-reel-01-cinema.mp4` | **الفيلم** — documentary film still | full-bleed photograph, grain, viewfinder slate, film subtitles |
| `out/ayar-reel-02-instrument.mp4` | **الجهاز** — measurement instrument | grid, ruler, self-drawing bar readout, mono labels |
| `out/ayar-reel-03-kinetic.mp4` | **الانقسام** — kinetic editorial | giant Arabic type, ground flip paper↔green, hard cuts |

All three: 1080×1920 · 30 fps · 21.7 s · h264 + aac · −14.3 LUFS.

## Content of record

- Copy: `data/social/plan.json` → day 1 (the 30-day calendar).
  `اللوحة تقيس الفصحى. / عميلك يكتب بلهجته.` + the sub line + the question.
- Figures: `data/tools.json` → `falcon-h1-arabic`, `scores.msa` 75.4, `scores.gulf_dialect` 51.0,
  `tested_on` 2026-12-01. Nothing is typed by hand; the builder reads the JSON at build time.
- Voice: `edge-tts` `ar-SA-HamedNeural`, `-6%` rate, `-2Hz` pitch. Free, local, no key.
  Segment durations come from `vo/timeline.json` (ffprobe), so every beat is cut to the real audio.
- Music: a low drone bed synthesised with ffmpeg (`hf/assets/bed.wav`), −30 dB under the voice.

## Language rules applied

- Arabic only in the voice and on the Arabic copy; English rides as burned-in subtitles.
- Every Arabic block is `dir="rtl"` and right-aligned; English lines are `dir="ltr"` and set separately.
- The signature band never mirrors: mark bottom-right, source under it, site URL at the opposite edge.

## Gates run (all green)

```
npx hyperframes check hf/reels/cinema      → ok: true
npx hyperframes check hf/reels/instrument  → ok: true
npx hyperframes check hf/reels/kinetic     → ok: true
```

`check` covers lint, runtime, layout (safe zone + overlap + type floor), motion and WCAG contrast.
The only remaining findings are authoring-style warnings (file size, one row per beat); no errors.

Measured on the delivered files: safe band respected (signature mark right inset 306 px, URL left
inset 121 px), type floor ≥ 28 px, audio −14.3 LUFS / −3.7 dBTP before normalisation.

## Rebuild

```bash
export PATH=".../venv/bin:$PATH"      # edge-tts lives in the Hermes install venv
python3 vo.py                          # voice + timeline.json
python3 build.py                       # three compositions into hf/reels/<name>/index.html
npx hyperframes check  hf/reels/cinema # gate
npx hyperframes render hf/reels/cinema -o out/ayar-reel-01-cinema.mp4 -q delivery
python3 frames.py                      # judged frames + contact sheets into frames/
```

## Spend

Zero. No AI video generation was used — the Higgsfield connector on this host is credit-metered and
was deliberately left alone. Everything is HTML → frames → h264, plus a free local Arabic voice.

## Status

Draft, awaiting the Founder's choice of direction. Nothing is approved in `data/approvals.json` and
nothing has been published.
