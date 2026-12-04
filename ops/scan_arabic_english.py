#!/usr/bin/env python3
"""Find English sentences sitting inside the Arabic pages of the live site.

Reads the rendered Arabic routes, strips tags, and reports every text block whose letters are
mostly Latin — the thing that should never survive an Arabic page. Prints page, block and the
block's first words, so each one can be fixed at its source.
"""
import re, sys, urllib.request, html, json

BASE = "https://ayar-orpin.vercel.app"
UA = {"User-Agent": "Mozilla/5.0 (compatible; AyarAudit/1.0)"}


def get(path: str) -> str:
    req = urllib.request.Request(BASE + path, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "ignore")


def routes() -> list[str]:
    try:
        sm = get("/sitemap.xml")
        locs = re.findall(r"<loc>([^<]+)</loc>", sm)
        return [u.replace(BASE, "") or "/" for u in locs]
    except Exception as e:
        print("sitemap failed:", e)
        return ["/ar/", "/ar/tools/", "/ar/dialect-gap/", "/ar/method/", "/ar/about/"]


LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]{2,}")
ARABIC = re.compile(r"[\u0600-\u06FF]")


def blocks(body: str) -> list[str]:
    body = re.sub(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", body)
    body = re.sub(r"(?is)<br\s*/?>|</(p|div|li|h[1-6]|td|section|article)>", "\n", body)
    text = re.sub(r"(?s)<[^>]+>", " ", body)
    text = html.unescape(text)
    out = []
    for line in text.split("\n"):
        t = " ".join(line.split())
        if len(t) >= 18:
            out.append(t)
    return out


bad_total = 0
for r in routes():
    if not r.startswith("/ar"):
        continue
    try:
        page = get(r)
    except Exception as e:
        print(f"{r}: FETCH FAILED {e}")
        continue
    offenders = []
    for b in blocks(page):
        latin = LATIN_WORD.findall(b)
        if len(latin) >= 4 and not ARABIC.search(b):
            offenders.append(b[:150])
    if offenders:
        bad_total += len(offenders)
        print(f"\n{r}  —  {len(offenders)} English block(s)")
        for o in offenders[:6]:
            print("   •", o)

print("\nTOTAL English blocks on Arabic routes:", bad_total)
sys.exit(0)
