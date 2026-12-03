# Ayar social designs — the three approved directions

Approved by the Founder 3 December 2026. Each card is 2000 × 2000 px, built as HTML/CSS and
rendered by Playwright; the logo is the Founder's own SVG, never redrawn. Every figure on a
card is read from `data/tools.json` at render time.

Every post goes out as **two cards, one complete Arabic and one complete English**, from the
same design. The signature band never changes between languages or between designs.

## The three directions

| # | File | Direction | Best for |
|---|---|---|---|
| 01 | `01-paper-{ar,en}.png` | Paper instrument: grid, registration ticks, calibration ruler, two big figures side by side | Numbers and claims that carry the benchmark: the dialect gap, a published score, a before/after |
| 02 | `02-photo-{ar,en}.png` | Photographic hero: full-bleed documentary photograph, dark scrim, type over image, figures top-left | The human moment: a customer writing, a call-centre shift, anyone the reader recognises |
| 03 | `03-split-{ar,en}.png` | Duotone split: two-ink archival photograph on a 44% panel, deep-green type sheet on 56% | Contrast and the gap itself: dialect against MSA, what the board says against what the customer means |

Rotation across the 30-day plan is 01 → 02 → 03 → 01, ten of each, so no direction repeats
on consecutive days and the account keeps one identity while the layout changes.

## The lock (do not vary)

On a 2000 × 2000 canvas, identical on Arabic and English, on all three designs:

- mark `x 1564..1864`, `y 1588..1777` — 300 px wide, bottom-right
- source line right edge `1864`, top `1799`, two lines ending `1885`
- site url left `136`, baseline `1885`

The band is forced to `direction: rtl` inside `brand_lock.py`, so it does not mirror on an
English page: the logo stays bottom-right and the url stays bottom-left in both languages.

The body copy mirrors — Arabic right-aligned RTL, English left-aligned LTR — but the type
column always ends (RTL) or starts (LTR) on the band's edge, 136 px from the canvas.

## What must never be done

- Never place the logo per card; only `brand_lock.py` decides its size and position.
- Never put a label and its number side by side in a stat row (the void varies with the
  number's width); stack them, number over label, on one edge.
- Never publish a card that has not passed both gates: `python3 ops/brand/social/vision_gate.py`
  and an eye pass at native resolution.

Source of the code: `ayar/ops/brand/social/` in the Ayar repo (`build_card_day01.py`,
`build_card_02.py`, `build_card_03.py`, `brand_lock.py`, `vision_gate.py`).
