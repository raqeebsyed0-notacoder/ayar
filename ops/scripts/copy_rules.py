"""One place for Ayar's published-copy rules, shared by every publisher.

Three paths can put text in front of a reader:
  ops/scripts/postiz_publish.py  (Postiz: X, Instagram, Facebook, LinkedIn)
  ops/scripts/linkedin_bot.py    (LinkedIn through the browser)
  ops/scripts/ayar_reddit.py     (Reddit)

If the rule lives in one of them, the other two drift and a dash or a half-built
card ships through whichever path skipped the check. So the rules live here and
every publisher calls them.

Founder rule: no dash used as punctuation, no placeholder in a post, and Arabic
and English ship as separate stacks.

Why each rule is narrow (learned the hard way, see the independent review of
commit 998fc5e):
  - a dash counts only when a word sits on each side; "48%–93%" is a range and a
    dash inside a quotation is not punctuation
  - a markdown bullet ("- item" at the line start) is not a spaced hyphen
  - "None" and "undefined" are ordinary English, not placeholders
  - an asset with no language sibling at all (logo, footer, test render) is not a
    card pair; videos are single-language by design
"""
import re
from pathlib import Path

SPACED_DASH = re.compile(r"\s[\u2013\u2014]\s")
SPACED_HYPHEN = re.compile(r"(?<=\w)\s+-\s+(?=\w)")
PLACEHOLDER = re.compile(r"(\bTODO\b|\bFIXME\b|\[insert|lorem ipsum|%\w+TOKEN%)")
CARD_DIRS = ("out", "reels", "footer")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg")


def style_violations(text: str) -> list:
    """Reasons this copy must not publish. Empty list means it passes."""
    problems = []
    dashes = len(SPACED_DASH.findall(text or ""))
    if dashes:
        problems.append(
            f"dash used as punctuation x{dashes} (use a comma, full stop or line break)")
    hyphens = len(SPACED_HYPHEN.findall(text or ""))
    if hyphens:
        problems.append(f"spaced hyphen x{hyphens}")
    placeholder = PLACEHOLDER.search(text or "")
    if placeholder:
        problems.append(f"placeholder {placeholder.group(0)!r} left in the copy")
    return problems


def language_pair_gap(media_items: list) -> list:
    """Cards that are missing their other language. Empty list means they pass."""
    gaps = []
    for item in media_items or []:
        path = Path(item)
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        parts = path.resolve().parts if path.exists() else path.parts
        if not any(d in parts for d in CARD_DIRS):
            continue
        stem = path.stem
        base = stem[:-3] if stem.endswith(("-en", "-ar")) else stem
        en = path.with_name(base + "-en" + path.suffix)
        ar = path.with_name(base + "-ar" + path.suffix)
        plain = path.with_name(base + path.suffix)
        if stem.endswith(("-en", "-ar")):
            if not en.exists():
                gaps.append(f"{stem} has no English file ({base}-en{path.suffix})")
            elif not (ar.exists() or plain.exists()):
                gaps.append(f"{stem} has no Arabic file ({base}-ar{path.suffix})")
        elif en.exists() or ar.exists():
            continue   # unsuffixed file is the other half of the sibling that exists
    return gaps
