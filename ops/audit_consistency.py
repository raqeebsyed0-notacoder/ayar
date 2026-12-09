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
EN_PAGES = {
    "/en/": "/", "/en/tools/": "/tools/", "/en/use-cases/": "/use-cases/",
    "/en/guides/": "/guides/", "/en/careers/": "/careers/",
    "/en/local/": "/local/", "/en/methodology/": "/methodology/",
}


def _route_of(p) -> str:
    return "/" + str(pathlib.Path(p).relative_to(DIST)).replace("index.html", "")


def is_ar(p) -> bool:
    # Arabic is canonical at root; English is only the 7 pages under /en/.
    r = _route_of(p)
    return r != "/404.html" and not r.startswith("/en/")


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

# ------------------------------------------------------- 5. switcher resolves (exactly one)
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    toggles = re.findall(r'<a[^>]*class="lang-toggle"[^>]*href="([^"]+)"', t)
    if not toggles:
        fail(f"{p.relative_to(DIST)}: no language switch")
        continue
    if len(toggles) > 1:
        fail(f"{p.relative_to(DIST)}: {len(toggles)} language switches — one control per page")
        continue
    href = toggles[0]
    if not ((DIST / href.lstrip("/")).exists() or (DIST / href.lstrip("/") / "index.html").exists()):
        fail(f"{p.relative_to(DIST)}: switch -> {href} does not exist")
    if href.rstrip("/") == ("/" + str(p.relative_to(DIST)).replace("index.html", "")).rstrip("/"):
        fail(f"{p.relative_to(DIST)}: switch -> itself")
print("PASS  one language switch per page, and it resolves")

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

# ---------------------------------------------------------------- 10. hreflang under Arabic-at-root
# Arabic pages: ar (self) + x-default (self), plus en when an English counterpart exists.
# The 7 English pages: en (self) + ar (Arabic counterpart) + x-default (counterpart).
built_routes = set()
for _p in DIST.rglob("*.html"):
    built_routes.add("/" + str(_p.relative_to(DIST)).replace("index.html", ""))
alt_bad, alt_checked = [], 0
for p in pages:
    t = p.read_text(encoding="utf-8", errors="ignore")
    route = _route_of(p)
    if route == "/404.html":
        continue
    tags = {m.group(1): m.group(2).replace(SITE_URL, "")
            for m in re.finditer(r'<link rel="alternate" hreflang="([a-z-]+)" href="([^"]+)">', t)}
    alt_checked += len(tags)
    if route in EN_PAGES:
        want = {"en": route.rstrip("/"), "ar": EN_PAGES[route].rstrip("/") or "/",
                "x-default": EN_PAGES[route].rstrip("/") or "/"}
        # "/" rstrip is "" -> normalise both sides by stripping trailing slash.
        norm = {k: (v.rstrip("/") or "/") for k, v in tags.items()}
        want_n = {k: (v.rstrip("/") or "/") for k, v in want.items()}
        if norm != want_n:
            alt_bad.append((route, f"hreflang {norm} != expected {want_n}"))
        if EN_PAGES[route] not in built_routes and route not in built_routes:
            alt_bad.append((route, "Arabic counterpart does not exist in the build"))
    else:
        # Arabic page: self tags, plus en when an English counterpart exists.
        want = {"ar": route.rstrip("/") or "/", "x-default": route.rstrip("/") or "/"}
        if route == "/":
            en_route = "/en/"
        else:
            en_route = "/en/" + route.lstrip("/")
        if en_route in built_routes:
            want["en"] = en_route.rstrip("/")
        norm = {k: (v.rstrip("/") or "/") for k, v in tags.items()}
        want_n = {k: (v.rstrip("/") or "/") for k, v in want.items()}
        if norm != want_n:
            alt_bad.append((route, f"hreflang {norm} != expected {want_n}"))
print(f"{'PASS' if not alt_bad else 'FAIL'}  hreflang follows Arabic-at-root rules on {alt_checked - len(alt_bad)}/{alt_checked} tags")
for name, why in alt_bad[:8]:
    print("   ", name, why)
    fail(f"{name}: {why}")

# ---------------------------------------------------------------- 11. L1 architecture: hubs, nav, job block, English set
en_routes = sorted(r for r in built_routes if r.startswith("/en/"))
if en_routes != sorted(EN_PAGES):
    fail(f"English set {en_routes} != expected {sorted(EN_PAGES)}")
else:
    print(f"PASS  English set is exactly the 7 pages {en_routes}")
if any(r == "/ar/" or r.startswith("/ar/") for r in built_routes):
    fail("dist still contains /ar/ pages")
else:
    print("PASS  no /ar/ pages in dist")
for hub in ("/tools/", "/use-cases/", "/guides/", "/careers/", "/local/"):
    hp = DIST / hub.lstrip("/") / "index.html"
    if not hp.exists():
        fail(f"hub {hub} missing")
    elif 'class="crumbs"' not in hp.read_text(encoding="utf-8"):
        fail(f"hub {hub} has no breadcrumbs")
print("PASS  five Arabic hubs exist with breadcrumbs")
_nav = re.search(r'<nav class="main">(.*?)</nav>', ar_home, re.S)
_nav_labels = re.findall(r"<a [^>]*>([^<]+)</a>", _nav.group(1)) if _nav else []
for want_label in ("أدوات", "حالات الاستخدام", "أدلة", "المسارات المهنية", "المدن"):
    if want_label not in _nav_labels:
        fail(f"Arabic nav label {want_label!r} missing from {_nav_labels}")
if _nav_labels[:5] != ["أدوات", "حالات الاستخدام", "أدلة", "المسارات المهنية", "المدن"]:
    fail(f"Arabic nav first five labels out of order: {_nav_labels[:5]}")
else:
    print("PASS  Arabic nav labels in order")
if "ابدأ من مهمتك" not in ar_home:
    fail("Arabic home job block ابدأ من مهمتك missing")
for href in ("/context/absher/", "/context/qiwa/", "/guides/transfer-sponsorship/", "/guides/salary-gosi/", "/local/riyadh/"):
    if f'href="{href}"' not in ar_home:
        fail(f"job block link {href} missing on Arabic home")
print("PASS  job block present with its five links")

print(f"\n== {len(fails)} failures ==")
for f in fails[:30]:
    print("  ", f)
sys.exit(1 if fails else 0)
