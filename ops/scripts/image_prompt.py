#!/usr/bin/env python3
"""Compose image prompts the way the God of Prompt library writes them.

Their grammar, verified from godofprompt.ai/categories/design: subject first, then action,
setting, light, lens/finish, palette, composition, and explicit negatives. Generic adjectives
("beautiful", "modern") are banned — every word must describe something a camera or a hand
could reproduce.

  python3 ops/scripts/image_prompt.py --scene watchtower --topic "the dialect gap"
  python3 ops/scripts/image_prompt.py --scene desk --topic "Absher paperwork" --print
"""
from __future__ import annotations
import argparse, random

# Marqab scenes: Gulf-specific, no faces, no text in frame — the card carries the words.
SCENES = {
    "watchtower": (
        "A single square stone watchtower with a crenellated parapet standing on a low sand ridge",
        "late afternoon sun at 25 degrees raking across the ridge, long shadow falling to the left, "
        "dust haze in the middle distance",
        "shot on a 35mm lens at f/8, eye level from forty metres away, everything in focus, "
        "fine film grain, muted contrast",
    ),
    "desk": (
        "A scuffed wooden desk with an open laptop, a paper cup of Arabic coffee, a folded Absher "
        "form and a pair of reading glasses",
        "soft north window light from the left, one warm desk lamp filling the shadow side",
        "50mm lens at f/2.8, slightly above desk height, shallow focus on the form, "
        "matte paper texture, no screen glare",
    ),
    "majlis": (
        "A Saudi majlis corner: three low cushions, a brass dallah and two finjan cups on a tray, "
        "a closed laptop resting beside them",
        "low warm light from a single wall sconce, deep shadow in the corners",
        "35mm lens at f/2, seated eye level, natural imperfect framing, warm film stock",
    ),
    "phone": (
        "A hand holding a phone at chest height, thumb hovering over a WhatsApp thread in Arabic, "
        "no face and no readable message text",
        "even shade under an awning, one hard highlight on the phone edge",
        "85mm lens at f/2, close crop on the hand and screen edge, fine skin and glass texture",
    ),
    "horizon": (
        "An empty two-lane road cutting through pale sand to a flat horizon with a single power line",
        "first light, sky graduating from bone to faint green, no clouds",
        "24mm lens at f/11, camera 1.2 metres above the road, deep focus, subtle heat shimmer",
    ),
    "city": (
        "A Riyadh skyline at dusk seen from a rooftop: low pale towers, one minaret, a construction crane",
        "blue hour with warm street lights just switching on, dust softening the far towers",
        "70mm lens at f/5.6, rooftop height, compressed perspective, cool-to-warm gradient",
    ),
}

PALETTE = ("palette limited to paper cream, deep palm green and one coral accent; "
           "flat editorial illustration with subtle grain, no gradients, no glow")
NEGATIVES = ("no text, no lettering, no logos, no watermarks, no faces, no hands with five visible "
             "fingers close up, no stock-photo smiles, no neon, no HDR")
COMPOSITION = ("generous empty space on the leading third for a headline, subject off-centre, "
               "horizontal rule calm and level")


def build(scene: str, topic: str) -> str:
    subject, light, lens = SCENES[scene]
    return (f"{subject}. Context: {topic}. "
            f"Light: {light}. Camera: {lens}. "
            f"Style: {PALETTE}. Composition: {COMPOSITION}. Constraints: {NEGATIVES}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", choices=sorted(SCENES), default="watchtower")
    ap.add_argument("--topic", default="Arabic AI in Saudi business")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--print", dest="show", action="store_true")
    a = ap.parse_args()
    if a.seed is not None:
        random.seed(a.seed)
    print(build(a.scene, a.topic))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
