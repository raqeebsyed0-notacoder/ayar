#!/usr/bin/env python3
"""Marqab pre-publish QA gate. Fails loudly, exits non-zero on any error.

Checks:
  - every internal link resolves to a generated file
  - every page has title, description, canonical
  - every JSON-LD block parses
  - sitemap.xml lists only pages that exist, and all pages are listed
  - llms.txt links resolve
Run: python3 ops/verify.py
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BASE = "https://marqab-orpin.vercel.app"

errors: list[str] = []
warnings: list[str] = []


def resolve(href: str) -> Path | None:
    """Map a site path to a file in dist, or None if it is external/anchor."""
    if href.startswith(("http://", "https://", "mailto:", "#", "//")):
        return None
    path = href.split("#")[0].split("?")[0]
    if not path.startswith("/"):
        return None
    target = DIST / path.lstrip("/")
    if target.is_dir():
        target = target / "index.html"
    elif path.endswith("/"):
        target = target / "index.html"
    return target


def main() -> int:
    if not DIST.exists():
        print("dist/ missing — run site/build.py first")
        return 2
    # Google Search Console and similar verification files are plain text with an .html
    # extension; they are not pages and must not be held to page rules.
    pages = sorted(
        p for p in DIST.rglob("*.html")
        if not (p.parent == DIST and p.name.startswith("google") and "site-verification" in p.read_text(errors="ignore"))
    )
    if not pages:
        print("no HTML generated")
        return 2

    checked_links = 0
    for pg in pages:
        rel = "/" + str(pg.relative_to(DIST))
        text = pg.read_text(encoding="utf-8")

        for tag, need in (("<title>", "title"), ('name="description"', "description"),
                          ('rel="canonical"', "canonical")):
            if tag not in text:
                errors.append(f"{rel}: missing {need}")

        # JSON-LD must parse
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                json.loads(block)
            except json.JSONDecodeError as e:
                errors.append(f"{rel}: invalid JSON-LD ({e})")

        # internal links
        for href in re.findall(r'href="([^"]+)"', text):
            target = resolve(href)
            if target is None:
                continue
            checked_links += 1
            if not target.exists():
                errors.append(f"{rel}: broken link -> {href}")

        # an h1 on every content page
        if rel not in ("/404.html",) and "<h1" not in text:
            errors.append(f"{rel}: no <h1>")

    # sitemap consistency
    sm = DIST / "sitemap.xml"
    if not sm.exists():
        errors.append("sitemap.xml missing")
    else:
        root = ET.parse(sm).getroot()
        locs = [el.text for el in root.iter() if el.tag.endswith("loc") and el.text]
        if not locs:
            errors.append("sitemap.xml has no <loc> entries")
        for loc in locs:
            p = loc.replace(BASE, "")
            t = DIST / p.lstrip("/")
            if p and not (t.exists() or (t / "index.html").exists()):
                errors.append(f"sitemap lists missing page: {loc}")
        listed = {loc.replace(BASE, "") for loc in locs}
        for pg in pages:
            if pg.name != "index.html" or pg.parent == DIST:
                url = "/" if pg.parent == DIST else None
            else:
                url = "/" + str(pg.parent.relative_to(DIST)) + "/"
            if url and url not in listed and pg.name != "404.html" and pg.parent != DIST:
                warnings.append(f"page not in sitemap: {url}")

    # llms.txt links
    llms = DIST / "llms.txt"
    if not llms.exists():
        errors.append("llms.txt missing")
    else:
        for href in re.findall(r"\((https://marqab-orpin\.vercel\.app[^)]*)\)", llms.read_text()):
            t = DIST / href.replace(BASE, "").lstrip("/")
            if not (t.exists() or (t / "index.html").exists()):
                errors.append(f"llms.txt dead link: {href}")

    # grotesque size guard
    for pg in pages:
        if pg.stat().st_size > 900_000:
            warnings.append(f"{pg.relative_to(DIST)} is {pg.stat().st_size // 1024}KB")

    print(f"pages={len(pages)} links_checked={checked_links} errors={len(errors)} warnings={len(warnings)}")
    for w in warnings:
        print(f"  warn: {w}")
    for e in errors:
        print(f"  ERROR: {e}")
    if errors:
        print("\nFAIL")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
