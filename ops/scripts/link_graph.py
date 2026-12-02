#!/usr/bin/env python3
"""Internal-link graph audit over the built dist tree.

Reports: orphan pages (no inbound internal link), tool pages not reachable
from /tools/, benchmark linked from home, and dead internal targets.
"""
import os
import re
import sys
from collections import defaultdict

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "dist")


def route_of(path):
    rel = os.path.relpath(path, DIST).replace(os.sep, "/")
    if rel.endswith("/index.html"):
        rel = rel[: -len("index.html")]
    elif rel == "index.html":
        rel = ""
    return "/" + rel


def main():
    pages = {}
    for root, _, files in os.walk(DIST):
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(root, f)
                pages[route_of(p)] = p

    inbound = defaultdict(set)
    outbound = {}
    dead = defaultdict(set)
    for route, path in pages.items():
        html = open(path, encoding="utf-8", errors="replace").read()
        hrefs = re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\']', html, re.I)
        outs = set()
        for h in hrefs:
            if h.startswith("http") or h.startswith("mailto") or h.startswith("#"):
                continue
            if not h.startswith("/"):
                continue
            target = h.split("#")[0].split("?")[0]
            if re.search(r"\.[a-z0-9]{2,5}$", target):
                continue  # file asset (llms.txt, rss.xml, images) — not a page route
            if not target.endswith("/"):
                target = target + "/"
            outs.add(target)
            if target in pages:
                inbound[target].add(route)
            else:
                dead[route].add(target)
        outbound[route] = outs

    # hide paginated/utility routes from the orphan report
    skip = {"/corrections/", "/sponsor/one-pager/", "/submit/"}
    orphans = sorted(r for r in pages if r not in skip and not inbound[r])
    print("PAGES: %d   DEAD TARGETS: %d routes" % (len(pages), len(dead)))
    print("\nORPHANS (no inbound internal link):")
    for o in orphans:
        print("  ", o)
    if not orphans:
        print("   none")
    print("\nDEAD TARGETS:")
    for r in sorted(dead):
        print("  %s -> %s" % (r, sorted(dead[r])))
    if not dead:
        print("   none")

    print("\nTOOLS INDEX COVERAGE:")
    tools = sorted(r for r in pages if r.startswith("/tools/") and r != "/tools/")
    idx = outbound.get("/tools/", set())
    missing = [t for t in tools if t not in idx]
    print("   %d/%d tool pages linked from /tools/" % (len(tools) - len(missing), len(tools)))
    for m in missing:
        print("    MISSING:", m)

    def home_has(target):
        # the Arabic home (/) links the Arabic cluster, the English mirror (/en/) the English one
        return target in outbound.get("/", set()) or target in outbound.get("/en/", set()) \
            or target in outbound.get("/ar/", set())

    print("\nHOME LINKS BENCHMARK:", home_has("/benchmark/") or home_has("/ar/benchmark/"))
    print("HOME LINKS PROMPTS:", home_has("/prompts/") or home_has("/ar/prompts/"))
    print("HOME LINKS LAB:", home_has("/lab/"))
    print("BENCHMARK LINKED FROM (count): %d" % len(inbound.get("/benchmark/", set())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
