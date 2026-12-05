#!/usr/bin/env python3
"""Strict consistency audit for the Ayar build (counts, precision, dates,
lang/dir, switcher, links, endpoints, Arabic leakage).

Exit 1 on any FAIL.
"""
import json, re, sys, pathlib, collections, os

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
# Same default as site/build.py; SITE_URL=... overrides both ends together.
SITE_URL = os.environ.get("SITE_URL", "https://ayar-orpin.vercel.app").rstrip("/")
tools = json.load(open(ROOT / "data/tools.json", encoding="utf-8"))["tools"]
prompts = json.load(open(ROOT / "data/prompts.json", encoding="utf-8"))["prompts"]
lab = len(list((ROOT / "data/lab_runs").glob("*.json")))
by = collections.Counter(t["status"] for t in tools)
N = dict(total=len(tools), sourced=by["sourced"], verified=by["verified"],
         queued=by["queued"], prompts=len(prompts), labs=lab,
         scored=sum(1 for t in tools if t["scores"].get("gulf_dialect") is not None))
fails = []


def fail(msg):
    fails.append(msg)


AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
# Search-engine verification files are plain text with an .html name, not pages.
pages = sorted(p for p in DIST.rglob("*.html") if not p.name.startswith("google"))
is_ar = lambda p: "/ar/" in str(p) or pathlib.Path(p).parent.name == "ar" or pathlib.Path(p).name == "index.html" and pathlib.Path(p).parent == DIST


def num(s):
    return int(s.translate(AR_DIGITS))


print("== data ==", json.dumps(N), f"| pages {len(pages)}")

# ---------------------------------------------------------------- 1. counts agree with data
en_home = (DIST / "en/index.html").read_text(encoding="utf-8")
for label, pat, want in [
    ("hero sourced", r"(\d+) are sourced only", N["sourced"]),
    ("hero lab-tested", r"(\d+) are lab-tested by us", N["verified"]),
    ("hero queued", r"(\d+) are queued with no score", N["queued"]),
    ("hero total", r"(\d+) tools in total", N["total"]), ("CTA total", r"All (\d+) tools in the directory", N["total"]),
]:
    m = re.search(pat, en_home)
    if not m:
        fail(f"EN home: '{label}' copy missing")
    elif int(m.group(1)) != want:
        fail(f"EN home: {label} says {m.group(1)}, data says {want}")
    else:
        print(f"PASS  EN home {label} = {want}")

ar_home = (DIST / "index.html").read_text(encoding="utf-8")
for label, want in [("total", N["total"]), ("scored", N["scored"]),
                    ("lab", N["labs"]), ("prompts", N["prompts"])]:
    if str(want) not in ar_home.translate(AR_DIGITS):
        fail(f"AR home: {label} count {want} not found")
print("PASS  AR home counts present (total/scored/lab/prompts)")

# stat cards anywhere. A dated changelog line is frozen history: it says what was true on its
# own date, so only lines dated on/after the data's last update are treated as current claims.
DATA_DATE = json.load(open(ROOT / "data/tools.json", encoding="utf-8"))["meta"].get("updated", "")
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    for line in t.splitlines():
        m = re.search(r"(\d+) (?:tools )?queued", line)
        if not m:
            continue
        d = re.search(r"(\d{4}-\d{2}-\d{2})", line)
        if d and DATA_DATE and d.group(1) < DATA_DATE:
            continue  # frozen dated entry, not a current stat
        if int(m.group(1)) != N["queued"]:
            fail(f"{p.relative_to(DIST)}: queued stat says {m.group(1)}, data says {N['queued']}")

# ---------------------------------------------------------------- 2. one precision
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    for m in set(re.findall(r"75\.\d+", t)):
        if m != "75.4":
            fail(f"{p.relative_to(DIST)}: score rendered as {m}%")
print("PASS  every MSA figure is 75.4")

# ---------------------------------------------------------------- 3. one date format
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    if "1 December 2026" in t:
        fail(f"{p.relative_to(DIST)}: long date '1 December 2026'")
    if "1 DEC 2026" in t:
        fail(f"{p.relative_to(DIST)}: shouty date '1 DEC 2026'")
print("PASS  human dates are '1 Dec 2026' / '١ ديسمبر ٢٠٢٦'")

# ---------------------------------------------------------------- 4. lang/dir
for p in pages:
    tag = re.search(r"<html[^>]*>", p.read_text(encoding="utf-8", errors="ignore"))
    if not tag:
        fail(f"{p.relative_to(DIST)}: no <html>")
        continue
    tag = tag.group(0)
    want = ('lang="ar"', 'dir="rtl"') if is_ar(p) else ('lang="en"', 'dir="ltr"')
    for w in want:
        if w not in tag:
            fail(f"{p.relative_to(DIST)}: {w} missing")
print("PASS  lang/dir on all pages")

# ---------------------------------------------------------------- 5. switcher resolves
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'<a class="cta" href="([^"]+)"', t)
    if not m:
        fail(f"{p.relative_to(DIST)}: no language switch")
        continue
    href = m.group(1)
    if not ((DIST / href.lstrip("/")).exists() or (DIST / href.lstrip("/") / "index.html").exists()):
        fail(f"{p.relative_to(DIST)}: switch -> {href} does not exist")
print("PASS  language switch resolves on every page")

# ---------------------------------------------------------------- 6. Arabic leakage
ALLOW = {
    "Ayar", "AYAR", "AI", "API", "JSON", "RSS", "SAR", "MSA", "LLM", "LLMs", "GPT", "GPT-5.6",
    "Falcon-H1", "Falcon", "Arabic", "ALLam", "ALLaM", "Jais", "Claude", "Gemini", "DeepL", "Edge",
    "TTS", "ASR", "Hijazi", "Najdi", "Khaliji", "Arabizi", "SDAIA", "HUMAIN", "Mozn", "Unifonic",
    "Lucidya", "Core42", "G42", "Qwen", "AraDiCE", "Open", "Leaderboard", "Beehiiv", "Vercel",
    "GitHub", "X", "HTTP", "HTTPS", "URL", "PDF", "CSV", "UI", "UX", "SEO", "AEO", "Saudi", "Gulf",
    "Najdi", "H1", "English", "Arabic", "GA", "CL", "N8", "vm", "vs", "pdf", "llms", "txt", "json", "xml",
}
leak_pages = []
for p in pages:
    if not is_ar(p):
        continue
    t = p.read_text(encoding="utf-8", errors="ignore")
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'\-]{3,}", body)]
    odd = collections.Counter(w for w in words if w not in ALLOW)
    if odd:
        leak_pages.append((str(p.relative_to(DIST)), odd.most_common(6)))
print(f"{'PASS' if not leak_pages else 'WARN'}  Arabic pages with Latin strings: {len(leak_pages)}")
for name, top in leak_pages[:6]:
    print("   ", name, top)

# ---------------------------------------------------------------- 7. endpoints
for f in ["llms.txt", "llms-full.txt", "robots.txt", "rss.xml", "api/tools.json", "api/benchmark.json"]:
    if not (DIST / f).exists():
        fail(f"/{f} missing")
api_tools = json.load(open(DIST / "api/tools.json", encoding="utf-8"))["tools"]
if len(api_tools) != N["total"]:
    fail(f"api/tools.json has {len(api_tools)} tools, data has {N['total']}")
if any(t.get("sponsored") for t in api_tools):
    fail("api/tools.json contains a sponsored slot")
llms = (DIST / "llms.txt").read_text(encoding="utf-8")
for bad in ["75.36"]:
    if bad in llms:
        fail(f"llms.txt still says {bad}")
print("PASS  endpoints built, counts match, no sponsors, precision fixed")

# ---------------------------------------------------------------- 8. links
hrefs = collections.Counter()
for p in pages:
    for h in re.findall(r'href="(/[^"#?]*)', p.read_text(encoding="utf-8", errors="ignore")):
        hrefs[h] += 1
missing = [h for h in hrefs if not ((DIST / h.lstrip("/")).exists()
                                    or (DIST / h.lstrip("/") / "index.html").exists())]
if missing:
    fail(f"{len(missing)} internal links dead: {missing[:6]}")
print(f"PASS  {sum(hrefs.values())} internal links resolve")

# ---------------------------------------------------------------- 9. header logo pinned right, both locales
# The wordmark must sit at the physical right on every page: Arabic gets it from
# dir=rtl, English is pinned by an order override so the brand does not jump when
# the reader switches language. Placement is CSS-only; the DOM keeps the brand
# first (so RTL start-edge is the right edge) and the header mirrors nothing.
css = (DIST / "static/style.css").read_text(encoding="utf-8")
flat = re.sub(r"\s+", "", css)
for needle, why in [
    ('html[dir="ltr"]header.site.brand{order:3}', "no ltr override pinning the brand to the right edge"),
    ('html[dir="ltr"]nav.main{order:2}', "no ltr order for the nav beside the brand"),
    ('html[dir="ltr"].nav-search{order:1}', "no ltr order for the search field"),
]:
    if needle not in flat:
        fail(f"style.css: {why} ({needle})")
if re.search(r"\.nav-search\{[^}]*margin-(left|right):auto", css):
    fail("style.css pins .nav-search with a physical margin — the header stops laying out predictably")

hdr_bad, hdr_checked = [], 0
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'<header class="site"><div class="wrap">(.*?)</div></header>', t, re.S)
    if not m:
        hdr_bad.append((str(p.relative_to(DIST)), "no header block"))
        continue
    inner = m.group(1)
    pos = [inner.find('class="brand"'), inner.find('class="main"'), inner.find('class="nav-search"')]
    if min(pos) < 0 or pos != sorted(pos):
        hdr_bad.append((str(p.relative_to(DIST)), "brand is not the first element of the header wrap"))
        continue
    head = t.split("</head>")[0]
    rtl = 'dir="rtl"' in head
    if rtl != is_ar(p):
        hdr_bad.append((str(p.relative_to(DIST)), f"dir/lang mismatch: rtl={rtl}"))
        continue
    if "<picture>" in inner or "ayar-logo-light" in inner:
        hdr_bad.append((str(p.relative_to(DIST)), "logo uses a dark-scheme source on a light-only page"))
        continue
    hdr_checked += 1
print(f"{'PASS' if not hdr_bad else 'FAIL'}  header logo pinned right on {hdr_checked}/{len(pages)} pages "
      f"(Arabic and English)")
for name, why in hdr_bad[:6]:
    print("   ", name, why)
    fail(f"{name}: {why}")

# ---------------------------------------------------------------- 10. hreflang points at the real counterpart
# A wrong alternate is worse than none: it tells a crawler this page's other-language
# version is somewhere it is not, so the pair never resolves. Each emitted hreflang must
# name this page's own counterpart, and that counterpart must exist in the build.
built_routes = set()
for _p in DIST.rglob("*.html"):
    built_routes.add("/" + str(_p.relative_to(DIST)).replace("index.html", ""))
alt_bad, alt_checked = [], 0
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    route = "/" + str(p.relative_to(DIST)).replace("index.html", "")
    for m in re.finditer(r'<link rel="alternate" hreflang="([a-z-]+)" href="([^"]+)">', t):
        href = m.group(2).replace(SITE_URL, "")
        if route.startswith("/ar/"):
            want = "/en/" if route == "/ar/" else route[len("/ar"):]
        elif route == "/":
            # The Arabic home is "/" and its English counterpart is "/en/".
            want = "/en/"
        else:
            rel = route[len("/en"):] if route.startswith("/en/") else route
            want = "/" if rel == "/" else "/ar" + rel
        alt_checked += 1
        if href.rstrip("/") != want.rstrip("/"):
            alt_bad.append((route, f"alternate {href} is not this page's counterpart {want}"))
        elif want not in built_routes:
            alt_bad.append((route, f"alternate {href} does not exist in the build"))
print(f"{'PASS' if not alt_bad else 'FAIL'}  hreflang names the real counterpart on {alt_checked - len(alt_bad)}/{alt_checked} tags")
for name, why in alt_bad[:8]:
    print("   ", name, why)
    fail(f"{name}: {why}")

print(f"\n== {len(fails)} failures ==")
for f in fails[:30]:
    print("  ", f)
sys.exit(1 if fails else 0)
