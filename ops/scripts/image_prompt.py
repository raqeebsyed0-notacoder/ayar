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
        "A scuffed wooden desk with an open laptop, a paper cup of Arabic coffee, a folded form "
        "with blank and out-of-focus print, and a pair of reading glasses",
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


# Five concepts, in the God of Prompt shape (title, visual elements, headline) — pick one, then
# expand it into a production prompt. One accent per image; the headline is set later, never baked in.
CONCEPTS = {
    1: ("The gap", "watchtower",
        "tower on a ridge with the town far behind it: the distance is the message",
        "Nothing clears 60% on the Arabic customers actually speak"),
    2: ("The paperwork", "desk",
        "Absher form, coffee cup, glasses, laptop pushed aside: the work is Arabic before it is AI",
        "The model reads MSA. The customer writes Najdi"),
    3: ("The thread", "phone",
        "phone at chest height, WhatsApp thread unreadable, thumb mid-scroll",
        "One reply in the wrong register loses the customer"),
    4: ("The long road", "horizon",
        "empty road to a flat horizon and a single power line",
        "The leaderboard ends here. The market does not"),
    5: ("After hours", "city",
        "Riyadh rooftop at dusk, one minaret, one crane, lights just on",
        "Tested on the Arabic your customers actually type"),
}


def concepts(topic: str) -> str:
    lines = [f"# Image concepts for: {topic}"]
    for i, (title, scene, comp, head) in CONCEPTS.items():
        lines.append(f"{i}. {title}  (scene: {scene})")
        lines.append(f"   Visual: {comp}")
        lines.append(f"   Headline to set over it: {head}")
    lines.append("")
    lines.append("Expand one: --scene <scene> --concept <n> --topic \"...\"")
    return "\n".join(lines)


PALETTE = ("palette limited to paper cream, deep palm green and one coral accent; "
           "flat editorial illustration with subtle grain, no gradients, no glow")
NEGATIVES = ("no legible text anywhere, no printed paragraphs, no fake lettering on documents, "
             "no invented logos or seals, no watermarks, no faces, no hands in close-up, "
             "no stock-photo smiles, no neon, no HDR")
COMPOSITION = ("one third of the frame deliberately empty and low-detail for a headline, "
               "subject off-centre, horizon level")


def build(scene: str, topic: str, concept: int | None = None) -> str:
    subject, light, lens = SCENES[scene]
    if concept and concept in CONCEPTS:
        _, _, comp, _ = CONCEPTS[concept]
        topic = f"{topic}. Concept: {comp}"
    return (f"{subject}. Context: {topic}. "
            f"Light: {light}. Camera: {lens}. "
            f"Style: {PALETTE}. Composition: {COMPOSITION}. Constraints: {NEGATIVES}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", choices=sorted(SCENES), default="watchtower")
    ap.add_argument("--topic", default="Arabic AI in Saudi business")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--print", dest="show", action="store_true")
    ap.add_argument("--concepts", action="store_true", help="list five concepts instead of a prompt")
    ap.add_argument("--concept", type=int, choices=sorted(CONCEPTS))
    a = ap.parse_args()
    if a.seed is not None:
        random.seed(a.seed)
    if a.concepts:
        print(concepts(a.topic))
        return 0
    print(build(a.scene, a.topic, a.concept))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
