#!/usr/bin/env python3
"""SEO/AEO audit for the live Marqab site.

Checks 12 key routes for: title length + uniqueness, meta description length,
single h1, canonical, hreflang pair, JSON-LD validity. Also llms.txt / rss.xml.

Usage: python3 ops/scripts/seo_audit.py [--base URL]
Prints a table and a JSON blob at the end. Exit 0 always (report tool).
"""
import argparse
import json
import re
import sys
import urllib.request

BASE = "https://marqab-orpin.vercel.app"

ROUTES = [
    "/",
    "/en/",
    "/tools/",
    "/tools/falcon-h1-arabic/",
    "/benchmark/",
    "/prompts/",
    "/prompts/whatsapp-customer-reply-najdi/",
    "/context/",
    "/context/absher/",
    "/lab/",
    "/methodology/",
    "/ar/",
]

TITLE_MAX = 65
TITLE_MIN = 30
DESC_MIN = 110
DESC_MAX = 160


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "MarqabSEOAudit/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def attr(tag, name):
    m = re.search(r'%s\s*=\s*["\']([^"\']*)["\']' % re.escape(name), tag, re.I)
    return m.group(1) if m else None


def audit_route(base, route):
    url = base.rstrip("/") + route
    out = {"route": route, "url": url, "problems": []}
    try:
        status, html = fetch(url)
    except Exception as e:
        out["status"] = "ERR"
        out["problems"].append("fetch failed: %s" % e)
        return out
    out["status"] = status
    if status != 200:
        out["problems"].append("HTTP %s" % status)

    # title
    titles = re.findall(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    title = titles[0].strip() if titles else ""
    out["title"] = title
    out["title_len"] = len(title)
    if len(titles) > 1:
        out["problems"].append("multiple <title> tags (%d)" % len(titles))
    if not title:
        out["problems"].append("no title")
    elif not (TITLE_MIN <= len(title) <= TITLE_MAX):
        out["problems"].append("title length %d outside %d-%d" % (len(title), TITLE_MIN, TITLE_MAX))

    # meta description
    desc = None
    for tag in re.findall(r"<meta\b[^>]*>", html, re.I):
        if (attr(tag, "name") or "").lower() == "description":
            desc = attr(tag, "content")
            break
    out["desc"] = desc
    out["desc_len"] = len(desc) if desc else 0
    if not desc:
        out["problems"].append("no meta description")
    elif not (DESC_MIN <= len(desc) <= DESC_MAX):
        out["problems"].append("desc length %d outside %d-%d" % (len(desc), DESC_MIN, DESC_MAX))

    # single h1
    h1s = re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)
    out["h1_count"] = len(h1s)
    out["h1"] = re.sub(r"<[^>]+>", "", h1s[0]).strip() if h1s else ""
    if len(h1s) != 1:
        out["problems"].append("h1 count = %d" % len(h1s))

    # canonical
    canon = None
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        if (attr(tag, "rel") or "").lower() == "canonical":
            canon = attr(tag, "href")
            break
    out["canonical"] = canon
    if not canon:
        out["problems"].append("no canonical")
    elif canon.rstrip("/") != url.rstrip("/") and canon.rstrip("/") + "/" != url.rstrip("/"):
        out["problems"].append("canonical mismatch: %s vs %s" % (canon, url))

    # hreflang
    alts = {}
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        if (attr(tag, "rel") or "").lower() == "alternate":
            lang = attr(tag, "hreflang")
            href = attr(tag, "href")
            if lang:
                alts[lang.lower()] = href
    out["hreflang"] = alts
    has_en = "en" in alts or "en-sa" in alts
    has_ar = "ar" in alts or "ar-sa" in alts
    if not (has_en and has_ar):
        out["problems"].append("hreflang pair incomplete: %s" % sorted(alts))

    # JSON-LD
    blocks = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.S | re.I)
    out["jsonld_count"] = len(blocks)
    types = []
    bad = []
    for i, b in enumerate(blocks):
        try:
            data = json.loads(b.strip())
            if isinstance(data, dict):
                types.append(data.get("@type"))
                if "@context" not in data:
                    bad.append("block %d missing @context" % i)
            elif isinstance(data, list):
                for d in data:
                    if isinstance(d, dict):
                        types.append(d.get("@type"))
                        if "@context" not in d:
                            bad.append("block %d missing @context" % i)
            else:
                bad.append("block %d not an object" % i)
        except Exception as e:
            bad.append("block %d invalid JSON: %s" % (i, str(e)[:80]))
    out["jsonld_types"] = types
    if not blocks:
        out["problems"].append("no JSON-LD")
    out["problems"].extend(bad)

    # internal link count
    links = re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\']', html, re.I)
    out["internal_links"] = len([l for l in links if l.startswith("/") or l.startswith(base)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    results = [audit_route(args.base, r) for r in ROUTES]

    # duplicate titles
    seen = {}
    for r in results:
        t = r.get("title")
        if t:
            seen.setdefault(t, []).append(r["route"])
    for t, routes in seen.items():
        if len(routes) > 1:
            for rt in routes:
                for r in results:
                    if r["route"] == rt:
                        r["problems"].append("duplicate title shared with %s" % ", ".join(x for x in routes if x != rt))

    # llms.txt / rss.xml
    feeds = {}
    for path in ("/llms.txt", "/rss.xml"):
        try:
            st, body = fetch(args.base.rstrip("/") + path)
            feeds[path] = {"status": st, "len": len(body), "head": body[:200]}
        except Exception as e:
            feeds[path] = {"status": "ERR", "error": str(e)}

    if args.json:
        print(json.dumps({"routes": results, "feeds": feeds}, indent=2, ensure_ascii=False))
        return 0

    print("%-42s %5s %4s %3s %3s %4s %s" % ("ROUTE", "TITLE", "H1", "CAN", "ALT", "LD", "PROBLEMS"))
    for r in results:
        print("%-42s %5s %4s %3s %3s %4s %s" % (
            r["route"],
            r.get("title_len", "-"),
            r.get("h1_count", "-"),
            "y" if r.get("canonical") else "N",
            len(r.get("hreflang") or {}),
            r.get("jsonld_count", "-"),
            "; ".join(r["problems"]) if r["problems"] else "ok",
        ))
    print()
    for p, f in feeds.items():
        print("%-10s %s len=%s" % (p, f.get("status"), f.get("len")))
    bad = [r for r in results if r["problems"]]
    print("\n%d/%d routes have problems" % (len(bad), len(results)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
