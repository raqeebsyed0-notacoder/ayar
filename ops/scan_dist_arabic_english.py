#!/usr/bin/env python3
"""Same English-block check as scan_arabic_english.py, but over the built dist/ tree.

Run before deploying: it names which Arabic routes still print English, grouped by class.
"""
import re, html, pathlib, collections

ROOT = pathlib.Path("/home/euphoria/ayar/dist")
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]{2,}")
ARABIC = re.compile(r"[\u0600-\u06FF]")


def blocks(body: str) -> list[str]:
    body = re.sub(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", body)
    body = re.sub(r"(?is)<br\s*/?>|</(p|div|li|h[1-6]|td|section|article|pre)>", "\n", body)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", body))
    return [" ".join(l.split()) for l in text.split("\n") if len(" ".join(l.split())) >= 18]


total = 0
per_class = collections.Counter()
examples = collections.defaultdict(list)
for f in sorted(ROOT.glob("ar/**/index.html")) + [ROOT / "ar/index.html"]:
    if not f.exists():
        continue
    rel = "/" + str(f.relative_to(ROOT).parent).replace("index.html", "")
    rel = rel.rstrip("/") or "/"
    bad = [b for b in blocks(f.read_text(encoding="utf-8", errors="ignore"))
           if len(LATIN_WORD.findall(b)) >= 4 and not ARABIC.search(b)]
    if bad:
        total += len(bad)
        cls = "prompts" if "/ar/prompts/" in rel + "/" else ("tools" if "/ar/tools/" in rel + "/" else "other")
        per_class[cls] += len(bad)
        if len(examples[cls]) < 3:
            examples[cls].append((rel, bad[0][:110]))

print("English blocks still on Arabic routes:", total)
for cls, n in per_class.most_common():
    print(f"  {cls}: {n}")
    for rel, ex in examples[cls]:
        print(f"     {rel} — {ex}")
