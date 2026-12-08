#!/usr/bin/env python3
"""Ayar orphan-page checker: HTML pages with zero inbound internal links.

Crawls dist HTML, builds the internal-link graph (same-site <a href> only;
self-links and external/mailto/tel/javascript/fragment links do not count),
and lists pages with no inbound link from any *other* page.

Documented exclusions (not counted as orphans): /404.html only.

Run (against the snapshot copy, like a11y_audit.py):
    cp -a dist /opt/data/cache/scratch/dist-a11y-snapshot
    python3 ops/orphan_check.py
    python3 ops/orphan_check.py --plant   # self-test: temp orphan fixture must be detected

Exit: normal mode 0 = no orphans (excluding documented exclusions), 1 = orphans.
--plant mode 0 = planted fixture was detected as an orphan, 1 = assertion failed.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = Path("/opt/data/cache/scratch/dist-a11y-snapshot")
EXCLUDED = {"/404.html"}  # documented exclusions
VERIFICATION_RE = re.compile(r"^/google[0-9a-f]+\.html$")  # search-console verification files, intentionally unlinked
PLANT_PATH = "/__plant_orphan__/"
SKIP_SCHEMES = {"mailto", "tel", "javascript", "data", "sms", "blob"}


def default_dist() -> Path:
    return REPO_ROOT / "dist"


def page_url_path(html_rel: str) -> str:
    if html_rel == "index.html":
        return "/"
    if html_rel.endswith("/index.html"):
        return "/" + html_rel[: -len("index.html")]
    return "/" + html_rel


class HrefParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for name, value in attrs:
                if name == "href" and value is not None:
                    self.hrefs.append(value)


def resolve_internal(source_url: str, href: str) -> str | None:
    """Return the normalized same-site target path, or None if not internal."""
    href = href.strip()
    if not href or href.startswith("#"):
        return None
    parsed = urlparse(href)
    if parsed.scheme in SKIP_SCHEMES:
        return None
    if parsed.scheme in ("http", "https"):
        if parsed.netloc not in ("127.0.0.1", "localhost"):
            return None  # external host
        path = parsed.path
    elif parsed.scheme:
        return None
    else:
        path = parsed.path
        if not path:
            return None  # query/fragment-only link
        if not path.startswith("/"):
            path = urljoin(source_url, path)
    return unquote(path) or None


def canonical(path: str) -> str:
    if path.endswith("/index.html"):
        return path[: -len("index.html")] or "/"
    return path


def build_aliases(pages: list[str]) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for p in pages:
        aliases[p] = p
        aliases[canonical(p)] = p
        if p.endswith("/"):
            aliases[p + "index.html"] = p
            stripped = p.rstrip("/")
            if stripped:
                aliases[stripped] = p
    return aliases


def find_orphans(dist: Path) -> tuple[list[str], list[str]]:
    """Return (orphans, excluded_present), both sorted page URL paths."""
    pages: list[str] = []
    files: dict[str, Path] = {}
    for html in sorted(dist.rglob("*.html")):
        rel = html.relative_to(dist).as_posix()
        url = page_url_path(rel)
        pages.append(url)
        files[url] = html

    aliases = build_aliases(pages)
    inbound: dict[str, int] = {p: 0 for p in pages}
    for source_url, html_path in files.items():
        parser = HrefParser()
        try:
            parser.feed(html_path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        for href in parser.hrefs:
            target_path = resolve_internal(source_url, href)
            if target_path is None:
                continue
            target = aliases.get(target_path) or aliases.get(canonical(target_path))
            if target is None or target == source_url:
                continue  # unknown target, or self-link (does not count)
            inbound[target] += 1

    orphans = sorted(p for p in pages if inbound[p] == 0 and p not in EXCLUDED and not VERIFICATION_RE.match(p))
    excluded_present = sorted(p for p in pages if inbound[p] == 0 and (p in EXCLUDED or VERIFICATION_RE.match(p)))
    return orphans, excluded_present


def run_plant(dist: Path) -> int:
    tmp = Path(tempfile.mkdtemp(prefix="orphan-plant-"))
    try:
        plant_root = tmp / "dist"
        shutil.copytree(dist, plant_root)
        fixture = plant_root / "__plant_orphan__" / "index.html"
        fixture.parent.mkdir(parents=True, exist_ok=True)
        fixture.write_text(
            "<!doctype html><html lang=\"en\"><head><title>plant</title></head>"
            "<body>planted orphan fixture</body></html>\n", encoding="utf-8")
        orphans, excluded = find_orphans(plant_root)
        detected = PLANT_PATH in orphans
        print(f"plant: created temporary orphan fixture {PLANT_PATH} (in a temp copy; real dist untouched)")
        print(f"plant: detected={detected} orphans={len(orphans)} excluded_present={excluded}")
        for p in orphans:
            print(f"  orphan {p}")
        if detected:
            print("plant: PASS (fixture detected as orphan)")
            return 0
        print("plant: FAIL (fixture NOT detected as orphan)", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "Ayar orphan check").splitlines()[0])
    ap.add_argument("--dist", default=None,
                    help="directory to crawl (default: snapshot copy if present, else repo dist)")
    ap.add_argument("--plant", action="store_true",
                    help="create a temporary orphan fixture in a temp copy and assert detection")
    args = ap.parse_args(argv)

    dist = Path(args.dist) if args.dist else default_dist()
    if not dist.is_dir():
        print(f"error: dist dir not found: {dist}", file=sys.stderr)
        return 1

    if args.plant:
        return run_plant(dist)

    orphans, excluded = find_orphans(dist)
    print(f"orphan check: dist={dist}")
    print(f"excluded (documented, present with zero inbound): {excluded or '(none)'}")
    if orphans:
        print(f"orphans ({len(orphans)}):")
        for p in orphans:
            print(f"  {p}")
        return 1
    print("orphans (0): none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
