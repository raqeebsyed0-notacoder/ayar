# Marqab visual identity — the rules every image follows

Derived from the God of Prompt style-guide structure (logo, palette, typography, imagery) and locked to
what the site already ships. If an image breaks a line here, the image is wrong, not the guide.

## Brand essence

A watchtower, not a billboard. Marqab observes and reports; it does not sell. Imagery should feel like
evidence photographed at a distance — calm, specific, slightly austere, never promotional.

## Logo

- The mark is a beacon: three rising bars with a coral signal dot, drawn as strokes. Never a house, never a crest.
- Clear space equals the height of the dot on all sides. Minimum size 24px.
- On photography, place the mark in the calmest third, never over a busy area, never over a face.

## Colour

| Role | Value | Use |
|---|---|---|
| Paper | `#F6F4EE` | background, negative space |
| Ink | `#14201D` | text, mark |
| Palm green | `#14624F` | verified, structural blocks |
| Deep band | `#203B34` | full-bleed bands only |
| Coral | `#B4482C` | one accent per image, never two |
| Amber | `#8A5A12` | queued / pending states |

One accent per image. Coral appears once: a signal line, a single cup, one dot. Two accents read as a
template; one reads as a decision.

## Typography for rendered cards

- Headline: Inter 600, tight tracking, 1.15–1.35 line-height; Arabic uses Noto Kufi, no letter-spacing.
- Numbers: Geist Mono, tabular, one decimal (`75.4%`).
- Body/caption: Inter 400 at 60–65% of headline size, colour `#68736D`.
- Never set type over a photograph without a solid band; never use outline or shadowed type.

## Imagery

- **Subject first.** A specific object in a specific place: a stone watchtower on a ridge, a scuffed desk
  with an Absher form, a phone held at chest height, a majlis corner with a dallah.
- **Light is the story.** Name the hour, the angle, the source. "Late afternoon at 25 degrees, shadow
  falling left, dust haze" — not "beautiful lighting".
- **Camera language.** Lens, aperture, distance. 35mm f/8 for context, 85mm f/2 for detail, 24mm f/11 for roads.
- **Finish.** Fine film grain, muted contrast, matte paper texture. No HDR, no glow, no neon, no 3D renders.
- **Composition.** Subject off-centre, calm level horizon, empty leading third reserved for the headline.
- **Exclusions.** No text in frame, no logos, no watermarks, no faces, no stock-photo smiles, no hands in close-up.

## What is banned

Generic AI aesthetics: purple-blue gradients, floating glass panels, glowing circuit boards, robot hands,
holographic charts, "futuristic city" stock. If the image could advertise any SaaS company, it is not Marqab.

## Applying it

```bash
python3 ops/scripts/image_prompt.py --concepts --topic "the dialect gap"    # 5 concepts, GoP style
python3 ops/scripts/image_prompt.py --scene watchtower --concept 2 --topic "..."  # production prompt
```

Generate with the platform image tool, save with `make_visual.py --from-url`, then vision-check the result
against this document before it goes on a post.

## Where each kind of image belongs

| Use | Image | Why |
|---|---|---|
| Feed post with the text in the caption | Photographic scene (watchtower, desk, majlis, phone) | reads as something observed, not designed |
| Card with a headline set on the image | Typographic card from `make_visual.py` | models still print pseudo-text on documents, so never trust generated paper to be blank |
| Cover for an article | Scene with the horizon low and one third empty | the headline needs a quiet band |

Two hard-won prompt rules: say "blank and out-of-focus print" about any document, and add
"one third of the frame deliberately empty and low-detail" — otherwise the model fills every corner.
