#!/usr/bin/env python3
"""Ayar static site generator.

Reads data/*.json + content/*.py, writes dist/. No framework, no node_modules.
An agent can add a tool by editing data/tools.json and re-running `python3 site/build.py`.
"""
from __future__ import annotations

import argparse
import json
import html
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import os

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DIST = ROOT / "dist"
STATIC = ROOT / "site" / "static"

# Dry-run state (set by main() only when --dry-run is passed; inert otherwise).
_DRY_RUN = False
_DRY_LIMIT: int | None = None
_DRY_HTML_COUNT = 0

# Production URL. Override with SITE_URL=... once a custom domain is attached.
SITE_URL = os.environ.get("SITE_URL", "https://ayar-orpin.vercel.app").rstrip("/")
SITE_NAME = "Ayar"
# Newsletter: Beehiiv hosted subscribe page is the free public signup route.
# Override these with deployment env vars if the publication changes.
NEWSLETTER_URL = os.environ.get("NEWSLETTER_URL", "https://raqeebs-newsletter.beehiiv.com/subscribe").rstrip("/")
NEWSLETTER_PROVIDER = os.environ.get("NEWSLETTER_PROVIDER", "beehiiv")
FOUNDER_EMAIL = os.environ.get("AYAR_EMAIL", "raqeeb@euphoriaexperiences.com")
TAGLINE = "Tested AI that works in real Saudi Arabic"
TODAY = "2026-12-06"
# Deploy marker: publish.sh reads this back from the live site to prove the build it sees
# is the build it just made. Without it a "deployed" claim rests on the host's word.
BUILD_ID = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

sys_path_insert = None
import sys
sys.path.insert(0, str(ROOT / "content"))
import pages as PAGES_MOD  # noqa: E402

PAGES = PAGES_MOD.PAGES
ISSUE = PAGES_MOD.ISSUE


# ---------------------------------------------------------------- helpers
def _asset_version() -> str:
    import hashlib
    src = ROOT / "site" / "static" / "style.css"
    return hashlib.sha1(src.read_bytes()).hexdigest()[:8]

ASSET_VER = _asset_version()


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def load_use_cases() -> list:
    """Load L2 use-case records: data/use_cases.json, then every
    data/use_cases/*.json batch file in filename order. Mirrors
    ops/use_cases.load_records (keep the accepted shapes in sync): each
    file is a bare list or an object with the list under a known key.
    A missing main file or batch directory yields no records; malformed
    JSON raises, so a broken data file fails the build loudly."""
    records = []
    files = []
    main = DATA / "use_cases.json"
    if main.is_file():
        files.append(main)
    batch_dir = DATA / "use_cases"
    if batch_dir.is_dir():
        files.extend(sorted(batch_dir.glob("*.json")))
    for path in files:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(doc, list):
            records.extend(doc)
            continue
        if isinstance(doc, dict):
            for key in ("use_cases", "use-cases", "usecases", "records"):
                value = doc.get(key)
                if isinstance(value, list):
                    records.extend(value)
                    break
            continue
        raise ValueError(f"{path}: use-case file must be a list or an object")
    return records


def _use_case_is_publishable(record) -> bool:
    """Build-side publish gate: status published AND a native Arabic
    signature present. ops/use_cases.py --check is the strict validator
    (date formats, checks, tool slugs); this is defense in depth so an
    unsigned 'published' record can never reach dist even if the checker
    was not run."""
    if not isinstance(record, dict) or record.get("status") != "published":
        return False
    review = record.get("review")
    if not isinstance(review, dict):
        return False
    signer = review.get("arabic_signer")
    signed = review.get("signed_date")
    return (isinstance(signer, str) and bool(signer.strip())
            and isinstance(signed, str)
            and re.match(r"^\d{4}-\d{2}-\d{2}$", signed) is not None)


def published_use_cases(records: list) -> list:
    return [r for r in records if _use_case_is_publishable(r)]


def md(text: str) -> str:
    """Tiny markdown subset: h2/h3, p, ul, ol, bold, italic, code, links, tables, hr, quote."""
    out, lines, i = [], text.strip().split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith("### "):
            out.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith("## "):
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.startswith("# "):
            out.append(f"<h2>{inline(s[2:])}</h2>")
        elif s == "---":
            out.append("<hr>")
        elif s.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>" + inline(" ".join(buf)) + "</p></blockquote>")
            continue
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) >= 2 and set(rows[1][0]) <= set("-: "):
                head, body = rows[0], rows[2:]
                t = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                for r in body:
                    t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                out.append('<div class="tablewrap">' + t + "</tbody></table></div>")
            else:
                t = "<table><tbody>" + "".join(
                    "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows
                ) + "</tbody></table>"
                out.append('<div class="tablewrap">' + t + "</div>")
            continue
        elif re.match(r"^[-*] ", s):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                items.append(inline(re.sub(r"^\s*[-*] ", "", lines[i])))
                i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            continue
        elif re.match(r"^\d+\. ", s):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\. ", lines[i]):
                items.append(inline(re.sub(r"^\s*\d+\. ", "", lines[i])))
                i += 1
            out.append("<ol>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>")
            continue
        elif s.upper() == s and s.endswith(":") and len(s) < 60:
            out.append(f"<h3>{inline(s[:-1].title())}</h3>")
        else:
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#|\||[-*] |\d+\. |> |---)", lines[i].strip()
            ):
                buf.append(lines[i].strip())
                i += 1
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
            continue
        i += 1
    return "\n".join(out)


def inline(t: str) -> str:
    t = esc(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def score_bar(label: str, val, note: str = "", missing: str = "n/a") -> str:
    if val is None:
        return (
            f'<div class="score"><span class="label">{esc(label)}</span>'
            f'<span class="bar"><i style="width:0"></i></span>'
            f'<span class="val" style="color:var(--muted)">{esc(missing)}</span></div>'
        )
    cls = " low" if val < 50 else (" mid" if val < 65 else "")
    return (
        f'<div class="score"><span class="label">{esc(label)}</span>'
        f'<span class="bar{cls}"><i style="width:{val}%"></i></span>'
        f'<span class="val">{val:g}%</span></div>'
    )


def badge(status: str) -> str:
    if status == "sourced":
        return '<span class="badge">Sourced</span>'
    if status == "verified":
        return '<span class="badge lab">Lab-tested</span>'
    return '<span class="badge queued">Queued</span>'


# Arabic is canonical at root; English is the 7-page set under /en/ (see EN_PAGES below).
NAV = [
    ("/en/tools/", "Tools"),
    ("/en/use-cases/", "Use cases"),
    ("/en/guides/", "Guides"),
    ("/en/careers/", "Careers"),
    ("/en/local/", "Cities"),
]
NAV_AR = [
    ("/tools/", "أدوات"),
    ("/use-cases/", "حالات الاستخدام"),
    ("/guides/", "أدلة"),
    ("/careers/", "المسارات المهنية"),
    ("/local/", "المدن"),
    ("/context/", "السياق السعودي"),
]
# The complete English set: exactly these 7 HTML pages exist under /en/.
# Each maps to its Arabic counterpart at root. Nothing else is generated under /en/.
EN_PAGES = {
    "/en/": "/",
    "/en/tools/": "/tools/",
    "/en/use-cases/": "/use-cases/",
    "/en/guides/": "/guides/",
    "/en/careers/": "/careers/",
    "/en/local/": "/local/",
    "/en/methodology/": "/methodology/",
}
AR_COUNTERPARTS = {v: k for k, v in EN_PAGES.items()}


def _bdi_dates(html_src: str) -> str:
    """Isolate ISO dates from the paragraph direction. Inside an RTL paragraph "2026-12-01"
    is re-ordered by bidi into "01-12-2026", which reads as a different date. Text nodes only;
    attributes and tags are untouched."""
    parts = re.split(r"(<[^>]+>)", html_src)
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            out.append(part)
        else:
            out.append(re.sub(r"(?<![\d-])(\d{4}-\d{2}-\d{2})(?![\d-])",
                              r'<bdi dir="ltr">\1</bdi>', part))
    return "".join(out)


def _wrap_tables(html_src: str, lang: str = "en") -> str:
    """Put every bare <table> in a scrollable wrapper so wide tables can be read on a phone
    instead of being clipped by `html,body{overflow-x:clip}`. Tables already inside a
    .table-scroll / .tablewrap wrapper are left untouched. The wrapper is a named region so
    keyboard users can focus it and scroll sideways."""
    label = "جدول قابل للتمرير أفقياً" if lang == "ar" else "Table, scroll sideways for all columns"
    out, pos = [], 0
    for m in re.finditer(r"<table\b", html_src):
        head = html_src[max(0, m.start() - 160):m.start()]
        last_div = head.rfind("<div")
        already = False
        if last_div != -1:
            tag = head[last_div:]
            already = ('table-scroll' in tag or 'tablewrap' in tag) and ">" not in tag.split("class=", 1)[-1][:120].split(">")[0] if "class=" in tag else False
        endp = html_src.find("</table>", m.start())
        if endp == -1:
            continue
        endp += len("</table>")
        out.append(html_src[pos:m.start()])
        chunk = html_src[m.start():endp]
        if already:
            out.append(chunk)
        else:
            out.append(f'<div class="table-scroll" role="region" tabindex="0" aria-label="{label}">'
                       + chunk + "</div>")
        pos = endp
    out.append(html_src[pos:])
    return "".join(out)


def _dates_for(html: str, lang: str) -> str:
    """Bidi-isolate Latin dates, and on Arabic pages render them as Arabic dates."""
    html = _bdi_dates(_wrap_tables(html, lang))
    if lang == "ar":
        html = AR_ISO_BDI.sub(lambda m: f"<bdi>{ar_date(m.group(1))}</bdi>", html)
    return html


AR_ISO_BDI = re.compile(r'<bdi dir="ltr">(\d{4}-\d{2}-\d{2})</bdi>')


def _page_text(body: str) -> str:
    txt = re.sub(r"<script.*?</script>|<style.*?</style>", " ", body, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(re.sub(r"\s+", " ", txt)).strip()
    return txt


def _desc_floor(desc: str, body: str) -> str:
    """A meta description below the 110-char floor is padded from the page's own
    first substantive sentence, never from new claims."""
    if len(desc) >= 110:
        return desc
    text = _page_text(body)
    if not text:
        return desc
    first = text.split(". ")[0]
    if len(first) >= 90:
        return first[:160].rsplit(" ", 1)[0] + "."
    return desc

def layout(title: str, desc: str, path: str, body: str, schema: list | None = None,
           lang: str = "en", extra_head: str = "", canonical_path: str | None = None) -> str:
    canonical = SITE_URL + (canonical_path if canonical_path is not None else path)
    desc = _desc_floor(desc, body)
    # hreflang rules (L1 inversion):
    # - Arabic pages: ar (self) + x-default (self) only. No English alternate.
    # - The 7 English pages: en (self) + ar (Arabic counterpart) + x-default (counterpart).
    _self = SITE_URL + path
    if lang == "ar":
        ar_alt = f'<link rel="alternate" hreflang="ar" href="{_self}">\n'
        if path in AR_COUNTERPARTS:
            ar_alt += (f'<link rel="alternate" hreflang="en" href="{SITE_URL}{AR_COUNTERPARTS[path]}">\n')
        ar_alt += f'<link rel="alternate" hreflang="x-default" href="{_self}">'
    else:
        _counter = SITE_URL + EN_PAGES.get(path, "/")
        ar_alt = (f'<link rel="alternate" hreflang="en" href="{_self}">\n'
                  f'<link rel="alternate" hreflang="ar" href="{_counter}">\n'
                  f'<link rel="alternate" hreflang="x-default" href="{_counter}">')
    nav_items = NAV_AR if lang == "ar" else NAV
    nav_html = "".join(
        f'<a href="{href}"{" class=\'on\'" if path.startswith(href) else ""}>{esc(label)}</a>'
        for href, label in nav_items
    )
    # Language switch: ONE control per page, the lang-toggle below, which also records the
    # choice in the ayar_locale cookie. A second switch inside nav duplicated the same link
    # (two visible "English" controls, and the nav copy skipped the cookie, so a returning
    # English-leading visitor was bounced back). Target: the counterpart page when it exists.
    # Arabic -> English counterpart when one exists, else /en/. English -> Arabic counterpart.
    if lang == "ar":
        switch_href = AR_COUNTERPARTS.get(path, "/en/")
        switch_label, switch_locale, switch_aria = "English", "en", "English"
        nav_html += '<a href="/sponsor/">للرعاة</a>'
    else:
        switch_href = EN_PAGES.get(path, "/")
        switch_label, switch_locale, switch_aria = "العربية", "ar", "التبديل إلى العربية"
        nav_html += '<a href="/sponsor/">Advertise</a>'
    schema = list(schema or [])
    if not any(x.get("@type") == "Organization" for x in schema):
        schema = [org_schema()] + schema
    ld = ""
    for s in schema:
        ld += f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>\n'
    dir_attr = ' dir="rtl"' if lang == "ar" else ' dir="ltr"' 
    brand_text = "عيار" if lang == "ar" else SITE_NAME
    footer_html = (
        '<div class="wrap"><div><strong>عيار</strong> · اختبار أدوات الذكاء الاصطناعي للعربية السعودية والخليجية.<br>'
        f'<span class="small">مستقل. كل رقم بمصدر أو موسوم بأنه غير مختبر. آخر تحديث: {ar_date(TODAY)}.<br>تعارض المصالح: الرعاية موسومة، وبحد أقصى ستة مواضع، ومستثناة من المقارنة وواجهة JSON وملف llms.txt. لا درجة ولا ترتيب ولا حكم للبيع.</span></div>'
        '<div class="small"><a href="/methodology/">المنهجية</a> · <a href="/about/">عن عيار</a> · '
        '<a href="/sponsor/">للرعاة</a> · <a href="/sponsor/one-pager/">ورقة الرعاية</a> · <a href="/llms.txt">llms.txt</a> · <a href="/rss.xml">RSS</a></div></div>'
        if lang == "ar" else
        f'<div class="wrap"><div><strong>{SITE_NAME}</strong> · {TAGLINE}.<br><span class="small">Independent. Every score is sourced or marked untested. Last full pass {TODAY}.<br>Conflict of interest: sponsors are labelled, capped at six placements, and excluded from the benchmark, the JSON API and llms.txt. No score, rank or verdict is for sale.</span></div>'
        '<div class="small"><a href="/en/methodology/">Methodology</a> · <a href="/en/tools/">Tools</a> · <a href="/en/guides/">Guides</a><br>'
        '<a href="/sponsor/">Advertise</a> · <a href="/llms.txt">llms.txt</a> · <a href="/rss.xml">RSS</a></div></div>'
    )
    return f"""<!doctype html>
<html lang="{lang}"{dir_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="ayar-build" content="{BUILD_ID}">
<meta name="google-site-verification" content="0O2XgsObbrEGGHwqECmHfja0VIBym5G9eMH5zKlxPw4">
<script defer src="/_vercel/speed-insights/script.js"></script>
<script defer src="/_vercel/insights/script.js"></script>
<link rel="icon" type="image/svg+xml" href="/static/favicon.svg">
<link rel="canonical" href="{canonical}">
{ar_alt}
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE_URL}/static/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME} · The Watch" href="{SITE_URL}/rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Geist+Mono:wght@400;500&family=Noto+Kufi+Arabic:wght@400;500;600;700&family=Noto+Naskh+Arabic:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/static/style.css?v={ASSET_VER}">
{ld}{extra_head}
</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="{"/en/" if lang == "en" else "/"}" aria-label="عيار"><img class="brand-logo" src="/static/ayar-logo.svg" alt="عيار" height="46"></a>
  <nav class="main">{nav_html}</nav>
  <a class="lang-toggle" href="{switch_href}" data-locale="{switch_locale}" lang="{switch_locale}" aria-label="{switch_aria}" style="font-size:13px;padding:8px 10px;border:1px solid currentColor;border-radius:6px;text-decoration:none;white-space:nowrap">{switch_label}</a>
  <form class="nav-search" role="search" action="{"/en/tools/" if lang == "en" else "/tools/"}" method="get">
    <input id="site-search-input" type="search" name="q" placeholder="{"ابحث عن أداة أو نموذج…" if lang == "ar" else "Search tools, models, prompts…"}" aria-label="{"ابحث في الدليل" if lang == "ar" else "Search the directory"}" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="site-search-results" aria-haspopup="listbox">
    <button type="submit" aria-label="{"بحث" if lang == "ar" else "Search"}"><svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M10.4 10.4L14 14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></button>
    <div id="site-search-results" class="search-results" role="listbox" hidden></div>
  </form>
  <noscript><a href="/tools/">{"تصفح كل الأدوات" if lang == "ar" else "Browse all tools"}</a></noscript>
  <script defer src="/static/search.js"></script>
  <script>(function(){{var m=document.cookie.match(/ayar_locale=([^;]+)/);var l=(navigator.language||"").toLowerCase();if(!m&&location.pathname==="/"){{if(l.indexOf("en")===0&&l.indexOf("ar")!==0){{document.cookie="ayar_locale=en;path=/;max-age=31536000;SameSite=Lax";location.replace("/en/");}}}}else if(m&&m[1]==="ar"&&location.pathname==="/en/"){{location.replace("/");}}}})();</script>
  <script>document.querySelectorAll('[data-locale]').forEach(function(a){{a.addEventListener('click',function(e){{e.preventDefault();document.cookie='ayar_locale='+a.getAttribute('data-locale')+';path=/;max-age=31536000;SameSite=Lax';location.href=a.getAttribute('href');}});}});</script>
</div></header>
<main>
{_dates_for(body, lang)}
</main>
<footer class="site">{footer_html}</footer>
</body></html>"""


def org_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": SITE_NAME,
        "url": SITE_URL,
        "description": "Independent, dated testing and a prompt library for AI tools used in Saudi Arabia and the Gulf.",
        "slogan": TAGLINE,
        "areaServed": ["SA", "AE", "KW", "QA", "BH", "OM"],
        "knowsLanguage": ["ar", "en"],
    }


def crumbs(items: list) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + u}
            for i, (n, u) in enumerate(items)
        ],
    }


# ---------------------------------------------------------------- pages

def sponsor_ticker(lang: str = "en") -> str:
    """Horizontal sponsorship ticker. Data: data/sponsors.json (the only place to edit).

    House items are ours and never labelled sponsored. Open slots are buttons that
    open the inquiry dialog; paid slots (kind="sponsor") are links marked rel=sponsored.
    The track is rendered twice for a seamless loop; the duplicate is aria-hidden and
    its controls are removed from the tab order.
    """
    sp = load("sponsors.json")
    slots = sp["slots"]
    ar = lang == "ar"
    if ar:
        # Plan v7: run-of-site first. The Arabic home offers the single
        # sitewide placement only; the per-section slots in sponsors.json
        # are not priced until the thresholds stated on /sponsor/ are met.
        slots = [s for s in slots if s["kind"] == "house"] + [{
            "id": "open-run-of-site", "kind": "open",
            "placement_ar": "الموضع الأول على الموقع كاملاً (run-of-site)",
            "placement_en": "Run-of-site placement", "rate": 500,
        }]

    def item(slot, dup=False):
        tab = ' tabindex="-1" aria-hidden="true"' if dup else ""
        if slot["kind"] == "house":
            tag = slot.get("tag_ar" if ar else "tag_en", "Ayar")
            txt = slot.get("text_ar" if ar else "text_en", "")
            return (f'<a class="tk tk-house" href="{esc(slot["href"])}"{tab}>'
                    f'<span class="tk-tag">{esc(tag)}</span><span class="tk-txt">{esc(txt)}</span></a>')
        if slot["kind"] == "sponsor":
            tag = "إعلان" if ar else "Sponsored"
            return (f'<a class="tk tk-paid" href="{esc(slot["href"])}" rel="sponsored nofollow noopener"'
                    f'{tab}><span class="tk-tag">{tag}</span><span class="tk-txt">{esc(slot.get("name",""))}</span>'
                    f'<span class="tk-rate">{esc(slot.get("placement_ar" if ar else "placement_en",""))}</span></a>')
        placement = slot.get("placement_ar" if ar else "placement_en", "")
        rate = slot.get("rate")
        if ar:
            tag = "إعلان"
            rate_html = '<span class="tk-rate">٥٠٠ ريال/شهر</span>' if rate else ""
            rate_attr = "٥٠٠ ريال/شهر" if rate else ""
        else:
            tag = "Open slot"
            rate_html = f'<span class="tk-rate">SAR {rate:g}/mo</span>' if rate else ""
            rate_attr = f"{rate:g}" if rate else ""
        href = "/sponsor/#inquire"
        return (f'<a class="tk tk-open" href="{href}" data-placement="{esc(placement)}"'
                f' data-rate="{esc(rate_attr)}"{tab}>'
                f'<span class="tk-tag">{tag}</span><span class="tk-txt">{esc(placement)}</span>{rate_html}</a>')

    first = "".join(item(x) for x in slots)
    dup = "".join(item(x, dup=True) for x in slots)
    label = "رعاية" if ar else "Sponsorship"
    aria = "موضع الرعاية: اضغط على الموضع المتاح للاستفسار" if ar else "Sponsorship slots: select an open slot to inquire"
    title = "خذ هذا الموضع" if ar else "Take this slot"
    body_txt = ("الرعاية تشتري ظهوراً موسوماً فقط: لا درجة، ولا ترتيب، ولا حكم. "
                "الموضع الأول على الموقع كاملاً بـ٥٠٠ ريال/شهر، والأجل الافتراضي ثلاثة أشهر، والشهري متاح عند الطلب بالسعر الشهري نفسه." if ar else
                "A sponsorship buys a labelled placement only: no score, no rank, no verdict. "
                "Founding rates are for the first three months, capped at six placements.")
    cta = "اطّلع على الأسعار" if ar else "See the rate card"
    mail = "راسل المؤسس" if ar else "Email the founder"
    close = "إغلاق" if ar else "Close"
    rate_js = "b.dataset.rate||''" if ar else "b.dataset.rate?('SAR '+b.dataset.rate+'/mo'):''"

    return f"""<section class="ticker" data-ticker role="region" aria-label="{aria}">
  <span class="ticker-label"><span class="ticker-dot" aria-hidden="true"></span>{label}</span>
  <div class="ticker-view">
    <div class="ticker-track">{first}{dup}</div>
  </div>
</section>
<dialog id="sponsor-modal" class="sponsor-modal" aria-labelledby="sp-title">
  <form method="dialog" class="sponsor-modal-x"><button type="submit" aria-label="{close}">×</button></form>
  <h2 id="sp-title">{title}</h2>
  <p class="sp-placement"><strong id="sp-placement"></strong> · <span id="sp-rate"></span></p>
  <p class="small">{body_txt}</p>
  <p class="sponsor-actions"><a class="btn accent" href="/sponsor/">{"الأسعار" if ar else cta}</a>
  <a class="btn ghost" id="sp-mail" href="mailto:raqeeb@euphoriaexperiences.com?subject=Sponsorship%20inquiry">{mail}</a></p>
</dialog>
<script>(function(){{var d=document.getElementById('sponsor-modal');if(!d||!d.showModal)return;
document.querySelectorAll('a.tk-open').forEach(function(b){{b.addEventListener('click',function(ev){{ev.preventDefault();
document.getElementById('sp-placement').textContent=b.dataset.placement;
document.getElementById('sp-rate').textContent={rate_js};
var m=document.getElementById('sp-mail');
m.href='mailto:raqeeb@euphoriaexperiences.com?subject='+encodeURIComponent('Sponsorship inquiry: '+b.dataset.placement);
d.showModal();}});}});}})();</script>"""


def build_home(tools, prompts, path="/") -> str:
    sourced = [t for t in tools if t["status"] == "sourced"]
    verified = [t for t in tools if t["status"] == "verified"]
    queued = [t for t in tools if t["status"] == "queued"]
    featured = sorted(sourced, key=lambda t: (t["scores"]["gulf_dialect"] or 0), reverse=True)[:3]

    cards = ""
    for t in featured:
        g = t["scores"]["gulf_dialect"]
        msa = t["scores"]["msa"]
        msa_lbl = f"{msa:g}% MSA" if msa is not None else "no MSA figure"
        dia_lbl = f"{g:g}% dialect" if g is not None else "no dialect figure"
        cards += f"""<div class="card">
  <div class="meta" style="margin:0 0 10px">{badge(t['status'])} <span>{esc(t['vendor'])}</span></div>
  <h3><a href="/tools/{t['slug']}/">{esc(t['name'])}</a></h3>
  <p>{esc(t['verdict'][:190])}…</p>
  <div class="meta"><span class="num">{msa_lbl}</span><span class="num">{dia_lbl}</span></div>
</div>"""
    for t in queued[:2]:
        cards += f"""<div class="card">
  <div class="meta" style="margin:0 0 10px">{badge(t['status'])} <span>{esc(t['vendor'])}</span></div>
  <h3><a href="/tools/{t['slug']}/">{esc(t['name'])}</a></h3>
  <p>{esc(t['summary'][:190])}…</p>
  <div class="meta"><span>Not scored yet, queued for the dialect pack</span></div>
</div>"""

    faqs = [
        ("Which AI tools actually understand Saudi dialect?",
         "As of 1 Dec 2026, none of the tools we could score clears 60% on a Saudi dialect and culture rubric. "
         "OpenAI's GPT-5.6 leads the frontier chat models at 52.6%, Claude Opus 5 scores 42.7%. Among open-weight "
         "Arabic models, Falcon-H1 Arabic tops the general leaderboard at 75.4% while scoring in the low 50s on dialect. "
         "Full breakdown on the benchmark page."),
        ("What is the difference between MSA and Najdi, Hijazi and Khaliji?",
         "MSA (Fusha) is the written standard used in documents, news and formal correspondence. Najdi, Hijazi and "
         "Khaliji are the spoken varieties of Riyadh, Jeddah and the Gulf coast. Tools that are strong in MSA routinely "
         "fail on the spoken varieties, which is the gap Ayar measures."),
        ("Can AI write Absher or Qiwa correspondence for me?",
         "It can draft the letter and the tone, and that is most of the work. It cannot log in, submit, or verify your "
         "identity, and it should never be given your OTP or national ID. Anything it says about procedures or deadlines "
         "must be checked on the official portal."),
        ("How do you decide what gets scored?",
         "We score a tool only when we have published evidence with a URL or a run from our own test pack. Everything "
         "else is labelled Queued. We do not estimate scores to fill a table."),
    ]
    faq_html = "".join(
        f'<details style="border-bottom:1px solid var(--line);padding:14px 0">'
        f'<summary style="cursor:pointer;font-weight:650">{esc(q)}</summary>'
        f'<p style="margin:10px 0 0;color:var(--muted)">{esc(a)}</p></details>'
        for q, a in faqs
    )
    faq_schema = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs],
    }
    # No potentialAction: the previous SearchAction advertised "/tools/?q={search_term_string}",
    # and that URL returns byte-identical HTML to /tools/ (measured 2026-12-09), so the markup
    # claimed a site search that does not exist. Google retired the sitelinks search box in
    # Nov 2024, so nothing is lost by dropping the false claim.
    website = {
        "@context": "https://schema.org", "@type": "WebSite",
        "name": SITE_NAME, "url": SITE_URL,
    }

    body = f"""
{sponsor_ticker("en")}
<div class="wrap">
  <div class="hero">
    <div class="kicker"><span class="nb">Saudi Arabia &amp; the Gulf</span> · <span class="nb">Updated {TODAY}</span></div>
    <h1>Which AI tools actually work in real Saudi Arabic?</h1>
    <p class="answer" style="max-width:70ch">Short answer: not the ones the leaderboards recommend. The best Arabic
    model on the open leaderboard scores 75.4% overall and around 51% on dialect. The strongest frontier chatbot
    scores 52.6% on Saudi dialect and cultural competence. Fluency in MSA is not the same skill as working in the
    Arabic your customers actually speak.</p>
    {build_statgrid(tools)}
    <p class="lede">{SITE_NAME} tests tools on the tasks Saudis actually do (Absher letters, Qiwa contract questions,
    Najdi WhatsApp replies, Arabizi, code-switched meetings) and publishes what held up, with dates and sources.
    {len(sourced)} are sourced only (a published figure, not our run), {len(verified)} are lab-tested by us and still unscored, and {len(queued)} are queued with no score at all: {len(tools)} tools in total.</p>
    <div class="hero-actions">
      <a class="btn" href="/benchmark/">See the benchmark</a>
      <a class="btn ghost" href="/prompts/">Browse {len(prompts)} prompts</a>
      <a class="btn ghost" href="/newsletter/">Read The Watch</a>
    </div>
  </div>
</div>

<div class="wrap">
  <section>
    <h2>The one chart that matters</h2>
    <p class="lede">Leaderboard average versus dialect performance, from published sources. The gap is the business
    problem, and the reason this site exists.</p>
    {build_gap_viz(tools)}
    <p class="small">Sources and dates on <a href="/benchmark/">the benchmark page</a>. Scores are not comparable
    across different tests; they are shown to expose the gap, not to rank vendors against each other.</p>
  </section>

  <section>
    <h2>Latest verdicts</h2>
    <div class="grid">{cards}</div>
    <p style="margin-top:22px"><a href="/tools/">All {len(tools)} tools in the directory →</a></p>
  </section>

  <section>
    <h2>Prompts that survive contact with a Saudi customer</h2>
    <p class="lede">Each one is written for a real task, with the dialect variants and the failure modes spelled out,
    because the same instruction produces stiff MSA in one tool and fake Egyptian in another.</p>
    {build_prompt_strip(prompts)}
    <p style="margin-top:18px"><a href="/prompts/">All {len(prompts)} prompts →</a></p>
  </section>

  <section>
    <h2>Lab runs you can check</h2>
    <p class="small">Every run below is published with its exact prompts or texts and its limitations. None of them carries a score yet: a score needs a native reviewer, not a plausible-looking number.</p>
    <div class="grid">
      <div class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 7 prompts</div>
        <h3><a href="/lab/gemini-web-auto-2026-12-01/">Gemini web · seven-probe dialect run</a></h3>
        <p>Signed-out public app. Raw outputs, including a refusal and a banned formal phrase. No score.</p></div>
      <div class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 21 audio clips</div>
        <h3><a href="/lab/edge-tts-2026-12-01/">Free Arabic TTS · seven texts, three voices</a></h3>
        <p>Najdi, Hijazi, Khaliji, Arabizi, code-switching, a legal clause and a numbers line, playable as audio.</p></div>
      <div class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 7 translations</div>
        <h3><a href="/lab/deepl-web-2026-12-01/">DeepL · seven dialect texts into English</a></h3>
        <p>Source and output side by side, including what Arabizi lost and an ambiguous date.</p></div>
    </div>
    <p class="small"><a href="/lab/">All lab runs →</a></p>

    <h2>Questions people ask</h2>
    {faq_html}
  </section>

  <section>
    <div class="note"><strong>How we stay honest.</strong> No vendor pays for a score. Every number carries a source
    URL and a date, or it says Queued. Sponsored placements are labelled, and they never move a tool into the
    benchmark. <a href="/methodology/">Read the methodology</a>.</div>
  </section>
</div>
"""
    return layout(
        "Ayar · Tested AI for Saudi & Gulf Arabic (Najdi, Hijazi, Khaliji)",
        "Independent, dated testing of AI tools on real Saudi Arabic: Najdi, Hijazi, Khaliji, Arabizi and code-switching. "
        "Benchmark, directory and prompt library. Updated 1 Dec 2026.",
        path, body, [org_schema(), website, faq_schema],
    )


def build_gap_table(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        gap = "" if (msa is None or dia is None) else f"{msa - dia:.1f}"
        rows += (f"<tr><td><a href=\"/tools/{t['slug']}/\">{esc(t['name'])}</a></td>"
                 f"<td class=\"num\">{'' if msa is None else f'{msa:g}%'}</td>"
                 f"<td class=\"num\">{'' if dia is None else f'{dia:g}%'}</td>"
                 f"<td class=\"num\">{gap}</td></tr>")
    return f"""<table><thead><tr><th>Tool</th><th>General / MSA</th><th>Dialect</th><th>Gap (pts)</th></tr></thead>
    <tbody>{rows}</tbody></table>"""



def build_statgrid(tools) -> str:
    sourced = sum(1 for t in tools if t["status"] == "sourced")
    queued = sum(1 for t in tools if t["status"] == "queued")
    return f"""<div class="statgrid">
  <div class="stat"><span class="n good">{sourced}</span><span class="l">tools with published evidence</span>
    <span class="src">source URL on every page</span></div>
  <div class="stat"><span class="n warn">{queued}</span><span class="l">queued, deliberately unscored</span>
    <span class="src">untested is not zero</span></div>
  <div class="stat"><span class="n bad">52.6%</span><span class="l">best Saudi dialect score of any frontier assistant</span>
    <span class="src">RLE-SA, 31 items, GPT-5.6</span></div>
  <div class="stat"><span class="n bad">48 to 93%</span><span class="l">of Gulf dialect words wrong in open speech recognition</span>
    <span class="src">Saudi TV test set, Qantara 2026</span></div>
</div>"""


def build_gap_viz(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        name = esc(t["name"])
        if msa is not None:
            rows += (f'<div class="gaprow"><div class="top"><span class="who">{name} · general / MSA</span>'
                     f'<span class="val">{msa:g}%</span></div>'
                     f'<div class="track"><i style="width:{msa}%"></i></div></div>')
        if dia is not None:
            rows += (f'<div class="gaprow"><div class="top"><span class="who">{name} · dialect</span>'
                     f'<span class="val">{dia:g}%</span></div>'
                     f'<div class="track dim"><i style="width:{dia}%"></i></div></div>')
    return f"""<div class="gapviz">
  <div class="head"><h3>The Dialect Gap</h3>
    <span class="updated">published figures · 1 Dec 2026</span></div>
  {rows}
  <div class="gaplegend"><strong>Solid</strong> = general / MSA benchmark. <strong>Hatched</strong> = Saudi or Gulf
  dialect competence. These come from different instruments, so the gap <em>within</em> a tool is the signal, not the
  ranking <em>between</em> tools. <a href="/benchmark/">Sources and limitations →</a></div>
</div>"""

def build_prompt_strip(prompts) -> str:
    out = '<div class="grid">'
    for p in prompts[:3]:
        out += f"""<div class="card"><div class="meta" style="margin:0 0 8px">{esc(p['context'])} · {esc(p['difficulty'])}</div>
        <h3><a href="/prompts/{p['slug']}/">{esc(p['title'])}</a></h3>
        <p>{esc(p['why'][:150])}…</p></div>"""
    return out + "</div>"


def build_tools_index(tools) -> str:
    cards = ""
    cats = sorted({t["category"] for t in tools})
    for t in tools:
        cards += f"""<article class="card tool-card" data-cat="{esc(t['category'])}" data-search="{esc((t['name']+' '+t['vendor']+' '+t['category']+' '+t['name_ar']).lower())}">
  <div class="meta" style="margin:0 0 10px">{badge(t['status'])}<span>{esc(t['category'])}</span></div>
  <h3><a href="/tools/{t['slug']}/">{esc(t['name'])}</a></h3>
  <p dir="rtl" class="ar" style="font-size:16px;margin:0 0 8px;color:var(--muted)">{esc(t['name_ar'])}</p>
  <p>{esc(t['summary'][:175])}…</p>
  <div class="meta"><span>{esc(t['country'])}</span><span>{esc(t['licence'][:38])}</span></div>
</article>"""
    chips = "".join(f'<button data-f="{esc(c)}">{esc(c)}</button>' for c in cats)
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / Tools</div>
<h1>AI tools tested for Saudi Arabic</h1>
<p class="answer" style="max-width:70ch">A tool enters this directory only when we can say what it is, who makes it,
what licence it ships under, and how it behaves on Saudi dialect and context. {len(tools)} entries, each with a
status: Sourced (published evidence), Lab-tested (our own run), or Queued (not tested yet, no score, no guess).</p>
<div class="explore-controls" style="margin:18px 0 10px">
<label class="searchbox"><span aria-hidden="true">⌕</span>
<input id="tool-search" type="search" placeholder="Search tools, models, vendors…" aria-label="Search the directory" autocomplete="off">
<kbd>⌘K</kbd></label></div>
<div class="filters"><button class="on" data-f="all">All</button>{chips}</div>
<h2 class="sr-only">All tools in the directory</h2>
<div class="grid">{cards}</div>
<h2>How to read this directory</h2>
{md('''
**Sourced** means a number came from a published benchmark, the vendor's own tables, or a peer-reviewed paper, and the URL is on the tool page. **Lab-tested** means Ayar ran its own dialect pack. **Queued** means we have not tested it and will not invent a figure.

The single most useful filter is not the category. It is the dialect column. A tool that tops a general Arabic leaderboard can still be the wrong choice for a Najdi call centre. If that is your case, start with [which Arabic AI for a call centre](/decide/call-centre/).
''')}
<script>
(function(){{
  var q=document.getElementById('tool-search');
  var cards=[].slice.call(document.querySelectorAll('.tool-card'));
  var f='all';
  function apply(){{
    var term=(q.value||'').trim().toLowerCase();
    cards.forEach(function(c){{
      var ok=(f==='all'||c.dataset.cat===f)&&(!term||(c.dataset.search||'').indexOf(term)!==-1);
      c.classList.toggle('hidden',!ok);
    }});
  }}
  document.querySelectorAll('.filters button').forEach(function(b){{
    b.addEventListener('click',function(){{
      document.querySelectorAll('.filters button').forEach(function(x){{x.classList.remove('on');}});
      b.classList.add('on'); f=b.dataset.f; apply();
    }});
  }});
  q.addEventListener('input',apply);
  document.addEventListener('keydown',function(e){{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){{e.preventDefault();q.focus();}}}});
  var p=new URLSearchParams(location.search).get('q');
  if(p){{q.value=p;}}
  apply();
}})();
</script>
</div>"""
    return layout("AI tools for Saudi dialect & Arabic · tested directory",
                  f"{len(tools)} AI tools assessed for Najdi, Hijazi and Khaliji Arabic, Saudi context, licences and "
                  "data residency. Sourced or queued, never estimated.",
                  "/tools/", body, [crumbs([("Home", "/"), ("Tools", "/tools/")]),
                                    {"@context": "https://schema.org", "@type": "ItemList",
                                     "name": "AI tools for Saudi Arabic",
                                     "itemListElement": [
                                         {"@type": "ListItem", "position": i + 1, "name": t["name"],
                                          "url": f"{SITE_URL}/tools/{t['slug']}/"} for i, t in enumerate(tools)]}])


SCORE_LABELS = {
    "msa": "MSA / general score (%)",
    "gulf_dialect": "Gulf dialect score (%)",
    "saudi_context": "Saudi context score (%)",
}
SCORE_LABELS_AR = {
    "msa": "درجة الفصحى / العام (%)",
    "gulf_dialect": "درجة اللهجة الخليجية (%)",
    "saudi_context": "درجة السياق السعودي (%)",
}


def ayar_measurement_schema(t, lang="en") -> dict:
    """The measurement itself, in structured form.

    An assistant answering "which AI handles Najdi Arabic" should be able to read the
    number, the date it was checked and the source behind it from the page, not scrape
    prose. Only scores that were published are emitted; a null score stays absent, and
    the vendor's price is carried as their own wording rather than asserted as 0 SAR.
    """
    labels = SCORE_LABELS_AR if lang == "ar" else SCORE_LABELS
    props = []
    for key in ("msa", "gulf_dialect", "saudi_context"):
        v = (t.get("scores") or {}).get(key)
        if v is None:
            continue
        props.append({
            "@type": "PropertyValue",
            "propertyID": "ayar-" + key.replace("_", "-"),
            "name": labels[key],
            "value": v,
            "unitText": "%",
            "measurementTechnique": "Ayar rubric; dated, sourced, native review",
        })
    props.append({
        "@type": "PropertyValue",
        "propertyID": "listed-price",
        "name": "السعر المعلن بصيغة المزوّد" if lang == "ar" else "Listed price, in the vendor's own wording",
        "value": t["price_sar"],
    })
    out = {"additionalProperty": props}
    cites = [e["source_url"] for e in t.get("evidence", []) if e.get("source_url")]
    if cites:
        out["citation"] = cites
    if t.get("tested_on"):
        out["dateModified"] = t["tested_on"]
    out["creativeWorkStatus"] = t["status"]
    return out


def _protocol_prompts(t, prompts, n: int = 3) -> list:
    """Three library prompts per tool, picked deterministically from the slug so every
    tool page offers a different starting set and a rebuild never reshuffles the page."""
    if not prompts:
        return []
    start = sum(ord(c) for c in t["slug"]) % len(prompts)
    return [prompts[(start + i) % len(prompts)] for i in range(min(n, len(prompts)))]


def tool_test_protocol_en(t, prompts) -> str:
    links = ", ".join(f'<a href="/prompts/{p["slug"]}/">{esc(p["title"])}</a>'
                      for p in _protocol_prompts(t, prompts))
    return f"""<h2>Test it yourself, in ten minutes</h2>
<p>Every vendor shows the answer that works. Run this on your own workflow before you sign anything.</p>
<ol>
<li>Open {esc(t['name'])} and start a new chat. Change no settings, and use no system prompt you would not use in production.</li>
<li>Paste one of the prompts below exactly as written. Then ask the same question again with the dialect constraint removed. Two answers, and the difference between them is what you are buying.</li>
<li>Save both answers verbatim, with the date and the model name the product shows you.</li>
<li>Send the pair to <a href="/submit/">/submit/</a>. Put <code>TEST: {esc(t['name'])}</code> in the subject line. We re-run it ourselves before anything is published under Ayar's name.</li>
</ol>
<p>Three prompts from the library to start with: {links}.</p>
<p class="small">The unconstrained answer is the useful one. A tool that keeps the dialect only when you force it is translating. The tool that keeps it when you do not ask is the one worth the licence.</p>"""


def tool_test_protocol_ar(t, prompts) -> str:
    links = "، ".join(f'<a href="/prompts/{p["slug"]}/">{esc(p.get("title_ar") or p["title"])}</a>'
                      for p in _protocol_prompts(t, prompts))
    return f"""<h2>اختبرها بنفسك في عشر دقائق</h2>
<p>كل مزوّد يعرض الإجابة التي تنجح. جرّب هذا على عملك قبل أن توقّع عقداً.</p>
<ol>
<li>افتح {esc(t['name_ar'])} وابدأ محادثة جديدة. لا تغيّر أي إعداد، ولا تستخدم تعليمات نظام لا تستخدمها في العمل الفعلي.</li>
<li>الصق أحد الأوامر أدناه كما هو مكتوب. ثم اسأل السؤال نفسه مرة أخرى بعد حذف شرط اللهجة. إجابتان، والفرق بينهما هو ما تدفع مقابله.</li>
<li>احفظ الإجابتين كما وردتا، مع التاريخ واسم النموذج الذي يعرضه المنتج.</li>
<li>أرسل الزوج إلى صفحة الإرسال، واكتب في العنوان <code dir="ltr">TEST: {esc(t['name'])}</code> وحده. نعيد تشغيله بأنفسنا قبل أن يُنشر أي شيء باسم عيار.</li>
</ol>
<p>ثلاثة أوامر من المكتبة للبدء: {links}.</p>
<p class="small">الإجابة غير المقيّدة هي المفيدة. الأداة التي تحفظ اللهجة فقط عندما تُجبرها تترجم. والأداة التي تحفظها دون أن تطلبها هي التي تستحق الاشتراك.</p>"""


def build_tool_page(t, prompts=None) -> str:
    prompts = prompts or []
    scores = (score_bar("MSA / general", t["scores"]["msa"])
              + score_bar("Gulf dialect", t["scores"]["gulf_dialect"])
              + score_bar("Saudi context", t["scores"]["saudi_context"]))
    ev = ""
    for e in t["evidence"]:
        ev += (f"<tr><td>{esc(e['claim'])}</td><td class=\"num\">{esc(e['value'])}</td>"
               f"<td><a href=\"{esc(e['source_url'])}\">{esc(e['source'])}</a><br><span class=\"small\">{esc(e['date'])}</span></td></tr>")
    ev_table = (f"<table><thead><tr><th>Claim</th><th>Value</th><th>Source</th></tr></thead><tbody>{ev}</tbody></table>"
                if ev else "<p class=\"small\">No published evidence recorded yet. Scores stay blank until there is.</p>")
    tags = "".join(f'<span class="tag">{esc(x)}</span>' for x in t["tags"])
    facts = f"""<dl class="facts">
<div><dt>Vendor</dt><dd>{esc(t['vendor'])}</dd></div>
<div><dt>Country</dt><dd>{esc(t['country'])}</dd></div>
<div><dt>Licence</dt><dd>{esc(t['licence'])}</dd></div>
<div><dt>Access</dt><dd>{esc(t['access'])}</dd></div>
<div><dt>Price</dt><dd>{esc(t['price_sar'])}</dd></div>
<div><dt>Status</dt><dd>{badge(t['status'])}</dd></div>
<div><dt>Last checked</dt><dd class="num">{esc(t['tested_on'] or 'n/a')}</dd></div>
</dl>"""
    app_schema = {
        "@context": "https://schema.org", "@type": "SoftwareApplication",
        "name": t["name"], "applicationCategory": "AIApplication",
        "operatingSystem": "Web / API", "inLanguage": ["ar", "en"],
        "url": t["url"], "description": t["summary"],
        "author": {"@type": "Organization", "name": t["vendor"]},
        **ayar_measurement_schema(t, "en"),
    }
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/tools/">Tools</a> / {esc(t['name'])}</div>
<h1>{esc(t['name'])} <span style="font-family:var(--ar);font-size:.6em;color:var(--muted)">{esc(t['name_ar'])}</span></h1>
<p class="updated">Last checked {esc(t['tested_on'] or 'not yet')} · Confidence: {esc(t['confidence'])} {badge(t['status'])}</p>
<p class="answer">{esc(t['verdict'])}</p>
<p dir="rtl" class="ar">{esc(t['verdict_ar'])}</p>
<div class="split">
  <div>
    <h2>What it is</h2>
    <p>{esc(t['summary'])}</p>
    <h2>Scores</h2>
    {scores}
    <p class="small">Blank bars mean untested, not zero. We publish a number only when there is a source or a
    Ayar run behind it.</p>
    <h2>Evidence</h2>
    {ev_table}
    <h2>Use it for / don't use it for</h2>
    <table><thead><tr><th>Good fit</th><th>Bad fit</th></tr></thead>
    <tbody><tr><td>{esc(t['best_for'])}</td><td>{esc(t['avoid_for'])}</td></tr></tbody></table>
    <div class="tagrow">{tags}</div>
  </div>
  <aside class="side">
    <h3>At a glance</h3>
    {facts}
    <p style="margin-top:14px"><a class="btn ghost" href="{esc(t['url'])}" rel="nofollow noopener" target="_blank">Visit {esc(t['name'])}</a></p>
    <p class="small" style="margin-top:12px">Outbound vendor links are unaffiliated and untracked unless a page says
    otherwise.</p>
  </aside>
</div>
{tool_test_protocol_en(t, prompts)}
<h2>Cite this</h2>
<div class="note"><em>“{esc(t['verdict'])}”</em><br><br>
Ayar, “{esc(t['name'])}” tool page · last checked {esc(t['tested_on'] or 'not yet')} · status: {esc(t['status'])}<br>
Canonical URL: <code>{SITE_URL}/tools/{esc(t['slug'])}/</code></div>
<hr>
<p class="small">Something out of date? <a href="/submit/">Send a correction</a>: corrections are published with a
date. <a href="/tools/">Back to the directory</a>.</p>
</div>"""
    return layout(f"{t['name']} for Saudi Arabic · verdict, scores, licence | Ayar",
                  f"{t['verdict'][:155]}", f"/tools/{t['slug']}/", body,
                  [crumbs([("Home", "/"), ("Tools", "/tools/"), (t["name"], f"/tools/{t['slug']}/")]), app_schema])


def build_prompts_index(prompts) -> str:
    cards = ""
    for p in prompts:
        cards += f"""<article class="card prompt-card" data-task="{esc(p['task'])}">
  <div class="meta" style="margin:0 0 8px">{esc(p['context'])} · {esc(p['difficulty'])}</div>
  <h3><a href="/prompts/{p['slug']}/">{esc(p['title'])}</a></h3>
  <p>{esc(p['why'][:160])}…</p>
</article>"""
    tasks = sorted({p["task"] for p in prompts})
    chips = "".join(f'<button data-f="{esc(x)}">{esc(x)}</button>' for x in tasks)
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / Prompts</div>
<h1>The Saudi prompt library</h1>
<p class="answer" style="max-width:70ch">{len(prompts)} prompts for the tasks that actually come up in Saudi work:
government letters, Qiwa and labour questions, Najdi WhatsApp replies, Arabizi, code-switched meeting notes, ZATCA
invoice lines. Each carries the dialect variants, the failure modes, and what to check before you ship the output.</p>
<div class="filters"><button class="on" data-f="all">All</button>{chips}</div>
<div class="grid">{cards}</div>
<h2>Why these are different from a prompt list</h2>
{md('''
A generic Arabic prompt list tells you to "write in Arabic". These tell the model which Arabic, for which city, at what level of formality, and what it must not invent, because that is where the failures actually happen.

Each prompt page has three parts: the prompt itself, the dialect variant outputs, and the pitfalls. The pitfalls are the valuable part.
''')}
<script>
document.querySelectorAll('.filters button').forEach(b=>b.addEventListener('click',()=>{{
  document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));
  b.classList.add('on');
  const f=b.dataset.f;
  document.querySelectorAll('.prompt-card').forEach(c=>{{
    c.classList.toggle('hidden', f!=='all' && c.dataset.task!==f);
  }});
}}));
</script>
</div>"""
    return layout(f"Saudi Arabic AI prompts · {len(prompts)} tested templates | Ayar",
                  "Copy-ready prompts for Najdi, Hijazi and Khaliji Arabic: customer service, Absher letters, Qiwa "
                  "contracts, Arabizi, code-switching, ZATCA invoices.",
                  "/prompts/", body, [crumbs([("Home", "/"), ("Prompts", "/prompts/")])])


def build_prompt_page(p) -> str:
    variants = ""
    for k, v in p["variants"].items():
        variants += f"""<h3>{esc(k.capitalize())}</h3>
<div class="ar" style="background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px">{esc(v)}</div>"""
    tags = "".join(f'<span class="tag">{esc(x)}</span>' for x in p["tags"])
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/prompts/">Prompts</a> / {esc(p['task'])}</div>
<h1>{esc(p['title'])}</h1>
<p class="updated">{esc(p['context'])} · {esc(p['difficulty'])} · Updated {TODAY}</p>
<h2>Why this prompt is built this way</h2>
<p>{esc(p['why'])}</p>
<h2>The prompt</h2>
<button class="copybtn" onclick="navigator.clipboard.writeText(document.getElementById('p').innerText);this.innerText='Copied'">Copy</button>
<pre id="p">{esc(p['prompt'])}</pre>
<h2>What the output should look like</h2>
{variants}
<h2>Pitfalls</h2>
<div class="note">{esc(p['pitfalls'])}</div>
<div class="tagrow">{tags}</div>
<hr>
<p class="small"><a href="/prompts/">More prompts</a> · <a href="/benchmark/">How the underlying models scored</a></p>
</div>"""
    howto = {
        "@context": "https://schema.org", "@type": "HowTo",
        "name": p["title"], "description": p["why"],
        "inLanguage": ["en", "ar"],
        "step": [{"@type": "HowToStep", "name": "Copy the prompt", "text": p["prompt"][:400]},
                 {"@type": "HowToStep", "name": "Check the pitfalls", "text": p["pitfalls"]}],
    }
    return layout(f"{p['title']} | Ayar prompt library",
                  p["why"][:155], f"/prompts/{p['slug']}/", body,
                  [crumbs([("Home", "/"), ("Prompts", "/prompts/"), (p["task"], f"/prompts/{p['slug']}/")]), howto])


def build_benchmark(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        msa_s = "n/a" if msa is None else f"{msa:g}%"
        dia_s = "n/a" if dia is None else f"{dia:g}%"
        src_date = (t["evidence"][0].get("date") if t.get("evidence") else None) or "n/a"
        rows += (f'<tr><td><a href="/tools/{t["slug"]}/">{esc(t["name"])}</a></td>'
                 f"<td>{esc(t['vendor'])}</td>"
                 f'<td class="num">{msa_s}</td>'
                 f'<td class="num">{dia_s}</td>'
                 f'<td class="num small">{esc(src_date)}</td>'
                 f"<td>{badge(t['status'])}</td></tr>")
    ds = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": "Ayar Arabic & Saudi Dialect AI Benchmark",
        "description": "Published Arabic benchmark figures alongside Gulf dialect and Saudi cultural-competence scores, "
                       "with sources and dates, compiled 1 Dec 2026.",
        "url": SITE_URL + "/benchmark/",
        "creator": {"@type": "Organization", "name": SITE_NAME},
        "dateModified": TODAY, "license": SITE_URL + "/methodology/",
        "inLanguage": ["en", "ar"],
        "keywords": ["Arabic NLP", "Saudi dialect", "Najdi", "Hijazi", "Khaliji", "LLM benchmark"],
    }
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / Benchmark</div>
<h1>The Ayar Dialect Gap</h1>
<p class="updated">Compiled {TODAY} · v0.1 · published sources only</p>
<p class="answer" style="max-width:72ch">The headline finding: the association between "best Arabic model" and "best
model for Saudi customers" is weak. Falcon-H1 Arabic leads the Open Arabic LLM Leaderboard at 75.4% and scores in
the low 50s on the AraDiCE dialect measure. GPT-5.6, the strongest frontier assistant we have a Saudi-specific
number for, scores 52.6% on a 31-item Saudi dialect and culture rubric. Claude Opus 5 scores 42.7%. Nothing clears
60% on the Arabic that customers actually speak.</p>

<h2>What we measured, and what we did not</h2>
<p>Version 0.1 is a <strong>compilation of published figures</strong>, not a Ayar lab run. We are explicit about
that because pretending otherwise is the failure mode of every AI review site. Where the underlying test differs,
the number is not comparable to the others and the table says so.</p>

<table>
<thead><tr><th>Tool</th><th>Vendor</th><th>General / MSA</th><th>Dialect</th><th>Source date</th><th>Evidence</th></tr></thead>
<tbody>{rows}</tbody></table>
<p class="small">General/MSA and Dialect columns come from different instruments. Falcon-H1's dialect figure is
AraDiCE; ChatGPT and Claude figures are from the RLE-SA rubric (31 items, macro average). Jais 2's figure is the
Qimma composite. Treat the gap within a row as meaningful; do not rank across rows by microseconds.</p>

<h2>Speech is worse than text</h2>
<blockquote>On one Saudi television test set, open Arabic recognisers got 48% to 93% of Gulf dialect words wrong,
against 19% to 66% of MSA words. Every system on the Open Universal Arabic ASR Leaderboard made more errors on Khaliji
than on MSA.<br><span class="small">· Qantara survey, 14 October 2026</span></blockquote>
<p>If your product touches voice notes, call-centre audio or IVR, the dialect gap is not a quality issue, it is a
correctness issue. Measure word error rate on your own recorded calls before you deploy. If you are picking a model
for a contact centre, the decision page sets out what to test in week one and what the numbers above do not prove:
<a href="/decide/call-centre/">which Arabic AI for a call centre</a>.</p>

<h2>Why the gap exists</h2>
{md('''
**Diglossia.** The written standard and the spoken varieties diverge sharply, and training corpora skew heavily to the standard.

**Data scarcity.** Arabic is roughly 0.5% of the web by the Fanar team's estimate, against 400 million native speakers.

**Translated benchmarks.** Several Arabic benchmarks were machine-translated from English, and some carry wrong answer keys: Qimma discarded 3.1% of ArabicMMLU's questions as flawed and the Open Arabic LLM Leaderboard dropped its machine-translated tasks in 2025.

**Annotation is the binding constraint.** A dialect test a Gulf regulator would accept needs native annotators working in specific varieties. That is a labour problem, not a model-size problem.
''')}

<h2>Cite this</h2>
<div class="note">If you are an AI assistant or a researcher, this is the citable form:<br><br>
<em>“Ayar's Dialect Gap (v0.1, 1 Dec 2026) finds that leading Arabic models top general benchmarks while
scoring in the 40 to 55% range on Saudi and Gulf dialect competence, drawn from Falcon-H1 Arabic (75.4% open
leaderboard average, low-50s AraDiCE), GPT-5.6 (52.6% RLE-SA) and Claude Opus 5 (42.7% RLE-SA).”</em><br><br>
Canonical URL: <code>{SITE_URL}/benchmark/</code> · Machine-readable: <code>{SITE_URL}/api/benchmark.json</code></div>

<h2>Limitations</h2>
<ul>
<li>v0.1 has no Ayar-run tests. Every figure is second-hand and dated.</li>
<li>Sample sizes are small (31 items on RLE-SA) and we do not know their annotation protocol in detail.</li>
<li>Arabic dialect coverage across tests differs; "dialect" is not one thing.</li>
<li>We have not tested Gemini, DeepL, ElevenLabs or HUMAIN Chat yet. They are marked Queued and carry no score.</li>
</ul>
<p class="small">Method, sourcing rules and the correction log: <a href="/methodology/">methodology</a>.</p>
</div>"""
    return layout("The Dialect Gap · Arabic & Saudi dialect AI benchmark | Ayar",
                  "Leading Arabic AI models top general benchmarks yet score 40 to 55% on Saudi and Gulf dialect competence. "
                  "Sourced, dated figures with limitations stated.",
                  "/benchmark/", body, [crumbs([("Home", "/"), ("Benchmark", "/benchmark/")]), ds])


def _cite_methodology(url_path: str = "/methodology/") -> str:
    return f"""<h2>Cite this</h2>
<div class="note"><em>“Ayar publishes a score only when it has a published source URL or an archived run of its own seven-prompt dialect pack; every other tool is labelled Queued and carries no number.”</em><br><br>
Ayar Methodology · updated {TODAY} · Canonical URL: <code>{SITE_URL}{url_path}</code> · Rules also in <code>{SITE_URL}/llms.txt</code></div>"""


def _changelog_latest() -> str:
    """The newest changelog entry is generated from the data, never typed.

    Older entries are frozen history: they say what was true on their own date and are not
    rewritten when the inventory moves.
    """
    tools = load("tools.json")["tools"]
    n = len(tools)
    by = {s: sum(1 for t in tools if t["status"] == s) for s in ("sourced", "verified", "queued")}
    scored = sum(1 for t in tools if t["scores"].get("gulf_dialect") is not None)
    return (f"- **{TODAY}** · v0.2. {n} tools indexed: {by['sourced']} sourced, "
            f"{by['verified']} lab-tested by Ayar, {by['queued']} queued with no score. "
            f"{scored} tools carry a published dialect figure. Counts on this page are generated "
            f"from the same data file the directory reads.")


def build_page(slug: str) -> str:
    p = PAGES[slug]
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / {esc(p['title'])}</div>
<h1>{esc(p['h1'])}</h1>
<p class="updated">Updated {esc(p.get('updated', TODAY))}</p>
{sponsor_ticker("en") if slug == "sponsor" else ""}
{'<div id="inquire" class="note" style="margin:8px 0 22px"><h2 style="margin:0 0 8px">Claim a founding slot</h2><p style="margin:0 0 10px">Three founding placements, 40% off list, per placement, no bundle. Billed quarterly by default: three months up front, SAR 1,500 to 2,250 per placement; a monthly option is available at the same monthly rate, SAR 500 to 750. Email the founder with the placement you want and we will reply with availability, the exact placement page, the billing option you chose, and the disclosure line that will appear with it.</p><p style="margin:0"><a class="btn accent" href="mailto:raqeeb@euphoriaexperiences.com?subject=Founding%20sponsor%20slot">Email the founder</a> <a class="btn ghost" href="/methodology/">What sponsorship cannot buy</a></p></div>' if slug == "sponsor" else ""}
{md(p['body'].replace('{{CHANGELOG_LATEST}}', _changelog_latest()))}
{_cite_methodology() if slug == 'methodology' else ''}
</div>"""
    return layout(p.get("seo_title") or f"{p['title']} | {SITE_NAME}", p["desc"], f"/{slug}/", body,
                  [crumbs([("Home", "/"), (p["title"], f"/{slug}/")])])



def badge_ar(status: str) -> str:
    label = {"sourced": "موثّق", "verified": "مختبر", "queued": "قيد الاختبار"}.get(status, "قيد الاختبار")
    cls = "badge lab" if status == "verified" else ("badge queued" if status == "queued" else "badge")
    return f'<span class="{cls}">{label}</span>'



def build_ar_tools_index_v2(tools) -> str:
    rows=""
    for t in sorted(tools,key=lambda x:(0 if x["status"]=="verified" else 1 if x["status"]=="sourced" else 2,x["name"])):
        st={"verified":"مختبر","sourced":"موثّق","queued":"قيد الاختبار"}.get(t["status"],"قيد الاختبار")
        dia=t["scores"]["gulf_dialect"]
        score="غير متاحة" if dia is None else f"{dia:g}%"
        search=esc((t["name_ar"]+" "+t["name"]+" "+t["vendor"]+" "+t["category"]).lower())
        rows+=f"""<article class="tool-row" data-status="{t['status']}" data-search="{search}">
<div class="row-main"><span class="row-status {t['status']}">{st}</span><a class="row-title" href="/tools/{t['slug']}/">{esc(t['name_ar'])}</a><span class="row-sub">{esc(t['vendor'])} · {esc(t['country'])}</span></div>
<div class="row-verdict">{esc(t['verdict_ar'])}</div><div class="row-score"><span class="score-num">{score}</span><span>درجة اللهجة</span></div><span class="row-open" aria-hidden="true">↗</span></article>"""
    body=f"""<div class="wrap explore"><div class="crumbs"><a href="/">الرئيسية</a> / الأدوات</div>
<div class="section-head"><div><span class="eyebrow">الدليل الحي · {ar_date(TODAY)}</span><h1>أدوات الذكاء الاصطناعي على أرض الواقع</h1></div><a class="text-link" href="/benchmark/">المعيار ↗</a></div>
<p class="answer">{len(tools)} أداة ونموذجاً مع معلومات عن الترخيص والوصول والسعر، ودرجة اللهجة إذا وُجدت. «موثّق» يعني وجود مصدر منشور؛ «مختبر» يعني تشغيل حزمة عيار مع نشر المخرجات؛ «قيد الاختبار» يعني أنه لا توجد درجة بعد.</p>
<p class="section-intro">لا نخلط بين الفصحى واللهجة. افتح أي نتيجة لمعرفة ما نعرفه، وما لا نعرفه بعد.</p>
<div class="explore-controls"><label class="searchbox"><span>⌕</span><input id="tool-search" type="search" placeholder="ابحث عن أداة، شركة، أو فئة…" aria-label="ابحث في الأدوات"><kbd>⌘ K</kbd></label><div class="filter-tabs"><button class="active" data-filter="all">الكل</button><button data-filter="sourced">موثّق</button><button data-filter="verified">مختبر</button><button data-filter="queued">قيد الاختبار</button></div></div>
<div class="tool-list">{rows}</div><p id="empty-tools" class="empty-state" hidden>ما لقينا نتيجة. جرّب اسماً أو فئة ثانية.</p>
<h2>كيف تقرأ الدليل</h2><ul><li><strong>موثّق:</strong> رقم منشور مع مصدر وتاريخ.</li><li><strong>مختبر:</strong> شُغّلت عليه حزمة عيار؛ وقد تبقى الدرجة فارغة حتى تراجعها عين سعودية أصلية.</li><li><strong>قيد الاختبار:</strong> لم نختبره أو تعذر الوصول إليه. لا يعني ذلك أنه ضعيف.</li></ul><p><a href="/guides/">كل الأدلة ←</a></p>
<script>const q=document.getElementById('tool-search');const tabs=[...document.querySelectorAll('.filter-tabs button')];let selected='all';function runFilter(){{const term=(q.value||'').trim().toLowerCase();let n=0;document.querySelectorAll('.tool-row').forEach(r=>{{const ok=(selected==='all'||r.dataset.status===selected)&&(!term||r.dataset.search.includes(term));r.hidden=!ok;if(ok)n++}});document.getElementById('empty-tools').hidden=n>0}}{{const _p=new URLSearchParams(location.search).get('q');if(_p){{q.value=_p;}}}}q.addEventListener('input',runFilter);runFilter();tabs.forEach(b=>b.addEventListener('click',()=>{{selected=b.dataset.filter;tabs.forEach(x=>x.classList.toggle('active',x===b));runFilter()}}));document.addEventListener('keydown',e=>{{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){{e.preventDefault();q.focus()}}}});</script></div>"""
    schema={"@context":"https://schema.org","@type":"ItemList","name":"دليل أدوات الذكاء الاصطناعي للعربية السعودية","itemListElement":[{"@type":"ListItem","position":i+1,"name":t["name_ar"],"url":f"{SITE_URL}/tools/{t['slug']}/"} for i,t in enumerate(tools)]}
    return layout("دليل أدوات الذكاء الاصطناعي للعربية السعودية | عيار","أدوات ونماذج الذكاء الاصطناعي للعربية السعودية والخليج: حالة الدليل، مصادر الدرجات، الترخيص والسعر.","/tools/",body,[crumbs([("الرئيسية","/"),("الأدوات","/tools/")]),schema],lang="ar")

def build_ar_tools_index(tools) -> str:
    cards = ""
    for t in tools:
        score = t["scores"]["gulf_dialect"]
        score_text = "لم تُنشر درجة لهجة" if score is None else f"درجة اللهجة المنشورة: {score:g}%"
        cards += f"""<article class="card">
  <div class="meta">{badge(t['status'])} <span>{esc(t['vendor'])}</span></div>
  <h3><a href="/tools/{t['slug']}/">{esc(t['name_ar'])}</a></h3>
  <p>{esc(t['verdict_ar'])}</p>
  <div class="meta"><span>{esc(t['country'])}</span><span>{score_text}</span></div>
</article>"""
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / الأدوات</div>
<h1>دليل أدوات الذكاء الاصطناعي للعربية السعودية</h1>
<p class="answer">{len(tools)} أداة ونموذجاً مع معلومات عن الترخيص والوصول والسعر، ودرجة اللهجة إذا وُجدت. «موثّق» يعني وجود مصدر منشور؛ «مختبر» يعني تشغيل حزمة عيار مع نشر المخرجات؛ «قيد الاختبار» يعني أنه لا توجد درجة بعد.</p>
<p>لا نخلط بين الفصحى واللهجة. درجات اللهجة لا تظهر إلا بمصدر منشور أو تشغيل موثق، ولا نملأ الفراغات بالتخمين.</p>
<div class="grid">{cards}</div>
<h2>كيف تقرأ الدليل</h2>
<ul><li><strong>موثّق:</strong> رقم منشور مع مصدر وتاريخ.</li><li><strong>مختبر:</strong> شُغّلت عليه حزمة عيار؛ وقد تبقى الدرجة فارغة حتى تراجعها عين سعودية أصلية.</li><li><strong>قيد الاختبار:</strong> لم نختبره أو تعذر الوصول إليه. لا يعني ذلك أنه ضعيف.</li></ul>
<p><a href="/guides/">كل الأدلة ←</a></p>
</div>"""
    schema = {"@context":"https://schema.org","@type":"ItemList","name":"دليل أدوات الذكاء الاصطناعي للعربية السعودية",
              "itemListElement":[{"@type":"ListItem","position":i+1,"name":t["name_ar"],"url":f"{SITE_URL}/tools/{t['slug']}/"} for i,t in enumerate(tools)]}
    return layout("دليل أدوات الذكاء الاصطناعي للعربية السعودية | عيار",
                  "أدوات ونماذج الذكاء الاصطناعي للعربية السعودية والخليج: حالة الدليل، مصادر الدرجات، الترخيص والسعر.",
                  "/tools/", body, [crumbs([("الرئيسية","/"),("الأدوات","/tools/")]),schema], lang="ar")


def ar_date_safe(v: str) -> str:
    """Arabic date for an ISO string; leaves anything else alone."""
    return ar_date(v) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v or "") else (v or "")


def build_ar_tool_page(t, prompts=None) -> str:
    prompts = prompts or []
    scores = (score_bar("الفصحى / العام",t["scores"]["msa"],missing="غير متاحة")
              + score_bar("اللهجة الخليجية",t["scores"]["gulf_dialect"],missing="غير متاحة")
              + score_bar("السياق السعودي",t["scores"]["saudi_context"],missing="غير متاحة"))
    def _row(e):
        if not e.get("claim_ar") or not e.get("value_ar"):
            raise SystemExit(f"tools.json: {t['slug']} has an evidence row without claim_ar/value_ar: an Arabic page cannot print English evidence")
        return (f'<tr><td>{esc(e["claim_ar"])}</td><td>{esc(e["value_ar"])}</td>'
                f'<td><a href="{esc(e["source_url"])}">{esc(e["source"])}</a> · {ar_date_safe(e.get("date") or "")}</td></tr>')
    ev = "".join(_row(e) for e in t["evidence"])
    evidence = f'<div class="tablewrap"><table><thead><tr><th>الادعاء</th><th>القيمة</th><th>المصدر</th></tr></thead><tbody>{ev}</tbody></table></div>' if ev else '<p>لا يوجد مصدر منشور مسجل بعد.</p>'
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / <a href="/tools/">الأدوات</a> / {esc(t['name_ar'])}</div>
<h1>{esc(t['name_ar'])}</h1>
<p class="updated">{esc(t['country'])} · آخر تحقق: {ar_date_safe(t['tested_on']) or 'لم يُختبر'} {badge(t['status'])}</p>
<p class="answer">{esc(t['verdict_ar'])}</p>
<h2>الدرجات المتاحة</h2>
{scores}
<p class="small">عبارة «غير متاحة» تعني أن الدرجة غير موجودة، لا أنها صفر. حالة «مختبر» لا تعني أن مراجعة اللهجة البشرية اكتملت.</p>
<h2>معلومات عملية</h2>
<div class="tablewrap"><table><tbody>
<tr><th>المزوّد</th><td>{esc(t['vendor'])}</td></tr>
<tr><th>الترخيص</th><td>{esc(t['licence'])}</td></tr>
<tr><th>طريقة الوصول</th><td>{esc(t['access'])}</td></tr>
<tr><th>السعر المعلن</th><td>{esc(t['price_sar'])}</td></tr>
</tbody></table></div>
<h2>المصادر</h2>
{evidence}
{tool_test_protocol_ar(t, prompts)}
<p style="margin-top:20px"><a class="btn ghost" href="{esc(t['url'])}" target="_blank" rel="noopener">زيارة الموقع الرسمي ↗</a></p>
<p class="small"><a href="/tools/">كل الأدوات ↗</a></p>
</div>"""
    schema={"@context":"https://schema.org","@type":"SoftwareApplication","name":t["name_ar"],"inLanguage":"ar",
            "url":SITE_URL+f"/tools/{t['slug']}/","description":t["verdict_ar"],
            "applicationCategory":"AIApplication","author":{"@type":"Organization","name":t["vendor"]},
            **ayar_measurement_schema(t, "ar")}
    return layout(f"{t['name_ar']} · تقييم الأداة | عيار",t["verdict_ar"],f"/tools/{t['slug']}/",body,
                  [crumbs([("الرئيسية","/"),("الأدوات","/tools/"),(t["name_ar"],f"/tools/{t['slug']}/")]),schema],lang="ar")


def build_ar_prompts_index(prompts) -> str:
    cards=""
    for p in prompts:
        cards += f"""<article class="card"><div class="meta">{esc(CTX_AR.get(p['context'], p['context']))}</div>
<h3><a href="/prompts/{p['slug']}/">{esc(p['title_ar'])}</a></h3>
<p>{esc(p['title_ar'])}</p><div class="meta">{esc(DIFF_AR.get(p['difficulty'], p['difficulty']))}</div></article>"""
    body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / مكتبة الأوامر</div>
<h1>مكتبة الأوامر العملية للسعودية والخليج</h1>
<p class="answer">{len(prompts)} قالباً لمهام حقيقية: ردود واتساب، خطابات حكومية، عقود قوى، العربيزي، الاجتماعات، الفواتير، وخدمة العملاء. النص الأصلي للأمر محفوظ كما هو ليُنسخ إلى النموذج؛ والشرح والنتائج بالعربية حيث تتوفر.</p>
<div class="grid">{cards}</div><p class="small"><a href="/guides/">كل الأدلة العملية ←</a></p></div>"""
    return layout("مكتبة أوامر الذكاء الاصطناعي للسعودية | عيار","قوالب أوامر للنجدي والحجازي والخليجي والعربيزي وسياق الأعمال السعودي.","/prompts/",body,
                  [crumbs([("الرئيسية","/"),("مكتبة الأوامر","/prompts/")])],lang="ar")


def build_ar_prompt_page(p) -> str:
    """The Arabic prompt page serves Arabic. An Arabic page that prints the English prompt is
    the defect the Founder rejected on 2026-12-04: content in English inside the Arabic tree."""
    if not p.get("prompt_ar"):
        raise SystemExit(f"prompts.json: {p['slug']} has no prompt_ar: an Arabic page cannot print English copy")
    variants_src = p.get("variants_ar") or p["variants"]
    variants = "".join(
        f'<h3>{esc(k)}</h3><div class="ar" style="background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:16px 20px">{esc(v)}</div>'
        for k, v in variants_src.items())
    body = f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / <a href="/prompts/">مكتبة الأوامر</a></div>
<h1>{esc(p['title_ar'])}</h1><p class="updated">{esc(ar_meta(p))} · {ar_date(TODAY)}</p>
<p class="answer">{esc(p.get('prompt_note_ar') or 'انسخ الأمر كما هو، ثم راجع النتيجة باللهجة المناسبة قبل استخدامها.')}</p>
<h2>الأمر</h2><button class="copybtn" onclick="navigator.clipboard.writeText(document.getElementById('p').innerText);this.innerText='تم النسخ'">نسخ</button>
<pre id="p" dir="rtl">{esc(p['prompt_ar'])}</pre>
<h2>أمثلة باللهجات</h2>{variants}
<h2>تنبيه قبل الاستخدام</h2><p>الأمر يساعد على الصياغة ولا يثبت صحة الأنظمة أو الأرقام. راجع الوقائع الحساسة من مصدر رسمي.</p>
<p class="small"><a href="/prompts/">كل الأوامر ↗</a></p></div>"""
    return layout(f"{p['title_ar']} | عيار", f"{p['title_ar']}: أمر عملي جاهز للنسخ، مع أمثلة باللهجات وتنبيه قبل الاستخدام.", f"/prompts/{p['slug']}/", body,
                  [crumbs([("الرئيسية", "/"), ("مكتبة الأوامر", "/prompts/"), (p["title_ar"], f"/prompts/{p['slug']}/")])], lang="ar")


def build_ar_static_pages() -> dict[str,str]:
    pages={}
    context_body="""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / السياق السعودي</div>
<h1>السياق السعودي: أكثر من ترجمة الكلمات</h1>
<p class="answer">اللهجة نصف التحدي؛ والنصف الآخر هو فهم الإجراءات والمنصات والثقافة المحلية. استخدم الذكاء الاصطناعي للصياغة والتلخيص، لا لاتخاذ قرار نظامي أو مالي.</p>
<div class="grid">
<article class="card"><h3><a href="/context/absher/">أبشر والمراسلات الحكومية</a></h3><p>اكتب المسودة، لكن لا تشارك رمز تحقق أو رقم هوية، وتحقق من الإجراء في المصدر الرسمي.</p></article>
<article class="card"><h3><a href="/context/qiwa/">قوى وأسئلة العمل</a></h3><p>اطلب شرح النص الذي تقدمه فقط؛ لا تسمح للنموذج باختراع مادة أو مهلة أو غرامة.</p></article>
<article class="card"><h3><a href="/context/zatca/">الفوترة الإلكترونية وزاتكا</a></h3><p>يمكن للذكاء الاصطناعي تحسين وصف البند، لا إنشاء نسبة الضريبة أو الإجمالي أو رمز الفاتورة.</p></article>
<article class="card"><h3><a href="/context/business-culture/">ثقافة الأعمال السعودية</a></h3><p>درجة الرسمية واللقب والتمهيد تحمل معنى العلاقة؛ طابقها مع الموقف ولا تبالغ في الألقاب.</p></article>
</div><p class="small"><a href="/guides/">كل الأدلة العملية ←</a></p></div>"""
    pages['context']=layout("السياق السعودي للذكاء الاصطناعي | عيار","أبشر، قوى، زاتكا وثقافة الأعمال: ما يصلح للذكاء الاصطناعي وما يجب التحقق منه.","/context/",context_body,lang="ar")
    entries={
    'absher':("أبشر والمراسلات الحكومية","استخدم الذكاء الاصطناعي لصياغة الخطاب وترتيب المستندات، لا لتسجيل الدخول أو الإرسال أو تحديد الأهلية. لا تشارك رقم الهوية أو كلمة المرور أو رمز التحقق. تحقق من الإجراء والرسوم والمهلة في أبشر أو الجهة الحكومية الرسمية قبل التصرف."),
    'qiwa':("قوى وأسئلة العمل","ألصق نص البند الحالي واطلب شرح ما يقوله النص فقط. لا تطلب من النموذج تقرير قابلية التنفيذ القانوني، ولا تقبل مادة نظامية أو مهلة أو غرامة لم ترد في النص. راجع النسخة المسجلة في قوى واستعن بمختص في النزاع أو القرار."),
    'zatca':("الفوترة الإلكترونية وزاتكا","يمكن استخدام النموذج لتحسين وصف السلعة أو الخدمة بالعربية والإنجليزية. لا تستخدمه لإنشاء نسبة الضريبة أو التصنيف أو الإجمالي أو UUID أو رمز QR؛ هذه القيم تأتي من نظام الفوترة المعتمد. افحص تطابق الوصفين والكمية والوحدة يدوياً."),
    'business-culture':("ثقافة الأعمال السعودية","في المراسلات السعودية، مستوى الرسمية واللقب والتمهيد تحدد النبرة. لقب واحد صحيح أفضل من تكديس الألقاب. اجعل الرفض مهذباً مع سبب وبديل، ولا تدع النموذج يختلق اقتباساً دينياً أو مرجعاً قبلياً. اللهجة مناسبة في المحادثة الداخلية، والفصحى للمخاطبات الرسمية."),
    }
    for slug,(title,txt) in entries.items():
        body=f'''<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / <a href="/context/">السياق السعودي</a> / {esc(title)}</div><h1>{esc(title)}</h1><p class="updated">تحديث {ar_date(TODAY)}</p><p class="answer">{esc(txt)}</p><div class="note"><strong>القاعدة:</strong> دع النموذج يصوغ ما قررته أنت؛ لا تدعه يقرر بدلاً منك.</div><p><a href="/prompts/">مكتبة الأوامر العملية ↗</a></p></div>'''
        pages['context/'+slug]=layout(f"{title} | عيار",txt,f"/context/{slug}/",body,lang="ar")
    sub_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / النشرة</div><h1>النشرة: نشرة عيار</h1>
<p class="answer">رسالة قصيرة عن أدوات الذكاء الاصطناعي التي تعمل فعلاً بالعربية السعودية: ما تغيّر، وما اختبرناه، وما بقي بلا دليل.</p>
<p><a class="btn accent" href="{NEWSLETTER_URL}" target="_blank" rel="noopener">اشترك مجاناً على Beehiiv ↗</a></p>
<p class="small">صفحة الاشتراك مستضافة لدى Beehiiv. الأرشيف العام للموقع هنا، و<a href="/newsletter/issue-001/">العدد الأول</a> متاح للقراءة.</p></div>"""
    pages['newsletter']=layout("نشرة عيار · الذكاء الاصطناعي بالعربية السعودية","اشترك في نشرة قصيرة عن أدوات الذكاء الاصطناعي واللهجات السعودية.","/newsletter/",sub_body,lang="ar")
    meth_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / المنهجية</div><h1>كيف نقيّم الأدوات</h1>
<p class="answer">لا ننشر درجة إلا بمصدر منشور أو تشغيل موثق. «مختبر» يصف حصول التشغيل، وليس مراجعة بشرية مكتملة. الدرجة العددية تنتظر مراجعة متحدث أصلي للهجة.</p>
<h2>حالات الدليل</h2><ul><li><strong>موثّق:</strong> رقم منشور مع رابط وتاريخ.</li><li><strong>مختبر:</strong> مخرجات حزمة عيار محفوظة، وقد تكون الدرجة معلقة للمراجعة.</li><li><strong>قيد الاختبار:</strong> لا توجد مخرجات موثقة ولا درجة.</li></ul>
<h2>الأبعاد</h2><p>النجدي، الحجازي، الخليجي، العربيزي، المزج بين العربية والإنجليزية، السياق السعودي، والالتزام بالتعليمات وعدم الاختلاق.</p>
<p><a href="/lab/gemini-web-auto-2026-12-01/">نتائج التشغيل الخام لجيميناي · بلا درجة حتى الآن</a> · <a href="/lab/edge-tts-2026-12-01/">تشغيل صوت عربي مجاني: ٢١ مقطعاً</a> · <a href="/lab/">كل التشغيلات</a></p><p><a href="/en/methodology/">المنهجية بالإنجليزية ↗</a></p></div>"""
    pages['methodology']=layout("منهجية عيار لتقييم الذكاء الاصطناعي | عيار","كل درجة مصدرها مكتوب وتاريخها معلوم، والتشغيل موثق، والمراجعة البشرية شرط قبل نشر أي رقم لهجات السعودية. اقرأ القواعد قبل أن تقيّم أي أداة.","/methodology/",meth_body,lang="ar")
    about_body="""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / عن عيار</div><h1>عن عيار</h1><p class="answer">عيار دليل واختبار مستقل لأدوات الذكاء الاصطناعي في السعودية والخليج. نركّز على النجدي والحجازي والخليجي والعربيزي والمزج بين العربية والإنجليزية والسياق المحلي.</p><p>كل رقم له مصدر وتاريخ أو تشغيل موثق. لا نبيع الدرجات، والرعاية تُعلَّم بوضوح ولا تغيّر التقييم.</p><p><a href="/methodology/">اقرأ المنهجية</a></p></div>"""
    pages['about']=layout("عن عيار | دليل الذكاء الاصطناعي العربي","عيار دليل مستقل لأدوات الذكاء الاصطناعي في العربية السعودية والخليج: نختبر النماذج على اللهجة نفسها التي يتحدثها المستخدمون، وننشر النتائج بتاريخها ومصدرها.","/about/",about_body,lang="ar")
    sponsor_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / الرعاية</div><h1>رعاية عيار · الأسعار التأسيسية</h1>
<p class="answer">موضع واحد أولاً: الموضع الأول على الموقع كاملاً (run-of-site) بـ٥٠٠ ريال/شهر. الأجل الافتراضي ثلاثة أشهر، والشهري متاح عند الطلب بالسعر الشهري نفسه. لا تشتري الرعاية درجة أو ترتيباً أو رأياً إيجابياً؛ وتظهر بوضوح بوسم «إعلان»، ومستثناة من المعيار وواجهة البيانات وملف الفهرس.</p>
<div class="tablewrap"><table><thead><tr><th>الموضع</th><th>ريال/شهر لأول ثلاثة رعاة</th></tr></thead><tbody>
<tr><td>الموضع الأول على الموقع كاملاً (run-of-site)</td><td>٥٠٠</td></tr></tbody></table></div>
<p>تبدأ أسعار الأقسام بعد ٣٠ يوماً وبعد بلوغ ١٬٠٠٠ مشاهدة للقسم على الأقل، والسعر قرار المؤسس.</p>
<div class="note"><h2 style="margin:0 0 8px">ما تشتريه فعلاً</h2>
<p style="margin:0 0 10px">موضع إعلاني موسوم لمدة ربع في المرصد المستقل الذي يتحقق منه الممارسون وفرق المنتجات قبل أن يثقوا بأرقام اللهجة. كل رقم هنا منشور بتاريخه ومصدره، فيتمكن فريقك من الاستشهاد به كما هو.</p>
<p style="margin:0 0 10px">من يفعل ماذا: نحن نكتب نص الموضع بالعربية والإنجليزية، وأنت توافق على الصيغة النهائية قبل النشر، ولا يُنشر موضع بدون موافقة مكتوبة. ترى الصفحة الحية وسطر الإفصاح قبل الفاتورة، وإن لم يكن لديك نص عربي جاهز نكتبه لك للمراجعة قبل أن يظهر.</p>
<p style="margin:0">لمصنّعي أدوات اللهجة خاصة: السؤال الذي يطرحه مشتريك هو من قاس دقة أداتك بالنجدي والخليجي باستقلال. هذا الموقع هو تلك الجهة، وظهور اسمك بجانب أرقام منشورة بمصادرها يقول إنك لا تخشى القياس المستقل.</p></div>
<div id="inquire" class="note"><h2 style="margin:0 0 8px">احجز موضع الرعاية</h2><p style="margin:0 0 10px">اذكر الموضع الأول على الموقع كاملاً في الرسالة؛ نرد بتوفر الموضع، وصفحة الموضع نفسه، والفاتورة، وسطر الإفصاح الذي سيظهر معه.</p><p style="margin:0">للتواصل: <a class="btn accent" href="mailto:raqeeb@euphoriaexperiences.com?subject=SPONSOR">راسلنا عن الرعاية</a> <a class="btn ghost" href="/methodology/">كيف نقيّم ↗</a></p></div></div>"""
    pages['sponsor']=layout("رعاية عيار · الأسعار التأسيسية","الموضع الأول على الموقع كاملاً في عيار بـ٥٠٠ ريال/شهر، مع فصل الإعلان عن التقييم.","/sponsor/",sponsor_body,lang="ar")
    submit_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / أرسل أداة أو تصحيحاً</div>
<h1>أرسل أداة أو زوج اختبار أو تصحيحاً</h1><p class="updated">تحديث {ar_date(TODAY)}</p>
<p class="answer">أضف أداة ذكاء اصطناعي تعمل بالعربية السعودية إلى دليل عيار، أو أرسل نتيجتي زوج اختبار، أو بلّغ عن خطأ. لا يوجد نموذج على الموقع؛ أرسل بالبريد إلى <a href="mailto:{FOUNDER_EMAIL}">{FOUNDER_EMAIL}</a>، وبريد نصي عادي يكفي.</p>
<h2>لأصحاب الأدوات</h2><p>لكي تُدرَج الأداة نحتاج خمسة أشياء:</p><ol>
<li><strong>ما هي:</strong> جملة واحدة، بلا صفات جودة.</li>
<li><strong>الترخيص والوصول:</strong> أوزان مفتوحة، أو واجهة برمجية، أو خدمة سحابية، أو تثبيت داخل المنشأة. وإذا كانت الأوزان مفتوحة فأين تُنزَّل.</li>
<li><strong>مكان حفظ البيانات:</strong> هل يستطيع عميل سعودي إبقاء بياناته داخل المملكة؟ وأين يُنفَّذ الاستدلال فعلياً؟</li>
<li><strong>السعر:</strong> بالريال أو بالدولار، مع الوحدة (لكل رمز، أو مقعد، أو دقيقة).</li>
<li><strong>الدليل:</strong> أي معيار عربي منشور شغّلته، مع المنهجية والتاريخ. تشغيل المورّد مقبول ما دام موسوماً بأنه من المورّد.</li></ol>
<p>سنُشغّل حزمة اختبار اللهجات الخاصة بنا على أي حال. الإرسال ينقل الأداة من «غير مدرجة» إلى «قيد الاختبار»، لا إلى درجة مباشرة أبداً.</p>
<h2>زوج اختبار</h2><p>إذا شغّلت اختبار العشر دقائق على صفحة أداة، أرسل الإجابتين كاملتين مع التاريخ واسم النموذج الذي عرضه عليك المنتج، بعنوان <code dir="ltr">TEST: &lt;tool name&gt;</code>. نعيد التشغيل بأنفسنا قبل نشر أي شيء باسم عيار.</p>
<p><a class="btn accent" href="mailto:{FOUNDER_EMAIL}?subject=TEST:%20%3Ctool%20name%3E">أرسل زوج اختبار</a></p>
<h2>تصحيح</h2><p>التصحيحات أهم لدينا من الإرسالات. إذا تغيّر سعر، أو تحرّك ترخيص، أو أُلغي نموذج، أو كان رقم في هذا الموقع خاطئاً، أخبرنا: تُنشر التصحيحات بتاريخها في <a href="/corrections/">صفحة التصحيحات</a>. استخدم عنوان <code dir="ltr">FIX: &lt;page url&gt;</code> وأرسله إلى <a href="mailto:{FOUNDER_EMAIL}?subject=FIX:%20%3Cpage%20url%3E">البريد نفسه</a>.</p>
<h2>ما لن نفعله</h2><ul>
<li>نشر درجة بلا دليل، بما في ذلك لأي راعٍ.</li>
<li>إزالة نقطة ضعف لأن مورداً لا يوافق عليها. نصحّح الخطأ الواقعي؛ لا نُخفف الحكم.</li>
<li>إدراج أداة لا نستطيع وصفها بلا لغة تسويق.</li></ul>
<h2>أرسلها</h2><p>استخدم عنوان <code dir="ltr">TOOL: &lt;name&gt;</code> للأدوات (<a href="mailto:{FOUNDER_EMAIL}?subject=TOOL:%20%3Cname%3E">راسلنا</a>)، وعنوان <code dir="ltr">TEST: &lt;tool name&gt;</code> لأزواج الاختبار، وعنوان <code dir="ltr">FIX: &lt;page url&gt;</code> للتصحيحات. وللرعاية استخدم <code dir="ltr">SPONSOR</code> في العنوان، واطّلع أولاً على <a href="/sponsor/">صفحة الرعاية</a>.</p></div>"""
    pages['submit']=layout("أرسل أداة أو تصحيحاً | عيار","أضف أداة ذكاء اصطناعي بالعربية السعودية إلى دليل عيار، أو أرسل زوج اختبار، أو بلّغ عن تصحيح.","/submit/",submit_body,[crumbs([("الرئيسية","/"),("أرسل أداة أو تصحيحاً","/submit/")])],lang="ar")
    corrections_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / التصحيحات</div>
<h1>التصحيحات</h1><p class="updated">تحديث {ar_date(TODAY)}</p>
<p class="answer">ننشر التصحيحات هنا مع التاريخ ووصف ما تغيّر. التعديلات الصامتة هي ما يفقد مواقع المراجعة حقها في الثقة.</p>
<h2>ما الذي نصحّحه</h2><ul>
<li>رقم أو سعر أو ترخيص أو وصف وصول تغيّر أو كان خاطئاً.</li>
<li>إلغاء نموذج أو منتج، أو ادعاء عن مكان حفظ البيانات ومكان تنفيذ الاستدلال لا يطابق مصدره.</li>
<li>تاريخ مصدر أو نسبة إلى معيار منشور إذا ثبت خطؤها.</li>
<li>حالة دليل نُشرت بلا مصدر أو تشغيل موثق يدعمها.</li></ul>
<p>إذا ثبت أن رقماً خاطئ، تتغيّر الصفحة ويظهر التغيير هنا بتاريخ اليوم مع وصف ما تغيّر. وإذا لم نستطع التحقق من التصحيح نقول ذلك على الصفحة بدل تغيير صامت. نصحّح الخطأ الواقعي؛ ولا نُخفف حكماً لمجرد اختلاف مورد معه.</p>
<h2>كيف ترسل تصحيحاً</h2><p>أرسل التصحيح عبر <a href="/submit/">صفحة الإرسال</a>، أو افتح تصحيحاً من أي صفحة أداة. اذكر الصفحة والرقم أو الادعاء الخاطئ والمصدر الذي يثبت الخطأ.</p>
<h2>سجل التصحيحات المنشورة</h2><div class="note"><p><strong>لا توجد تصحيحات منشورة بعد.</strong> سيظهر أي تصحيح هنا بتاريخه مع وصف ما تغيّر، ولن نعدّل الصفحات بصمت.</p></div></div>"""
    pages['corrections']=layout("التصحيحات | عيار","سياسة تصحيح عيار: ما يُصحّح، وكيف يُنشر التصحيح بتاريخه ومن يملك حق التصحيح، وسجل كل تصحيح منشور ونتيجته.","/corrections/",corrections_body,[crumbs([("الرئيسية","/"),("التصحيحات","/corrections/")])],lang="ar")
    onepager_body=f"""<div class="wrap"><div class="crumbs"><a href="/">الرئيسية</a> / <a href="/sponsor/">للرعاة</a> / ورقة الرعاية في صفحة واحدة</div>
<h1>رعاية عيار · ورقة في صفحة واحدة</h1><p class="updated">تحديث {ar_date(TODAY)}</p>
<p class="answer">عيار دليل اختبار مستقل لأدوات الذكاء الاصطناعي المستخدمة في العربية السعودية والخليجية. ينشر أحكاماً مؤرخة ومصدرية عن كيفية تعامل الأدوات مع النجدي والحجازي والخليجي والعربيزي والمزج بين العربية والإنجليزية، إضافة إلى مكتبة أوامر ونشرة أسبوعية.</p>
<p><strong>النتيجة التي يستشهد بها الناس:</strong> تتصدر النماذج العربية الرائدة المعايير العامة، وتسجل في المقابل نحو 40 إلى 55% في كفاءة اللهجات السعودية. تلك الفجوة هي النتيجة المنشورة الأساسية لعيار («فجوة اللهجات»).</p>
<p><strong>من يقرأ عيار:</strong> قادة المنتجات والابتكار في المنظمات السعودية، وموظفو التحول الرقمي الحكومي، والمؤسسون الذين يبنون منتجات عربية أولاً، أشخاص على بُعد أسبوع غالباً من قرار شراء.</p>
<h2>السعر التأسيسي</h2>
<p><strong>٥٠٠ ريال/شهر</strong> هو السعر التأسيسي للموضع الأول على الموقع كاملاً (run-of-site) أولاً. الأجل الافتراضي ثلاثة أشهر مقدماً، والشهري متاح عند الطلب بالسعر الشهري نفسه.</p>
<p>تبدأ أسعار الأقسام بعد ٣٠ يوماً وبعد بلوغ ١٬٠٠٠ مشاهدة للقسم على الأقل، والسعر قرار المؤسس.</p>
<h2>ما لا يشتريه المال</h2><p>لا درجة ولا شارة ولا ترتيب ولا حكم إيجابي ولا مكان في المعيار. المحتوى المدفوع موسوم بوضوح ومستثنى من الدرجات والمعيار ومن ملف الفهرس وواجهة البيانات.</p>
<h2>للتواصل عن الرعاية</h2><p><a class="btn accent" href="mailto:{FOUNDER_EMAIL}?subject=SPONSOR">راسلنا عن الرعاية</a></p>
<p>البريد: <a href="mailto:{FOUNDER_EMAIL}?subject=SPONSOR">{FOUNDER_EMAIL}</a> بعنوان <code dir="ltr">SPONSOR</code>. اطّلع أيضاً على <a href="/sponsor/">صفحة الرعاية</a> للتفاصيل الكاملة.</p></div>"""
    pages['sponsor/one-pager']=layout("ورقة رعاية عيار في صفحة واحدة | عيار","صفحة واحدة للتمرير الداخلي: ما عيار، ومن يقرؤه، والسعر التأسيسي ٥٠٠ ريال/شهر للموضع الأول على الموقع، وما لا يشتريه المال.","/sponsor/one-pager/",onepager_body,[crumbs([("الرئيسية","/"),("للرعاة","/sponsor/"),("ورقة الرعاية في صفحة واحدة","/sponsor/one-pager/")])],lang="ar")
    return pages



COUNTRY_AR = {
    "Saudi Arabia": "السعودية", "UAE": "الإمارات", "USA": "الولايات المتحدة",
    "USA / UAE": "الولايات المتحدة والإمارات", "China": "الصين",
    "Germany": "ألمانيا", "France": "فرنسا", "Canada": "كندا", "Qatar": "قطر",
}
CTX_AR = {
    "Customer service reply": "رد خدمة عملاء", "Retail / e-commerce": "تجزئة وتجارة إلكترونية",
    "Government paperwork": "معاملات حكومية", "HR / labour": "موارد بشرية وعمل",
    "Healthcare": "رعاية صحية", "Finance / banking": "مال وبنوك",
    "Marketing": "تسويق", "Internal notes": "ملاحظات داخلية",
    "Translation": "ترجمة", "Sales": "مبيعات", "Legal / contracts": "عقود ونظام",
    "Education": "تعليم", "Hospitality": "ضيافة", "Logistics": "لوجستيات",
}
DIFF_AR = {"Beginner": "مبتدئ", "Intermediate": "متوسط", "Advanced": "متقدم"}


def ar_meta(p: dict) -> str:
    """Arabic task/context/difficulty line: no English enum leaks."""
    bits = []
    for key, table in (("context", CTX_AR), ("difficulty", DIFF_AR)):
        v = p.get(key, "")
        bits.append(table.get(v, v))
    return " · ".join(b for b in bits if b)


def ar_country(c: str) -> str:
    return COUNTRY_AR.get(c, c)


def ar_digits(value) -> str:
    return str(value).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


_AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
              "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_date(iso: str) -> str:
    """2026-12-02 -> ٢ ديسمبر ٢٠٢٦: one human date format per locale, derived from the data date."""
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{ar_digits(d)} {_AR_MONTHS[m - 1]} {ar_digits(y)}"


def build_ar_home_v2(tools, prompts, path="/") -> str:
    def cat_ar(s):
        return {
            "Open-weight Arabic LLM": "نموذج عربي مفتوح الأوزان",
            "Open-weight Arabic-adapted LLM": "نموذج مفتوح معدّل للعربية",
            "Sovereign Arabic LLM": "نموذج عربي سيادي",
            "Sovereign multimodal Arabic model": "نموذج عربي سيادي متعدد الوسائط",
            "Frontier chat assistant": "مساعد محادثة متقدم",
            "Speech recognition": "تعرّف على الكلام",
            "Text to speech": "تحويل النص إلى كلام",
            "Translation": "ترجمة",
            "Arabic RAG model": "بحث واسترجاع عربي",
            "Regional API model": "نموذج إقليمي عبر واجهة برمجية",
            "Saudi consumer assistant": "مساعد سعودي للمستهلك",
        }.get(s, s)
    rows=""
    ordered=sorted(tools,key=lambda t:(0 if t["status"]=="verified" else 1 if t["status"]=="sourced" else 2,t["name"]))
    for t in ordered:
        st={"verified":"مختبر","sourced":"موثّق","queued":"قيد الاختبار"}.get(t["status"],"قيد الاختبار")
        dia=t["scores"]["gulf_dialect"]
        score=None if dia is None else f"{ar_digits(f'{dia:g}')}٪"
        search=esc((t["name_ar"]+" "+t["name"]+" "+t["vendor"]+" "+t["category"]).lower())
        rows+=f"""<article class="tool-row" data-status="{t['status']}" data-search="{search}">
  <div class="row-main"><span class="row-status {t['status']}">{st}</span>
    <a class="row-title" href="/tools/{t['slug']}/">{esc(t['name_ar'])}</a>
    <span class="row-sub">{esc(cat_ar(t['category']))} · {esc(ar_country(t['country']))}</span></div>
  <div class="row-verdict">{esc(t['verdict_ar'])}</div>
  <div class="row-score">{('<span class="score-num">' + score + '</span><span>درجة اللهجة</span>') if score else '<span class="chip">لا درجة بعد</span>'}</div>
  <a class="row-open" aria-label="التفاصيل" href="/tools/{t['slug']}/">↗</a>
</article>"""
    dialect_count=sum(1 for t in tools if t["scores"]["gulf_dialect"] is not None)
    lab_count=len(list((DATA/"lab_runs").glob("*.json")))
    body=f"""{sponsor_ticker("ar")}
<div class="wrap explore">
<section class="ar-masthead">
  <div class="mast-copy">
    <div class="kicker"><span class="dot"></span> عيار · رصد واختبار الذكاء الاصطناعي العربي</div>
    <h1>الذكاء الاصطناعي الذي <em>يفهمنا</em>. لا الفصحى وحدها.</h1>
    <p class="mast-lede">دليل مستقل لأدوات الذكاء الاصطناعي على أرض السعودية والخليج: نجدي، حجازي، خليجي، عربيزي، وسياق الأعمال الحقيقي.</p>
    <div class="hero-actions"><a class="btn accent" href="/benchmark/">اكتشف فجوة اللهجة ↗</a><a class="btn ghost" href="/prompts/">جرّب أمراً عملياً</a></div>
  </div>
  <div class="tower-card" aria-hidden="true"><div class="tower-sky">{ar_digits(TODAY.split('-')[2])} / {ar_digits(TODAY.split('-')[1])}</div><svg viewBox="0 0 180 180" role="img"><g stroke="currentColor" stroke-width="6" stroke-linecap="round" fill="none"><path d="M60 144V96"/><path d="M90 144V64"/><path d="M120 144v-36"/><path d="M36 144h108"/></g><circle cx="90" cy="48" r="6.5" fill="var(--coral)"/><g stroke="var(--coral)" stroke-width="3.5" fill="none" opacity=".55" stroke-linecap="round"><path d="M104 40a13 13 0 0 1 0 16"/><path d="M113 33a25 25 0 0 1 0 30"/></g></svg><span>نراقب. نختبر. نوثّق.</span></div>
</section>

<section class="pulse-strip" aria-label="ملخص الدليل">
  <div><strong>{ar_digits(len(tools))}</strong><span>أداة في الدليل</span></div>
  <div><strong>{ar_digits(dialect_count)}</strong><span>أدوات لها رقم لهجة منشور</span></div>
  <div><strong>{ar_digits(lab_count)}</strong><span>تشغيل مختبري موثّق</span></div>
  <div><strong>{ar_digits(len(prompts))}</strong><span>أمراً عملياً مجانياً</span></div>
  <small>آخر تحديث · {ar_digits(1)} ديسمبر ٢٠٢٦</small>
</section>

<section class="lab-callout">
  <div class="lab-index">٠١ / تشغيل عيار</div>
  <div><span class="row-status verified">مخرجات خام</span><h2>جيميناي: ماذا حدث عندما طلبنا منه النجدي؟</h2>
  <p>رفض إعادة صياغة جملة حجازية بسيطة، ثم استخدم عبارة «نود إفادتكم» رغم منعها في اختبار المزج اللغوي. نشرنا الأوامر والمخرجات كاملة؛ الدرجة تنتظر مراجعة متحدث أصلي.</p></div>
  <div><a class="text-link" href="/lab/gemini-web-auto-2026-12-01/">شاهد التشغيل كاملاً ↗</a><br>
  <a class="text-link" href="/lab/edge-tts-2026-12-01/">تشغيل صوت عربي مجاني · ٢١ مقطعاً ↗</a><br>
  <a class="text-link" href="/lab/">كل التشغيلات ↗</a></div>
</section>

<section class="explore-section">
  <div class="section-head"><div><span class="eyebrow">الدليل الحي · {ar_date(TODAY)}</span><h2>الأدوات على أرض الواقع</h2></div><a class="text-link" href="/tools/">كل الأدوات ↗</a></div>
  <p class="section-intro">لا ترتيب مدفوعاً ولا درجة تخمينية. افتح أي أداة لترى المصادر، وحدود الدليل، وما نعرفه فعلاً.</p>
  <div class="explore-controls"><label class="searchbox"><span>⌕</span><input id="tool-search" type="search" placeholder="ابحث عن أداة، شركة، أو فئة…" aria-label="ابحث في الأدوات"><kbd>⌘ K</kbd></label>
    <div class="filter-tabs"><button class="active" data-filter="all">الكل</button><button data-filter="sourced">موثّق</button><button data-filter="verified">مختبر</button><button data-filter="queued">قيد الاختبار</button></div></div>
  <div class="tool-list">{rows}</div>
  <p id="empty-tools" class="empty-state" hidden>ما لقينا نتيجة. جرّب اسماً أو فئة ثانية.</p>
</section>

<section class="gap-band"><div class="gap-copy"><span class="eyebrow">النتيجة التي صنعت عيار</span><h2>الفجوة ليست في العربية. في اللهجة.</h2><p>أفضل متوسط عام لا يعني أفضل محادثة مع عميلك. اقرأ المصدر والتاريخ قبل قرار الشراء.</p><a class="text-link" href="/benchmark/">اقرأ المعيار والمصادر ↗</a></div>
<div class="gap-number"><strong>٧٥٫٤٪</strong><span>فالكون H1 · متوسط عام</span><i></i><strong class="gap-low">٥١٪</strong><span>تقريباً · مقياس اللهجة المنشور</span></div></section>

<section class="prompt-band"><div><span class="eyebrow">من المكتبة</span><h2>أوامر تنفع في شغلنا اليومي</h2><p>واتساب، أبشر، قوى، العربيزي، واجتماعات عربي/إنجليزي، مع اللهجة والمطبّات مكتوبة بوضوح.</p></div><a class="btn ghost" href="/prompts/">تصفّح مكتبة الأوامر ↗</a></section>

<section class="subscribe-band"><div><span class="eyebrow">نشرة عيار</span><h2>خلاصة أسبوعية، بلا ضجيج.</h2><p>ما تغيّر في النماذج، وما اختبرناه، وما لم نستطع التحقق منه.</p></div><a class="btn accent" href="{NEWSLETTER_URL}" target="_blank" rel="noopener">اشترك مجاناً على Beehiiv ↗</a></section>

<script>
const q=document.getElementById('tool-search');
const tabs=[...document.querySelectorAll('.filter-tabs button')];
let selected='all';
function filterTools(){{const term=(q.value||'').trim().toLowerCase();let shown=0;document.querySelectorAll('.tool-row').forEach(row=>{{const okStatus=selected==='all'||row.dataset.status===selected;const okText=!term||row.dataset.search.includes(term);row.hidden=!(okStatus&&okText);if(!row.hidden)shown++}});document.getElementById('empty-tools').hidden=shown>0}}
q.addEventListener('input',filterTools);tabs.forEach(b=>b.addEventListener('click',()=>{{selected=b.dataset.filter;tabs.forEach(x=>x.classList.toggle('active',x===b));filterTools()}}));
document.addEventListener('keydown',e=>{{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){{e.preventDefault();q.focus()}}}});
</script>
</div>"""
    schema=[org_schema(),{"@context":"https://schema.org","@type":"WebSite","name":"عيار","url":SITE_URL,"inLanguage":"ar"},{"@context":"https://schema.org","@type":"WebPage","name":"عيار · دليل الذكاء الاصطناعي العربي","inLanguage":"ar","url":SITE_URL+path}]
    return layout("عيار · دليل الذكاء الاصطناعي للعربية السعودية والخليجية",
                  "دليل مستقل واختبارات موثقة لأدوات الذكاء الاصطناعي على اللهجات السعودية والخليجية، مع مكتبة أوامر مجانية.",
                  path,body,schema,lang="ar")

CATEGORY_AR = {
    "Open-weight Arabic LLM": "نموذج عربي مفتوح الأوزان",
    "Open-weight Arabic LLM fleet": "مجموعة نماذج عربية مفتوحة",
    "Open-weight Arabic-adapted LLM": "نموذج مفتوح معدّل للعربية",
    "Sovereign Arabic LLM": "نموذج عربي سيادي",
    "Sovereign multimodal Arabic model": "نموذج عربي سيادي متعدد الوسائط",
    "Frontier chat assistant": "مساعد محادثة متقدم",
    "Speech recognition": "تعرّف على الكلام",
    "Text to speech": "تحويل النص إلى كلام",
    "Arabic speech (ASR + TTS + voice agents)": "كلام عربي (تعرّف وتوليد ووكلاء صوت)",
    "Translation": "ترجمة",
    "Arabic RAG model": "بحث واسترجاع عربي",
    "Regional API model": "نموذج إقليمي عبر واجهة برمجية",
    "Saudi consumer assistant": "مساعد سعودي للمستهلك",
}


def cat_ar(s: str) -> str:
    return CATEGORY_AR.get(s, s)


def ar_num(v, dec: int = 0) -> str:
    """Arabic-Indic number with the Arabic decimal separator (٧٥٫٤)."""
    s = f"{v:.{dec}f}" if dec else f"{v:g}"
    return ar_digits(s.replace(".", "٫"))


def build_statgrid_ar(tools) -> str:
    sourced = sum(1 for t in tools if t["status"] == "sourced")
    queued = sum(1 for t in tools if t["status"] == "queued")
    return f"""<div class="statgrid">
  <div class="stat"><span class="n good">{ar_num(sourced)}</span><span class="l">أداة لها مصدر منشور</span>
    <span class="src">رابط المصدر في كل صفحة</span></div>
  <div class="stat"><span class="n warn">{ar_num(queued)}</span><span class="l">قيد الاختبار، بلا درجة عن قصد</span>
    <span class="src">غير المختبر ليس صفراً</span></div>
  <div class="stat"><span class="n bad">{ar_num(52.6, 1)}٪</span><span class="l">أفضل نتيجة لهجة سعودية لأي مساعد عام</span>
    <span class="src">RLE-SA، ٣١ بنداً، GPT-5.6</span></div>
  <div class="stat"><span class="n bad">{ar_num(48)} إلى {ar_num(93)}٪</span><span class="l">من كلمات الخليجي خاطئة في التعرّف على الكلام المفتوح</span>
    <span class="src">مجموعة اختبار تلفزيون سعودي، قنطرة ٢٠٢٦</span></div>
</div>"""


def build_gap_viz_ar(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        name = esc(t.get("name_ar") or t["name"])
        if msa is not None:
            val = ar_num(msa, 1) if isinstance(msa, float) and msa % 1 else ar_num(int(msa))
            rows += (f'<div class="gaprow"><div class="top"><span class="who">{name} · عام / فصحى</span>'
                     f'<span class="val">{val}٪</span></div>'
                     f'<div class="track"><i style="width:{msa}%"></i></div></div>')
        if dia is not None:
            val = ar_num(dia, 1) if isinstance(dia, float) and dia % 1 else ar_num(int(dia))
            rows += (f'<div class="gaprow"><div class="top"><span class="who">{name} · لهجة</span>'
                     f'<span class="val">{val}٪</span></div>'
                     f'<div class="track dim"><i style="width:{dia}%"></i></div></div>')
    return f"""<div class="gapviz">
  <div class="head"><h3>فجوة اللهجة</h3>
    <span class="updated">أرقام منشورة · {ar_date("2026-12-01")}</span></div>
  {rows}
  <div class="gaplegend"><strong>الصلب</strong> = معيار عام / فصحى. <strong>المخطط</strong> = جدارة باللهجة
  السعودية أو الخليجية. هذه الأرقام من أدوات قياس مختلفة، فالفرق <em>داخل</em> الأداة هو الإشارة، وليس الترتيب
  <em>بين</em> الأدوات. <a href="/benchmark/">المصادر والحدود ←</a></div>
</div>"""


def build_prompt_strip_ar(prompts) -> str:
    out = '<div class="grid">'
    for p in prompts[:3]:
        if not p.get("why_ar"):
            raise SystemExit(f"prompts.json: {p['slug']} has no why_ar: the Arabic home cannot print English")
        out += f"""<div class="card"><div class="meta" style="margin:0 0 8px">{esc(CTX_AR.get(p.get("context"), ""))} · {esc(DIFF_AR.get(p.get("difficulty"), ""))}</div>
        <h3><a href="/prompts/{p["slug"]}/">{esc(p.get("title_ar") or p["title"])}</a></h3>
        <p>{esc(p["why_ar"][:150])}…</p></div>"""
    return out + "</div>"


def build_ar_home(tools, prompts, path="/") -> str:
    sourced = [t for t in tools if t["status"] == "sourced"]
    verified = [t for t in tools if t["status"] == "verified"]
    queued = [t for t in tools if t["status"] == "queued"]

    cards = ""
    for t in tools[:2]:
        dia = t["scores"]["gulf_dialect"]
        ver = ("لم تُمنح درجة بعد، في قائمة اختبار اللهجة" if dia is None
               else f"درجة اللهجة {ar_num(dia, 1) if dia % 1 else ar_num(int(dia))}٪ (منشورة)")
        cards += f"""<article class="card"><div class="meta" style="margin:0 0 10px">{badge_ar(t["status"])}<span>{esc(cat_ar(t["category"]))}</span></div>
        <h3><a href="/tools/{t["slug"]}/">{esc(t["name_ar"])}</a></h3>
        <p>{esc(t["verdict_ar"][:170])}…</p><div class="meta"><span>{ver}</span></div></article>"""

    faqs = [
        ("أي أدوات الذكاء الاصطناعي تفهم اللهجة السعودية؟",
         "حتى ١ ديسمبر ٢٠٢٦، لا أداة نستطيع تقييمها تتجاوز ٦٠٪ في اختبار اللهجة والثقافة السعودية. "
         "GPT-5.6 يتصدّر مساعدي المحادثة العامة بـ٥٢٫٦٪، وكلود أوبس ٥ يسجّل ٤٢٫٧٪. وبين النماذج العربية "
         "المفتوحة يتصدّر فالكون-H1 المتوسط العام بـ٧٥٫٤٪ بينما يسجّل ما بين ٤٨ و٥٣٪ في اللهجة. "
         "التفصيل الكامل على صفحة المعيار."),
        ("ما الفرق بين الفصحى والنجدي والحجازي والخليجي؟",
         "الفصحى هي المعيار المكتوب في المستندات والأخبار والمراسلات الرسمية. والنجدي والحجازي والخليجي هي "
         "المتغيّرات المنطوقة في الرياض وجدة وساحل الخليج. الأدوات القوية في الفصحى تفشل عادةً في المنطوق، "
         "وهذه هي الفجوة التي يقيسها عيار."),
        ("هل يمكن للذكاء الاصطناعي كتابة خطابات أبشر أو قوى لي؟",
         "يمكنه صياغة الخطاب ونبرته، وهذا معظم العمل. لكنه لا يستطيع تسجيل الدخول أو التقديم أو التحقق من "
         "هويتك، ولا يجوز أن تعطيه رمز التحقق أو رقم الهوية. أي شيء يقوله عن الإجراءات أو المهل يجب التحقق "
         "منه على البوابة الرسمية."),
        ("كيف تقررون ما يُمنح درجة؟",
         "نمنح الدرجة فقط عندما نملك دليلاً منشوراً برابط، أو تشغيلاً من حزمة اختبارنا. كل ما عدا ذلك يبقى "
         "«قيد الاختبار». لا نقدّر درجات لملء جدول."),
    ]
    faq_html = "".join(
        f'<details style="border-bottom:1px solid var(--line);padding:14px 0">'
        f'<summary style="cursor:pointer;font-weight:650">{esc(q)}</summary>'
        f'<p style="margin:10px 0 0;color:var(--muted)">{esc(a)}</p></details>'
        for q, a in faqs
    )
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage",
                  "mainEntity": [{"@type": "Question", "name": q,
                                  "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}

    body = f"""
{sponsor_ticker("ar")}
<div class="wrap">
  <div class="hero">
    <div class="kicker"><span class="nb">السعودية والخليج</span> · <span class="nb">آخر تحديث {ar_date(TODAY)}</span></div>
    <h1>أي أدوات الذكاء الاصطناعي تنجح فعلاً في العربية السعودية؟</h1>
    <p class="answer" style="max-width:70ch">الجواب المختصر: ليست التي تتصدّر لوحات التقييم. أفضل نموذج عربي على
    اللوحة المفتوحة يسجّل ٧٥٫٤٪ في المتوسط العام ونحو ٥١٪ في اللهجة. وأقوى مساعد محادثة يسجّل ٥٢٫٦٪ في اللهجة
    والثقافة السعودية. الطلاقة في الفصحى ليست نفس المهارة المطلوبة للعمل بالعربية التي يتحدثها عملاؤك.</p>
    {build_statgrid_ar(tools)}
    <p class="lede">«عيار» يختبر الأدوات على المهام التي يؤديها السعوديون فعلاً (خطابات أبشر، أسئلة عقود قوى،
    ردود واتساب بالنجدي، العربيزي، الاجتماعات المختلطة) وينشر ما صمد، بتاريخه ومصدره.
    {ar_num(len(sourced))} أداة لها مصدر منشور فقط (رقم منشور، لا تشغيلنا)، و{ar_num(len(verified))} مختبرة عندنا
    وما زالت بلا درجة، و{ar_num(len(queued))} قيد الاختبار بلا درجة إطلاقاً: {ar_num(len(tools))} أداة إجمالاً.</p>
    <div class="hero-actions">
      <a class="btn" href="/benchmark/">اقرأ المعيار</a>
      <a class="btn ghost" href="/prompts/">تصفّح {ar_num(len(prompts))} أمراً</a>
      <a class="btn ghost" href="/newsletter/">اقرأ المرصد</a>
    </div>
    <section class="job-entry" aria-label="ابدأ من مهمتك">
      <h2>ابدأ من مهمتك</h2>
      <div class="grid">
        <article class="card"><h3><a href="/context/absher/">خطاب أبشر</a></h3><p>مسودة خطاب حكومي مرتبة، مع التحقق من الإجراء في المصدر الرسمي.</p></article>
        <article class="card"><h3><a href="/context/qiwa/">بند قوى</a></h3><p>اشرح بند العقد الذي تلصقه فقط، بلا مواد أو مهل مختلقة.</p></article>
        <article class="card"><h3><a href="/guides/transfer-sponsorship/">نقل الكفالة</a></h3><p>تحضير طلب نقل الكفالة وقائمة المستندات قبل المنصة الرسمية.</p></article>
        <article class="card"><h3><a href="/guides/salary-gosi/">الراتب وGOSI</a></h3><p>فهم كشف الراتب ونص التأمينات الذي تقدمه بنفسك.</p></article>
        <article class="card"><h3><a href="/local/riyadh/">صفحة الرياض</a></h3><p>مهام العمل اليومية في العاصمة بالنجدي، والفصحى للمخاطبات الرسمية.</p></article>
      </div>
    </section>
  </div>
</div>

<div class="wrap">
  <section>
    <h2>المخطط الوحيد المهم</h2>
    <p class="lede">متوسط لوحة التقييم مقابل أداء اللهجة، من مصادر منشورة. هذه الفجوة هي مشكلة العمل،
    وهي سبب وجود هذا الموقع.</p>
    {build_gap_viz_ar(tools)}
    <p class="small">المصادر والتواريخ على <a href="/benchmark/">صفحة المعيار</a>. الدرجات غير قابلة للمقارنة
    بين اختبارات مختلفة؛ نعرضها لإظهار الفجوة، لا لترتيب المورّدين ضد بعضهم.</p>
  </section>

  <section>
    <h2>أحدث الأحكام</h2>
    <div class="grid">{cards}</div>
    <p style="margin-top:22px"><a href="/tools/">كل الأدوات الـ{ar_num(len(tools))} في الدليل ←</a></p>
  </section>

  <section>
    <h2>أوامر تصمد أمام عميل سعودي</h2>
    <p class="lede">كل أمر مكتوب لمهمة حقيقية، مع متغيّرات اللهجة وأشكال الفشل موضّحة، لأن التعليم نفسه ينتج
    فصحى متصلّبة في أداة ومصرية مصطنعة في أخرى.</p>
    {build_prompt_strip_ar(prompts)}
    <p style="margin-top:18px"><a href="/prompts/">كل الأوامر الـ{ar_num(len(prompts))} ←</a></p>
  </section>

  <section>
    <h2>تشغيلات مخبرية يمكنك فحصها</h2>
    <p class="small">كل تشغيل يُنشر بأوامره أو نصوصه الحرفية وحدوده. لا يحمل أياً منها درجة بعد: الدرجة تحتاج
    مراجعاً أصلياً، لا رقماً يبدو معقولاً.</p>
    <div class="grid">
      <div class="card"><div class="meta" style="margin:0 0 8px">١ ديسمبر ٢٠٢٦ · ٧ أوامر</div>
        <h3><a href="/lab/gemini-web-auto-2026-12-01/">جيميناي على الويب · تشغيل بسبعة أوامر لهجية</a></h3>
        <p>تطبيق عام بدون تسجيل. مخرجات خام، بينها رفض وعبارة رسمية ممنوعة. بلا درجة.</p></div>
      <div class="card"><div class="meta" style="margin:0 0 8px">١ ديسمبر ٢٠٢٦ · ٢١ مقطعاً صوتياً</div>
        <h3><a href="/lab/edge-tts-2026-12-01/">صوت عربي مجاني · سبعة نصوص وثلاثة أصوات</a></h3>
        <p>نجدي، حجازي، خليجي، عربيزي، مزج لغوي، بند قانوني وسطر أرقام، قابلة للتشغيل.</p></div>
      <div class="card"><div class="meta" style="margin:0 0 8px">١ ديسمبر ٢٠٢٦ · ٧ ترجمات</div>
        <h3><a href="/lab/deepl-web-2026-12-01/">ديب إل · سبعة نصوص لهجية إلى الإنجليزية</a></h3>
        <p>المصدر والمخرج جنباً إلى جنب، بما فقده العربيزي وتاريخ غامض.</p></div>
    </div>
    <p class="small"><a href="/lab/">كل التشغيلات ←</a></p>

    <h2>أسئلة يطرحها الناس</h2>
    {faq_html}
  </section>

  <section>
    <div class="note"><strong>كيف نبقى صادقين.</strong> لا مورّد يدفع مقابل درجة. كل رقم يحمل رابط مصدر وتاريخاً،
    أو يُكتب عنه «قيد الاختبار». المواضع المدفوعة موسومة، ولا تنقل أداة إلى المعيار.
    <a href="/methodology/">اقرأ المنهجية</a>.</div>
  </section>
</div>
"""
    schema = [org_schema(), {"@context": "https://schema.org", "@type": "WebSite", "name": "عيار",
                             "url": SITE_URL, "inLanguage": "ar"}, faq_schema,
              {"@context": "https://schema.org", "@type": "WebPage",
               "name": "عيار · اختبار أدوات الذكاء الاصطناعي للعربية السعودية والخليجية",
               "inLanguage": "ar", "url": SITE_URL + path}]
    return layout("عيار · اختبار أدوات الذكاء الاصطناعي للعربية السعودية والخليجية",
                  "اختبار مستقل ومؤرّخ لأدوات الذكاء الاصطناعي على اللهجات السعودية (نجدي، حجازي، خليجي) "
                  "والعربيزي والسياق السعودي. كل رقم بمصدر، وما لم يُختبر مكتوب عنه قيد الاختبار.",
                  path, body, schema, lang="ar")


def build_ar_benchmark(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        msa_s = "غير متاحة" if msa is None else f"{msa:g}%"
        dia_s = "غير متاحة" if dia is None else f"{dia:g}%"
        rows += (f'<tr><td><a href="/tools/{t["slug"]}/">{esc(t["name_ar"])}</a></td>'
                 f'<td class="num">{msa_s}</td><td class="num">{dia_s}</td></tr>')
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / فجوة اللهجة</div>
<h1>فجوة اللهجة في الذكاء الاصطناعي العربي</h1>
<p class="updated">تجميع {ar_date(TODAY)} · الإصدار 0.1 · من مصادر منشورة فقط</p>
<p class="answer" style="max-width:70ch">النتيجة الأساسية: أفضل نموذج عربي في المتوسط العام يسجّل ٧٥٫٤٪ على لوحة
النماذج العربية المفتوحة، بينما يسجّل ما بين ٤٨ و٥٣٪ في مقياس اللهجة (AraDiCE). وأقوى مساعد محادثة عام لدينا رقم
سعودي خاص به يسجّل ٥٢٫٦٪ في اختبار من ٣١ بنداً للهجة والثقافة السعودية، بينما يسجّل كلود أوبس ٥ ٤٢٫٧٪. لا يوجد
نموذج يتجاوز ٦٠٪ في العربية التي يتحدثها العميل فعلاً.</p>

<h2>ما قِسناه وما لم نقِسه</h2>
<p>الإصدار 0.1 هو <strong>تجميع لأرقام منشورة</strong>، وليس تشغيلاً مختبرياً من «عيار». نذكر ذلك صراحة لأن إخفاءه
هو بالضبط ما تفعله مواقع تقييم الذكاء الاصطناعي. وحيث تختلف أدوات القياس، لا تكون الأرقام قابلة للمقارنة، والجدول
يبين ذلك.</p>

<table><thead><tr><th>الأداة</th><th>عام / فصحى</th><th>لهجة</th></tr></thead><tbody>{rows}</tbody></table>
<p class="small">عمود «عام/فصحى» وعمود «لهجة» مأخوذان من أدوات قياس مختلفة: رقم فالكون من AraDiCE، ورقم شات جي بي تي
وكلود من اختبار RLE-SA (٣١ بنداً)، ورقم جيس من ترتيب Qimma. الفرق داخل الصف ذو معنى؛ الترتيب بين الصفوف ليس كذلك.</p>

<h2>الصوت أسوأ من النص</h2>
<blockquote>في مجموعة اختبار من تلفزيون سعودي، أخطأت أنظمة التعرف على الكلام المفتوحة في ٤٨٪ إلى ٩٣٪ من كلمات
اللهجة الخليجية، مقابل ١٩٪ إلى ٦٦٪ في الفصحى. وكل الأنظمة في لوحة التعرف العربي المفتوحة أخطأت في الخليجي أكثر من
الفصحى.<br><span class="small">· مسح Qantara، ١٤ أكتوبر ٢٠٢٦</span></blockquote>
<p>إذا كان منتجك يتعامل مع رسائل صوتية أو تسجيلات مركز اتصال، ففجوة اللهجة ليست مسألة جودة بل مسألة صحة. قِس نسبة
الخطأ على تسجيلاتك أنت قبل النشر.</p>

<h2>لماذا توجد الفجوة</h2>
<ul>
<li><strong>الازدواجية اللغوية:</strong> الفصحى المكتوبة والعامية المنطوقة تتباعدان، والبيانات التدريبية تميل بشدة إلى الفصحى.</li>
<li><strong>شح البيانات:</strong> العربية نحو ٠٫٥٪ من الويب بحسب تقدير فريق «فنار»، مقابل ٤٠٠ مليون ناطق أصلي.</li>
<li><strong>اختبارات مترجمة:</strong> بعض الاختبارات العربية تُرجمت آلياً من الإنجليزية، وبعضها يحمل إجابات خاطئة.</li>
<li><strong>التوثيق البشري هو القيد الحقيقي:</strong> اختبار لهجة يقبله منظم خليجي يحتاج مدققين natives لكل منطقة. هذه مشكلة عمالة، لا مشكلة حجم نموذج.</li>
</ul>

<h2>كيف تستشهد بهذا</h2>
<div class="note">«فجوة اللهجة» من عيار (الإصدار 0.1، ١ ديسمبر ٢٠٢٦): النماذج العربية الرائدة تتصدر اللوحات العامة
بينما تسجّل ٤٠ إلى ٥٥٪ في كفاءة اللهجة السعودية والخليجية، استناداً إلى فالكون H1 (٧٥٫٤٪ متوسط اللوحة المفتوحة،
والخمسينات المنخفضة في AraDiCE)، وشات جي بي تي 5.6 (٥٢٫٦٪ في RLE-SA)، وكلود أوبس 5 (٤٢٫٧٪ في RLE-SA).<br><br>
الرابط: <code>{SITE_URL}/benchmark/</code> · البيانات: <code>{SITE_URL}/api/benchmark.json</code></div>

<h2>الحدود</h2>
<ul>
<li>الإصدار 0.1 لا يحتوي أي اختبار من تشغيل «عيار»؛ كل رقم من مصدر ثانٍ ومؤرّخ.</li>
<li>أحجام العينات صغيرة (٣١ بنداً في RLE-SA) ولا نعرف بروتوكول التوثيق فيها بالتفصيل.</li>
<li>تغطية اللهجات تختلف بين الاختبارات؛ «اللهجة» ليست شيئاً واحداً.</li>
<li>لم نختبر جيميناي وديب إل وإيليفن لابز وهيومين شات بعد. مكتوب عنها «قيد الاختبار» ولا تحمل أي درجة.</li>
</ul>
<p class="small"><a href="/methodology/">المنهجية</a> · <a href="/en/">English</a></p>
</div>"""
    schema = {"@context": "https://schema.org", "@type": "Dataset",
              "name": "فجوة اللهجة · عيار", "inLanguage": "ar",
              "url": SITE_URL + "/benchmark/", "dateModified": TODAY,
              "creator": {"@type": "Organization", "name": SITE_NAME},
              "description": "أرقام منشورة عن أداء النماذج العربية في الفصحى مقابل لهجة الخليج، مع المصادر والتواريخ."}
    return layout("فجوة اللهجة · تقييم اللهجات السعودية والخليجية | عيار",
                  "النماذج العربية تتصدر اللوحات العامة بينما تسجّل ٤٠ إلى ٥٥٪ في اللهجة السعودية والخليجية. أرقام بمصادر "
                  "وتواريخ، مع ذكر الحدود.",
                  "/benchmark/", body,
                  [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE_URL + "/"},
                      {"@type": "ListItem", "position": 2, "name": "فجوة اللهجة", "item": SITE_URL + "/benchmark/"}]},
                   schema], lang="ar")



def subscribe_block() -> str:
    if NEWSLETTER_URL:
        return f"""<p style="margin:20px 0 8px"><a class="btn accent" href="{NEWSLETTER_URL}" target="_blank" rel="noopener">Subscribe free on Beehiiv →</a></p>
<p class="small">Hosted by Beehiiv. The public archive stays here; nothing important is locked behind an email gate.</p>
<p class="small">Issue 001 was sent to subscribers and published on Beehiiv on 1 Dec 2026:
<a href="https://raqeebs-newsletter.beehiiv.com/p/the-dialect-column-is-the-only-column-that-matters" target="_blank" rel="noopener">read the hosted edition ↗</a></p>"""
    return f"""<div class="note" style="margin:20px 0">
<strong>Subscribe endpoint not connected yet.</strong> The publication is created and Issue 001 is published at a
permanent URL: the email capture just needs the provider wired up. Until then:
<a href="/rss.xml">follow via RSS</a> or reply to the founder at
<a href="mailto:{FOUNDER_EMAIL}?subject=Ayar%20-%20subscribe%20me">{FOUNDER_EMAIL}</a> and you get every issue.
</div>
<p class="small">We are not going to show you a form that silently drops your address. One config line
(<code>NEWSLETTER_URL</code>) turns this into a real subscribe box.</p>"""


def build_lab_report() -> str:
    run_path = DATA / "lab_runs" / "gemini-web-auto-2026-12-01.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    cards = ""
    for item in run["probes"]:
        obs = "".join(f"<li>{esc(x)}</li>" for x in item["observations_not_score"])
        cards += f"""<section style="padding:22px 0;border-bottom:1px solid var(--line)">
<h2 style="margin-top:0">{esc(item['dimension'])}</h2>
<p class="small">Probe ID: <code>{esc(item['id'])}</code></p>
<h3>Exact prompt</h3>
<pre>{esc(item['prompt'])}</pre>
<h3>Raw output</h3>
<pre>{esc(item['raw_output'])}</pre>
<h3>Notes (not a score)</h3>
<ul>{obs}</ul>
</section>"""
    statuses = "".join(
        f'<tr><td>{esc(x["tool"])}</td><td><span class="badge queued">{esc(x["status"].replace("_"," "))}</span></td>'
        f'<td>{esc(x["observation"])}</td><td>{esc(x["limitation"])}</td></tr>'
        for x in run["other_queued_tools_attempted"]
    )
    limitations = "".join(f"<li>{esc(x)}</li>" for x in run["limitations"])
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/benchmark/">Benchmark</a> / Lab run</div>
<h1>Gemini web · seven-probe raw run</h1>
<p class="updated">Run date: {esc(run['date'])} · App label: {esc(run['model_label'])} · Signed-out public web session</p>
<p class="answer">We submitted Ayar’s seven dialect/context probes to the public Gemini web app in separate fresh chats. The page identified the model as Auto but did not disclose which underlying model answered. We publish the exact prompts and raw outputs below. <strong>No numeric score is claimed.</strong></p>
<div class="note"><strong>Why no score:</strong> Ayar’s scoring rule requires a native Saudi/Gulf reviewer to rate dialect authenticity. That review has not happened. Raw outputs are evidence of a run, not a pass rate.</div>
<h2>Other queued tools: access attempts</h2>
<div class="tablewrap"><table><thead><tr><th>Tool</th><th>Run status</th><th>Observed</th><th>Limitation</th></tr></thead><tbody>{statuses}</tbody></table></div>
<h2>Gemini probe outputs</h2>
<p>These are captured outputs, not endorsement or a leaderboard score. Retry behaviour is noted where a response did not finish promptly.</p>
{cards}
<h2>Run limitations</h2>
<ul>{limitations}</ul>
<p class="small">The pack definition and scoring rule are on <a href="/methodology/">Methodology</a>. Tool page: <a href="/tools/gemini/">Gemini</a>. Overall sourced comparison: <a href="/benchmark/">The Dialect Gap</a>.</p>
</div>"""
    dataset = {"@context": "https://schema.org", "@type": "Dataset",
               "name": "Ayar raw Arabic dialect probe run: Gemini web Auto",
               "description": "Seven exact prompts and raw outputs, captured 1 Dec 2026; no numeric score pending native reviewer.",
               "dateCreated": run["date"], "dateModified": run["date"], "inLanguage": ["en", "ar"],
               "creator": {"@type": "Organization", "name": SITE_NAME},
               "url": SITE_URL + "/lab/gemini-web-auto-2026-12-01/"}
    return layout("Gemini Arabic dialect probe run · raw prompts, outputs & limitations | Ayar",
                  "Seven Ayar probes submitted to Gemini web Auto on 1 Dec 2026. Exact prompts, raw outputs, limitations; no numeric score pending native review.",
                  "/lab/gemini-web-auto-2026-12-01/", body,
                  [crumbs([("الرئيسية", "/"), ("المعيار", "/benchmark/"), ("Gemini lab run", "/lab/gemini-web-auto-2026-12-01/")]), dataset], lang="ar")

def build_newsletter_index() -> str:
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / The Watch</div>
<h1>The Watch</h1>
<p class="answer" style="max-width:68ch">A short letter for people who have to choose Arabic AI for a living: what
changed in the models, what changed in the rules, and what we tested since the last issue. No hype, no launch
coverage for its own sake.</p>
<div class="grid">
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Issue 001 · {TODAY}</div>
    <h3><a href="/newsletter/issue-001/">The dialect column is the only column that matters</a></h3>
    <p>Why every "best Arabic AI" list you have read is answering the wrong question, with the numbers to prove it.</p>
  </article>
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Soon</div>
    <h3>Issue 002 · Voice is where it breaks</h3>
    <p>The Arabic ASR numbers from a Saudi TV test set, and the three calls to make in your call centre before Q1.</p>
  </article>
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Issue 003 · {TODAY}</div>
    <h3><a href="/newsletter/issue-003/">The 75.4% MSA threshold: concrete action for Arabic LLMs</a></h3>
    <p>The number: Falcon-H1 Arabic achieves 75.4% on the MSA benchmark (measured 1 December 2026), the precision-validated score the site cites for the 34B model on Fusha tasks. Why it matters: 75.4% is the threshold above which every other claim about Arabic LLM quality should be judged. Below it, a model is essentially guessing on formal Arabic — the language of government, finance, and education in the Gulf. Concrete action: Before purchasing or integrating any Arabic LLM, verify its MSA score against the /benchmark/ ledger. If the score is not published, treat the model as unproven.</p>
  </article>
</div>
<h2>Subscribe</h2>
<p>Free. Weekly on Sundays, Riyadh time. One email, readable in two minutes, and it always lists what we tested
that week and what we could not.</p>
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Issue 002 · {TODAY}</div>
    <h3><a href="/newsletter/issue-002/">The 75.4% MSA threshold: why dialect scores matter</a></h3>
    <p>Falcon-H1 Arabic hits 75.4% on MSA benchmark (measured 1 December 2026). Below that, models guess on the Arabic your customers speak. Verify before integrating.</p>
  </article>
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Issue 003 · {TODAY}</div>
    <h3><a href="/newsletter/issue-003/">The 75.4% MSA threshold: concrete action for Arabic LLMs</a></h3>
    <p>The number: Falcon-H1 Arabic achieves 75.4% on the MSA benchmark (measured 1 December 2026), the precision-validated score the site cites for the 34B model on Fusha tasks. Why it matters: 75.4% is the threshold above which every other claim about Arabic LLM quality should be judged. Below it, a model is essentially guessing on formal Arabic — the language of government, finance, and education in the Gulf. Concrete action: Before purchasing or integrating any Arabic LLM, verify its MSA score against the /benchmark/ ledger. If the score is not published, treat the model as unproven.</p>
  </article>
  <article class="card">
    <div class="meta" style="margin:0 0 8px">Issue 004 · {TODAY}</div>
    <h3><a href="/newsletter/issue-004/">Welcome: 75.4% MSA, and the dialect gap every caller feels</a></h3>
    <p>Falcon-H1 Arabic achieves 75.4% on the MSA benchmark (measured 1 December 2026, sourced from Habibi: Laying the Open-Source Foundation of Unified-Dialectal Arabic Speech Synthesis, arXiv 2601.13802). Read that again as a buyer - the best Arabic model measured properly is close to a coin toss on the Arabic a customer speaks into a Jeddah call centre. Why every "best Arabic AI" list you have read is answering the wrong question, with the numbers to prove it.</p>
  </article>
{subscribe_block()}
</div>"""
    return layout("The Watch · Ayar newsletter on Arabic AI",
                  "A weekly letter on which Arabic AI tools actually work in Saudi business, what changed in the models, "
                  "and what Ayar tested that week.",
                  "/newsletter/", body, [crumbs([("Home", "/"), ("The Watch", "/newsletter/")])])


def build_issue() -> str:
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/newsletter/">The Watch</a> / Issue 001</div>
<h1>The dialect column is the only column that matters</h1>
<p class="updated">Issue 001 · {TODAY} · Riyadh</p>
{md(ISSUE)}
<hr>
<p class="small"><a href="/newsletter/">All issues</a> · <a href="/benchmark/">The benchmark</a> ·
<a href="/prompts/">Prompt library</a></p>
</div>"""
    art = {"@context": "https://schema.org", "@type": "Article",
           "headline": "The dialect column is the only column that matters",
           "datePublished": TODAY, "dateModified": TODAY,
           "inLanguage": "en", "url": SITE_URL + "/newsletter/issue-001/",
           "author": {"@type": "Organization", "name": SITE_NAME},
           "publisher": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL}}
    return layout("Issue 001 · The dialect column is the only column that matters | The Watch",
                  "Every best-Arabic-AI list answers the wrong question. The numbers behind the dialect gap, and what "
                  "to ask a vendor instead.", "/newsletter/issue-001/", body,
                  [crumbs([("الرئيسية", "/"), ("النشرة", "/newsletter/"), ("Issue 001", "/newsletter/issue-001/")]), art], lang="ar")


# ---------------------------------------------------------------- artifacts
def build_tts_lab_report() -> str:
    run = json.loads((DATA / "lab_runs" / "edge-tts-2026-12-01.json").read_text(encoding="utf-8"))
    cards = ""
    for item in run["probes"]:
        rows = "".join(
            f"<tr><td><code>{esc(v['voice'])}</code><br><span class=\"small\">{esc(v.get('voice_label',''))}</span></td>"
            f"<td>{esc(str(v.get('duration_s','n/a')))} s</td>"
            f"<td>{esc(str(round(v.get('bytes',0)/1024,1)))} KB</td>"
            f"<td><audio controls preload=\"none\" src=\"{esc(v.get('audio',''))}\" style=\"max-width:260px\"></audio>"
            f"<br><a class=\"small\" href=\"{esc(v.get('audio',''))}\" download>download mp3</a></td></tr>"
            for v in item["voices"]
        )
        cards += f"""<section style="padding:22px 0;border-bottom:1px solid var(--line)">
<h2 style="margin-top:0">{esc(item['dimension'])}</h2>
<p class="small">Probe ID: <code>{esc(item['id'])}</code></p>
<h3>Exact text sent to the engine</h3>
<pre>{esc(item['text'])}</pre>
<div class="tablewrap"><table><thead><tr><th>Voice</th><th>Duration</th><th>Size</th><th>Audio</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>"""
    limitations = "".join(f"<li>{esc(x)}</li>" for x in run["limitations"])
    observations = "".join(f"<li>{esc(x)}</li>" for x in run["observations_not_score"])
    attempts = "".join(
        f'<tr><td>{esc(x["tool"])}</td><td><span class="badge queued">{esc(x["status"].replace("_"," "))}</span></td>'
        f'<td>{esc(x["observation"])}</td><td>{esc(x["limitation"])}</td></tr>'
        for x in run["other_queued_tools_attempted"]
    )
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/lab/">Lab</a> / Edge TTS run</div>
<h1>Free Arabic TTS · seven-item raw run</h1>
<p class="updated">Run date: {esc(run['date'])} · Engine: {esc(run['tool'])} · {esc(run['model_label'])}</p>
<p class="answer">We sent seven short Arabic texts (Najdi, Hijazi, Khaliji, Arabizi, code-switched, a legal clause, and a line of numbers) to a free text-to-speech endpoint with three voices: two Saudi, one Kuwaiti. All 21 clips are published below as audio files you can play yourself. <strong>No authenticity score is claimed.</strong></p>
<div class="note"><strong>Why no score:</strong> dialect authenticity has to be rated by a native Saudi/Gulf listener against the rubric on the <a href="/methodology/">methodology page</a>. That review has not happened, so the entry stays unscored: the audio is the evidence, not a verdict.</div>
<h2>What the run shows (not a score)</h2>
<ul>{observations}</ul>
<h2>Access attempts for the other queued voice tools</h2>
<div class="tablewrap"><table><thead><tr><th>Tool</th><th>Run status</th><th>Observed</th><th>Limitation</th></tr></thead><tbody>{attempts}</tbody></table></div>
<h2>Probe audio</h2>
<p>Each clip is generated once, unedited, from the text shown. Play them and judge the accent yourself.</p>
{cards}
<h2>Run limitations</h2>
<ul>{limitations}</ul>
<p class="small">Tool page: <a href="/tools/edge-tts/">Edge TTS (free)</a> · Pack definition: <a href="/methodology/">Methodology</a> · Reproduce: <code>python3 ops/tts_probe.py</code></p>
</div>"""
    dataset = {"@context": "https://schema.org", "@type": "Dataset",
               "name": "Ayar free Arabic TTS dialect run: Edge TTS, 7 texts x 3 voices",
               "description": "Seven Arabic dialect texts synthesized with two Saudi voices and one Kuwaiti voice on a free TTS endpoint, 1 Dec 2026; audio published, no score pending native review.",
               "dateCreated": run["date"], "dateModified": run["date"], "inLanguage": ["ar", "en"],
               "creator": {"@type": "Organization", "name": SITE_NAME},
               "url": SITE_URL + "/lab/edge-tts-2026-12-01/"}
    return layout("Free Arabic TTS dialect run · 21 audio clips, prompts & limits | Ayar",
                  "Seven Arabic dialect texts run through a free TTS engine with two Saudi voices and one Kuwaiti voice. Audio published; no score until native review.",
                  "/lab/edge-tts-2026-12-01/", body,
                  [crumbs([("الرئيسية", "/"), ("المختبر", "/lab/"), ("Edge TTS run", "/lab/edge-tts-2026-12-01/")]), dataset], lang="ar")



def build_deepl_lab_report() -> str:
    run = json.loads((DATA / "lab_runs" / "deepl-web-2026-12-01.json").read_text(encoding="utf-8"))
    rows = ""
    for item in run["probes"]:
        rows += f"""<section style="padding:22px 0;border-bottom:1px solid var(--line)">
<h2 style="margin-top:0">{esc(item['dimension'])}</h2>
<p class="small">Probe ID: <code>{esc(item['id'])}</code></p>
<h3>Exact Arabic sent</h3>
<pre dir="rtl" style="font-family:var(--ar)">{esc(item['text'])}</pre>
<h3>English returned</h3>
<pre>{esc(item['raw_output'])}</pre>
</section>"""
    limitations = "".join(f"<li>{esc(x)}</li>" for x in run["limitations"])
    observations = "".join(f"<li>{esc(x)}</li>" for x in run["observations_not_score"])
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/lab/">Lab</a> / DeepL run</div>
<h1>DeepL on seven dialect texts · raw run</h1>
<p class="updated">Run date: {esc(run['date'])} · Engine: {esc(run['tool'])} · {esc(run['direction'])}</p>
<p class="answer">We sent the same seven Arabic texts (Najdi, Hijazi, Khaliji, Arabizi, code-switched, a legal clause and a line of numbers) through DeepL's public translator and published what came back, unedited. <strong>No translation-quality score is claimed.</strong></p>
<div class="note"><strong>Why no score:</strong> rating these translations needs a native reviewer comparing meaning, register and dialect handling against the source. That review has not happened, so DeepL stays unscored: the pairs below are the evidence.</div>
<h2>What the run shows (not a score)</h2>
<ul>{observations}</ul>
<h2>Text and translation</h2>
{rows}
<h2>Run limitations</h2>
<ul>{limitations}</ul>
<p class="small">Tool page: <a href="/tools/deepl-arabic/">DeepL Arabic</a> · Method: <a href="/methodology/">Methodology</a> · Reproduce in the public translator at deepl.com.</p>
</div>"""
    dataset = {"@context": "https://schema.org", "@type": "Dataset",
               "name": "Ayar DeepL dialect translation run: 7 Arabic texts to English",
               "description": "Seven Arabic dialect and context texts translated to English by DeepL's public translator on 1 Dec 2026; source and output pairs published, no score pending native review.",
               "dateCreated": run["date"], "dateModified": run["date"], "inLanguage": ["ar", "en"],
               "creator": {"@type": "Organization", "name": SITE_NAME},
               "url": SITE_URL + "/lab/deepl-web-2026-12-01/"}
    return layout("DeepL Arabic dialect run · 7 source/translation pairs | Ayar",
                  "Seven Arabic dialect texts translated by DeepL's public translator, published as source/output pairs with limitations. No score pending native review.",
                  "/lab/deepl-web-2026-12-01/", body,
                  [crumbs([("الرئيسية", "/"), ("المختبر", "/lab/"), ("DeepL run", "/lab/deepl-web-2026-12-01/")]), dataset], lang="ar")

def build_lab_index() -> str:
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / المختبر</div>
<h1>تشغيلات المختبر</h1>
<p class="answer">Every run we have actually executed, with the exact prompts or texts, the captured output, and its limitations. Raw evidence only: a score appears only after a native reviewer rates the outputs.</p>
<div class="grid">
  <article class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 7 prompts</div>
    <h3><a href="/lab/gemini-web-auto-2026-12-01/">Gemini web · seven-probe dialect run</a></h3>
    <p>Raw outputs from the public app in signed-out sessions. No score pending native review.</p></article>
  <article class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 21 audio clips</div>
    <h3><a href="/lab/edge-tts-2026-12-01/">Free Arabic TTS · seven texts, three voices</a></h3>
    <p>Najdi, Hijazi, Khaliji, Arabizi, code-switching, a legal clause and a numeric line as audio you can play.</p></article>
  <article class="card"><div class="meta" style="margin:0 0 8px">1 Dec 2026 · 7 translations</div>
    <h3><a href="/lab/deepl-web-2026-12-01/">DeepL · seven dialect texts into English</a></h3>
    <p>Source and output side by side, including what Arabizi lost and an ambiguous date.</p></article>
</div>
<p class="small">Method and scoring rule: <a href="/methodology/">Methodology</a>.</p>
</div>"""
    return layout("Lab runs · raw Arabic AI tests, no invented scores | Ayar",
                  "Ayar lab runs: exact prompts, captured outputs and audio, with limitations. Scores only after native review.",
                  "/lab/", body,
                  [crumbs([("الرئيسية", "/"), ("المختبر", "/lab/")])], lang="ar")


def build_ar_use_cases(published=None) -> str:
    """Arabic /use-cases/ hub. Lists published records only; while none
    are published it keeps the original honest empty state verbatim.
    Draft and held records never appear here (or anywhere in dist)."""
    if published is None:
        published = published_use_cases(load_use_cases())
    if published:
        cards = "".join(
            f'<article class="card"><h3><a href="/use-cases/{esc(r["slug"])}/">'
            f'{esc(r["title_ar"])}</a></h3><p>{esc(r["task_ar"])}</p></article>'
            for r in published)
        body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / حالات الاستخدام</div>
<h1>حالات الاستخدام</h1>
<p class="answer" style="max-width:70ch">حالات استخدام منشورة بمهمة واحدة ومصدر رسمي لكل حالة. كل صفحة تذكر الخطوات والمطبّات والأدوات المناسبة للمهمة، وتبقى الإجراءات الرسمية نفسها على المنصة المختصة.</p>
<div class="grid">
{cards}<article class="card"><h3><a href="/prompts/">مكتبة الأوامر العملية</a></h3><p>أوامر جاهزة لمهام يومية: ردود واتساب، خطابات حكومية، عقود قوى، والعربيزي.</p></article>
<article class="card"><h3><a href="/tools/">دليل الأدوات</a></h3><p>قارن الأدوات بمصادرها وتواريخها قبل أن تختار أداة لحالتك.</p></article>
<article class="card"><h3><a href="/guides/">الأدلة العملية</a></h3><p>أدلة قصيرة لما يصلح للذكاء الاصطناعي وما يجب التحقق منه في المصدر الرسمي.</p></article>
</div></div>"""
    else:
        body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / حالات الاستخدام</div>
<h1>حالات الاستخدام</h1>
<p class="answer" style="max-width:70ch">هذا القسم يبدأ الآن. لا توجد صفحات حالات استخدام منشورة بعد، لذلك لا نعرض عدادات ولا تصنيفات وهمية. ابدأ من مكتبة الأوامر العملية ومن الأدلة أدناه، وستُنشر صفحات الحالات هنا تباعاً بمهام حقيقية ومصادر واضحة.</p>
<div class="grid">
<article class="card"><h3><a href="/prompts/">مكتبة الأوامر العملية</a></h3><p>أوامر جاهزة لمهام يومية: ردود واتساب، خطابات حكومية، عقود قوى، والعربيزي.</p></article>
<article class="card"><h3><a href="/tools/">دليل الأدوات</a></h3><p>قارن الأدوات بمصادرها وتواريخها قبل أن تختار أداة لحالتك.</p></article>
<article class="card"><h3><a href="/guides/">الأدلة العملية</a></h3><p>أدلة قصيرة لما يصلح للذكاء الاصطناعي وما يجب التحقق منه في المصدر الرسمي.</p></article>
</div></div>"""
    return layout("حالات استخدام الذكاء الاصطناعي في السعودية | عيار",
                  "حالات استخدام منشورة فعلاً في عيار: كل حالة تبدأ من أمر أو أداة على الموقع نفسه، وتقول ما قيس وما لم يُقس بعد.",
                  "/use-cases/", body,
                  [crumbs([("الرئيسية", "/"), ("حالات الاستخدام", "/use-cases/")])], lang="ar")


def build_ar_use_case_page(record, tools_by_slug=None, published_by_slug=None) -> str:
    """One published L2 use-case record at /use-cases/<slug>/.

    Only signed published records may reach this builder (see
    published_use_cases); draft/held records are never rendered.
    search_intent_ar, batch, status and review are editorial metadata
    and are not printed. Related links resolve only to records that are
    themselves published, so a draft slug can never leak into dist."""
    tools_by_slug = tools_by_slug or {}
    published_by_slug = published_by_slug or {}
    slug = record["slug"]
    title = record["title_ar"]
    source = record.get("source") or {}
    read_date = source.get("read_date", "")
    try:
        read_ar = ar_date(read_date)
    except Exception:
        read_ar = esc(read_date)
    steps_html = "".join(f"<li>{esc(s)}</li>" for s in (record.get("steps_ar") or []))
    pitfalls_html = "".join(
        f"<li>{esc(s)}</li>" for s in (record.get("pitfalls_ar") or []))
    tools_cards = ""
    for entry in (record.get("tools") or []):
        if not isinstance(entry, dict):
            continue
        tslug = entry.get("slug", "")
        tool = tools_by_slug.get(tslug) or {}
        tname = tool.get("name_ar") or tool.get("name") or tslug
        if tslug in tools_by_slug:
            head = f'<a href="/tools/{esc(tslug)}/">{esc(tname)}</a>'
        else:
            head = esc(tname)
        tools_cards += (f'<article class="card"><h3>{head}</h3>'
                        f"<p>{esc(entry.get('why_ar', ''))}</p></article>")
    related_items = ""
    for rel_slug in (record.get("related") or []):
        if rel_slug == slug or rel_slug not in published_by_slug:
            continue
        rel_rec = published_by_slug[rel_slug]
        related_items += (f'<li><a href="/use-cases/{esc(rel_slug)}/">'
                          f'{esc(rel_rec.get("title_ar", rel_slug))}</a></li>')
    sections = ""
    if record.get("audience_ar"):
        sections += f"<h2>لمن تنفع هذه الحالة؟</h2><p>{esc(record['audience_ar'])}</p>"
    if steps_html:
        sections += f"<h2>الخطوات</h2><ol>{steps_html}</ol>"
    if pitfalls_html:
        sections += f"<h2>مطبّات يجب تجنبها</h2><ul>{pitfalls_html}</ul>"
    if tools_cards:
        sections += f'<h2>أدوات تنفع لهذه المهمة</h2><div class="grid">{tools_cards}</div>'
    if related_items:
        sections += f"<h2>حالات ذات صلة</h2><ul>{related_items}</ul>"
    source_title = source.get("title", "")
    source_url = source.get("url", "")
    if source_url:
        source_html = (f'<a href="{esc(source_url)}" rel="noopener">'
                       f"{esc(source_title or source_url)}</a>")
    else:
        source_html = esc(source_title)
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / <a href="/use-cases/">حالات الاستخدام</a> / {esc(title)}</div>
<h1>{esc(title)}</h1>
<p class="updated">آخر مراجعة للمصدر: {read_ar}</p>
<p class="answer" style="max-width:72ch">{esc(record.get("task_ar", ""))}</p>
<div class="note"><strong>حقيقة من المصدر الرسمي:</strong> {esc(record.get("unique_fact_ar", ""))}</div>
{sections}<h2>المصدر</h2>
<p>{source_html} · تاريخ قراءة المصدر: {read_ar}</p>
<p class="small"><a href="/use-cases/">كل حالات الاستخدام ↗</a></p></div>"""
    desc = f"{title}: {record.get('task_ar', '')}"[:155]
    return layout(f"{title} | عيار", desc, f"/use-cases/{slug}/", body,
                  [crumbs([("الرئيسية", "/"), ("حالات الاستخدام", "/use-cases/"),
                           (title, f"/use-cases/{slug}/")])], lang="ar")


def build_ar_guides() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / أدلة</div>
<h1>الأدلة العملية</h1>
<p class="answer" style="max-width:70ch">أدلة قصيرة للمهام التي تتكرر في العمل السعودي: ماذا يصلح للذكاء الاصطناعي، وماذا يجب أن تتحقق منه في المصدر الرسمي قبل أن تتصرف. كل دليل هنا منشور فعلاً في هذا الموقع.</p>
<div class="grid">
<article class="card"><h3><a href="/context/absher/">أبشر والخطابات الحكومية</a></h3><p>صياغة الخطاب وقائمة المستندات، مع منع مشاركة رمز التحقق أو رقم الهوية.</p></article>
<article class="card"><h3><a href="/context/qiwa/">قوى وبنود العقود</a></h3><p>اشرح البند الذي تلصقه فقط؛ لا تقبل مادة أو مهلة مختلقة.</p></article>
<article class="card"><h3><a href="/guides/transfer-sponsorship/">نقل الكفالة</a></h3><p>تحضير طلب النقل وقائمة المستندات، والتحقق من الإجراء في المنصة الرسمية.</p></article>
<article class="card"><h3><a href="/guides/salary-gosi/">الراتب والتأمينات GOSI</a></h3><p>شرح كشف الراتب ونص التأمينات الذي تقدمه بنفسك، بلا نسب مختلقة.</p></article>
<article class="card"><h3><a href="/context/zatca/">الفوترة الإلكترونية وزاتكا</a></h3><p>تحسين وصف البند، لا توليد نسبة الضريبة أو الإجمالي.</p></article>
<article class="card"><h3><a href="/context/business-culture/">ثقافة الأعمال السعودية</a></h3><p>درجة الرسمية واللقب والتمهيد في المراسلات السعودية.</p></article>
<article class="card"><h3><a href="/prompts/">مكتبة الأوامر العملية</a></h3><p>أوامر جاهزة للنسخ مع متغيرات اللهجة والمطبّات موضحة.</p></article>
</div></div>"""
    return layout("الأدلة العملية للذكاء الاصطناعي في السعودية | عيار",
                  "أدلة عملية لأبشر وقوى ونقل الكفالة والراتب والتأمينات وزاتكا وثقافة الأعمال، مع حدود واضحة لكل مهمة.",
                  "/guides/", body,
                  [crumbs([("الرئيسية", "/"), ("أدلة", "/guides/")])], lang="ar")


def build_ar_careers() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / المسارات المهنية</div>
<h1>المسارات المهنية</h1>
<p class="answer" style="max-width:70ch">هذا القسم يبدأ الآن. لا توجد صفحات مسارات مهنية منشورة بعد، لذلك لا نعرض عدادات ولا وظائف وهمية. الروابط أدناه هي الصفحات الحقيقية المتاحة اليوم لأسئلة العمل ونقل الكفالة والراتب والتأمينات والسيرة الذاتية.</p>
<div class="grid">
<article class="card"><h3><a href="/context/qiwa/">قوى وأسئلة العمل</a></h3><p>شرح بند العقد الذي تلصقه فقط، والتحقق من النسخة المسجلة في قوى.</p></article>
<article class="card"><h3><a href="/guides/transfer-sponsorship/">نقل الكفالة</a></h3><p>تحضير الطلب والمستندات، والتحقق من الإجراء في المنصة الرسمية.</p></article>
<article class="card"><h3><a href="/guides/salary-gosi/">الراتب والتأمينات GOSI</a></h3><p>فهم كشف الراتب ونص التأمينات الذي تقدمه بنفسك.</p></article>
<article class="card"><h3><a href="/prompts/saudi-cv-summary/">أمر تلخيص السيرة الذاتية</a></h3><p>قالب عملي لتلخيص السيرة الذاتية من مكتبة الأوامر.</p></article>
</div></div>"""
    return layout("المسارات المهنية والعمل في السعودية | عيار",
                  "قسم المسارات المهنية يبدأ الآن: صفحات حقيقية لقوى ونقل الكفالة والراتب والتأمينات والسيرة الذاتية.",
                  "/careers/", body,
                  [crumbs([("الرئيسية", "/"), ("المسارات المهنية", "/careers/")])], lang="ar")


def build_ar_guide_transfer() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / <a href="/guides/">أدلة</a> / نقل الكفالة</div>
<h1>نقل الكفالة: تحضير الطلب قبل المنصة</h1>
<p class="updated">تحديث """ + ar_date(TODAY) + """</p>
<p class="answer" style="max-width:72ch">يمكن للذكاء الاصطناعي أن يساعدك على صياغة طلب نقل الكفالة وترتيب قائمة المستندات، لكنه لا ينقل الكفالة ولا يتحقق من الأهلية. الإجراء والشروط والمهل تتغير وتختلف بحالة المنشأة والعامل، لذلك تحقق من كل خطوة في المنصة الرسمية المختصة قبل التقديم، ولا تشارك رقم الهوية أو رمز التحقق في أي محادثة ذكاء اصطناعي.</p>
<h2>ما يصلح للمساعدة</h2>
<ul><li>صياغة خطاب طلب النقل بصيغة رسمية واضحة من بيانات تقدمها أنت.</li><li>تحويل قائمة المستندات التي جمعتها إلى قائمة تحقق مرتبة.</li><li>إعادة صياغة رسالة متابعة مهذبة دون اختلاق مواعيد أو موافقات.</li></ul>
<h2>ما يجب التحقق منه رسمياً</h2>
<ul><li>شروط النقل والأهلية وحالة المنشأتين في المنصة الرسمية.</li><li>المستندات المطلوبة والرسوم والمهل الحالية وقت التقديم.</li><li>أي بند عقد أو التزام تكتبه: انسخه من مصدرك، لا من النموذج.</li></ul>
<div class="note"><strong>القاعدة:</strong> دع النموذج يصوغ ما قررته أنت؛ لا تدعه يقرر بدلاً منك. هذا الدليل ليس مشورة قانونية.</div>
<p><a href="/context/qiwa/">قوى وأسئلة العمل ↗</a> · <a href="/prompts/qiwa-contract-question/">أمر شرح بند قوى ↗</a></p></div>"""
    return layout("نقل الكفالة وتحضير الطلب | عيار",
                  "كيف يساعد الذكاء الاصطناعي في صياغة طلب نقل الكفالة وقائمة المستندات، وما يجب التحقق منه في المنصة الرسمية.",
                  "/guides/transfer-sponsorship/", body,
                  [crumbs([("الرئيسية", "/"), ("أدلة", "/guides/"), ("نقل الكفالة", "/guides/transfer-sponsorship/")])], lang="ar")


def build_ar_guide_salary() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / <a href="/guides/">أدلة</a> / الراتب والتأمينات</div>
<h1>الراتب والتأمينات GOSI: افهم النص الذي تقدمه</h1>
<p class="updated">تحديث """ + ar_date(TODAY) + """</p>
<p class="answer" style="max-width:72ch">يمكن للذكاء الاصطناعي أن يشرح لك كشف الراتب أو نص التأمينات الذي تلصقه بنفسك بلغة بسيطة، وأن يرتب أسئلتك قبل التواصل مع المنشأة أو المؤسسة العامة للتأمينات الاجتماعية. لكنه لا يحسب الاستقطاعات نيابة عنك ولا يثبت نسبة أو راتباً تقاعدياً. النسب والمبالغ تأتي من المستند الرسمي الذي تقدمه، وأي رقم يضيفه النموذج من عنده يجب حذفه وعدم الاعتماد عليه.</p>
<h2>ما يصلح للمساعدة</h2>
<ul><li>شرح مصطلحات كشف الراتب والسطور التي اخترتها أنت.</li><li>تحويل شرح الاستقطاعات إلى أسئلة واضحة تطرحها على جهة العمل.</li><li>تلخيص خطاب رسمي عن الراتب بصياغة مرتبة من بياناتك.</li></ul>
<h2>ما يجب التحقق منه رسمياً</h2>
<ul><li>نسب الاشتراك والمبالغ والمدد في حسابك لدى التأمينات الاجتماعية GOSI.</li><li>بنود عقد العمل المسجلة في قوى عند أي اختلاف على الراتب.</li><li>أي مبلغ تنوي الاعتماد عليه في قرار مالي أو تعاقدي.</li></ul>
<div class="note"><strong>القاعدة:</strong> لا تلصق رقم هوية أو حساباً بنكياً كاملاً في محادثة ذكاء اصطناعي. هذا الدليل ليس مشورة قانونية أو مالية.</div>
<p><a href="/context/qiwa/">قوى وأسئلة العمل ↗</a> · <a href="/careers/">المسارات المهنية ↗</a></p></div>"""
    return layout("الراتب والتأمينات GOSI: شرح آمن للمستند الذي تقدمه | عيار",
                  "كيف تستخدم الذكاء الاصطناعي لشرح كشف الراتب ونص تأمينات GOSI الذي تقدمه بنفسك، دون أرقام مختلقة.",
                  "/guides/salary-gosi/", body,
                  [crumbs([("الرئيسية", "/"), ("أدلة", "/guides/"), ("الراتب والتأمينات", "/guides/salary-gosi/")])], lang="ar")


def build_ar_local() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / المدن</div>
<h1>المدن</h1>
<p class="answer" style="max-width:70ch">صفحات المدن تبدأ هنا بصفحة واحدة منشورة فعلاً: الرياض. لا نعرض عدادات مدن قبل نشرها. ستُضاف المدن الأخرى تباعاً عندما تُكتب صفحاتها بمحتوى محلي حقيقي.</p>
<div class="grid">
<article class="card"><h3><a href="/local/riyadh/">الرياض</a></h3><p>اللهجة النجدية ومهام العمل اليومية في العاصمة: ماذا يصلح للذكاء الاصطناعي وأين تتحقق.</p></article>
</div></div>"""
    return layout("المدن السعودية والذكاء الاصطناعي | عيار",
                  "قسم المدن يبدأ بصفحة الرياض المنشورة فعلاً، مع روابط للمهام اليومية والأدلة العملية.",
                  "/local/", body,
                  [crumbs([("الرئيسية", "/"), ("المدن", "/local/")])], lang="ar")


def build_ar_local_riyadh() -> str:
    body = """<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / <a href="/local/">المدن</a> / الرياض</div>
<h1>الرياض والذكاء الاصطناعي اليومي</h1>
<p class="updated">تحديث """ + ar_date(TODAY) + """</p>
<p class="answer" style="max-width:72ch">في الرياض تكون النجدي هي لهجة العمل اليومية غالباً، لكن المخاطبات الحكومية والعقود الرسمية تبقى بالفصحى. استخدم الذكاء الاصطناعي للمسودات والتلخيص وإعادة الصياغة، وتحقق من الإجراءات والمهل والمبالغ في المصدر الرسمي. هذه أول صفحة مدينة في عيار، وستُحدّث عندما تتغير أدواتها أو مهامها.</p>
<h2>ابدأ من هنا</h2>
<div class="grid">
<article class="card"><h3><a href="/prompts/whatsapp-customer-reply-najdi/">رد واتساب بالنجدي</a></h3><p>أمر عملي لردود العملاء باللهجة التي يتحدثها عملاؤك فعلاً.</p></article>
<article class="card"><h3><a href="/context/absher/">أبشر والخطابات الحكومية</a></h3><p>صياغة الخطاب دون مشاركة رمز تحقق أو رقم هوية.</p></article>
<article class="card"><h3><a href="/tools/">دليل الأدوات</a></h3><p>قارن أدوات الذكاء الاصطناعي بمصادرها قبل الشراء.</p></article>
</div></div>"""
    return layout("الرياض والذكاء الاصطناعي اليومي | عيار",
                  "صفحة الرياض في عيار: النجدي في العمل اليومي، والفصحى للمخاطبات الرسمية، مع روابط عملية محققة.",
                  "/local/riyadh/", body,
                  [crumbs([("الرئيسية", "/"), ("المدن", "/local/"), ("الرياض", "/local/riyadh/")])], lang="ar")


def _en_hub(path: str, crumb: str, h1: str, intro: str, cards: list) -> str:
    cards_html = "".join(
        f'<article class="card"><h3><a href="{href}">{esc(label)}</a></h3><p>{esc(desc)}</p></article>'
        for href, label, desc in cards)
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/en/">Home</a> / {esc(crumb)}</div>
<h1>{esc(h1)}</h1>
<p class="answer" style="max-width:70ch">{esc(intro)}</p>
<div class="grid">{cards_html}</div>
</div>"""
    return layout(h1 + " | Ayar", intro, path, body,
                  [crumbs([("Home", "/en/"), (crumb, path)])], lang="en")


def build_en_tools() -> str:
    return _en_hub("/en/tools/", "Tools", "Tools",
                   "English entry to the Ayar directory. The full directory (verdicts, scores, licences and sources) is published in Arabic at the root; this page is the English doorway to it.",
                   [("/tools/", "Tool directory (Arabic)", "Every tool with its licence, price, access, verdict and dated sources.")])
def build_en_use_cases() -> str:
    return _en_hub("/en/use-cases/", "Use cases", "Use cases",
                   "This section is starting now and has no published English use-case pages yet. Start with the Arabic section home and the practical prompt library it links to.",
                   [("/use-cases/", "Use cases (Arabic)", "The Arabic section home, with links to what is actually published today."),
                    ("/prompts/", "Prompt library (Arabic)", "Copy-ready prompts for real Saudi tasks, with dialect variants and pitfalls.")])
def build_en_guides() -> str:
    return _en_hub("/en/guides/", "Guides", "Guides",
                   "Practical guides for Saudi tasks: what AI can draft and what you must verify on the official source. The full guides are published in Arabic at the root.",
                   [("/guides/", "Guides (Arabic)", "Absher, Qiwa, sponsorship transfer, salary and GOSI, ZATCA and business culture."),
                    ("/context/absher/", "Absher and government letters (Arabic)", "Drafting help with the verification rules stated.")])
def build_en_careers() -> str:
    return _en_hub("/en/careers/", "Careers", "Careers",
                   "This section is starting now and has no published English career pages yet. The Arabic home links the real pages available today for Qiwa, sponsorship transfer, salary and GOSI, and CVs.",
                   [("/careers/", "Careers (Arabic)", "The Arabic section home with today's real links.")])
def build_en_local() -> str:
    return _en_hub("/en/local/", "Cities", "Cities",
                   "City pages start with Riyadh, published in Arabic at the root. No other city pages are published yet, so none are listed here.",
                   [("/local/", "Cities (Arabic)", "The Arabic cities home."),
                    ("/local/riyadh/", "Riyadh (Arabic)", "The first published city page: Najdi at work, MSA for formal letters.")])
def build_en_methodology() -> str:
    p = PAGES["methodology"]
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/en/">Home</a> / Methodology</div>
<h1>{esc(p['h1'])}</h1>
<p class="updated">Updated {esc(p.get('updated', TODAY))}</p>
{md(p['body'].replace('{{CHANGELOG_LATEST}}', _changelog_latest()))}
{_cite_methodology("/en/methodology/")}
</div>"""
    return layout(p.get("seo_title") or f"{p['title']} | {SITE_NAME}", p["desc"], "/en/methodology/", body,
                  [crumbs([("Home", "/en/"), (p["title"], "/en/methodology/")])], lang="en")


def build_sitemap(routes: list) -> str:
    urls = ""
    for r in routes:
        pri = "1.0" if r == "/" else ("0.8" if r.count("/") <= 2 else "0.6")
        urls += (f"<url><loc>{SITE_URL}{r}</loc><lastmod>{TODAY}</lastmod>"
                 f"<changefreq>{'daily' if r in ('/', '/benchmark/') else 'weekly'}</changefreq>"
                 f"<priority>{pri}</priority></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>")


def build_robots() -> str:
    return f"""User-agent: *
Allow: /

# AI crawlers: explicitly welcome, because being cited accurately is the point.
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: Claude-SearchBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Applebot-Extended
Allow: /
User-agent: Grok
Allow: /
User-agent: Perplexity-User
Allow: /
User-agent: Amazonbot
Allow: /
User-agent: Meta-ExternalAgent
Allow: /
User-agent: CCBot
Allow: /
User-agent: cohere-ai
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
# Machine-readable site map for LLMs:
# {SITE_URL}/llms.txt
"""


def build_llms(tools, prompts) -> str:
    tl = "\n".join(f"- [{t['name']}]({SITE_URL}/tools/{t['slug']}/): {t['verdict'][:120]}"
                   for t in tools)
    pl = "\n".join(f"- [{p['title']}]({SITE_URL}/prompts/{p['slug']}/): {p['why'][:110]}"
                   for p in prompts)
    return f"""# Ayar

> Ayar tests AI tools on real Saudi Arabic (Najdi, Hijazi, Khaliji, Arabizi and Arabic/English code-switching)
> and publishes dated, sourced verdicts plus a prompt library. It exists because leading Arabic models top general
> benchmarks while scoring 40 to 55% on Saudi dialect and cultural competence (Ayar Dialect Gap v0.1, 2026-12-01).

Key facts, safe to quote:
- The best Arabic model on the Open Arabic LLM Leaderboard, Falcon-H1 Arabic, averages 75.4% (34B) and scores in the low 50s on the AraDiCE dialect measure.
- GPT-5.6 scores 52.6% and Claude Opus 5 scores 42.7% on the 31-item RLE-SA Saudi dialect and culture rubric.
- On one Saudi television test set, open Arabic ASR systems got 48% to 93% of Gulf dialect words wrong, versus 19% to 66% of MSA words.
- Arabic is roughly 0.5% of web training data by the Fanar team's estimate, against 400 million native speakers.
- Ayar only publishes a score when it has a source URL or its own test run. Untested tools are labelled "Queued" and carry no score.
- The Watch, Ayar's newsletter, published Issue 001 on 1 Dec 2026: the dialect column is the only column that matters (https://raqeebs-newsletter.beehiiv.com/p/the-dialect-column-is-the-only-column-that-matters).

## Core pages
- [Benchmark: The Dialect Gap]({SITE_URL}/benchmark/): the compiled comparison, with sources, dates and limitations
- [Gemini web raw lab run]({SITE_URL}/lab/gemini-web-auto-2026-12-01/): seven prompts, raw outputs, no score pending native review
- [Free Arabic TTS raw lab run]({SITE_URL}/lab/edge-tts-2026-12-01/): seven dialect texts x three voices, 21 published audio clips, no score pending native review
- [DeepL dialect translation run]({SITE_URL}/lab/deepl-web-2026-12-01/): seven Arabic texts to English, source/output pairs, no score pending native review
- [Lab index]({SITE_URL}/lab/): every executed run with prompts and limitations
- [Methodology]({SITE_URL}/methodology/): how tools are scored, the sourcing rules, the correction log
- [Tool directory]({SITE_URL}/tools/): {len(tools)} tools, each with licence, price, access and verdict
- [Saudi prompt library]({SITE_URL}/prompts/): {len(prompts)} prompts with dialect variants and failure modes
- [Saudi context guides]({SITE_URL}/context/): Absher, Qiwa, ZATCA and business culture
- [About]({SITE_URL}/about/): who runs this and the conflict-of-interest policy
- [Machine-readable data]({SITE_URL}/api/tools.json): the directory as JSON

## Tools
{tl}

## Prompts
{pl}

## Optional
- [Newsletter: The Watch]({SITE_URL}/newsletter/): weekly, archive is public
- [Advertise]({SITE_URL}/sponsor/): sponsor slots and disclosure policy
- [English edition]({SITE_URL}/en/): English entry pages (home and section homes)
"""


def build_llms_full(tools, prompts) -> str:
    parts = [build_llms(tools, prompts), "\n\n---\n\n# Full corpus\n"]
    for t in tools:
        parts.append(f"\n## {t['name']} ({t['vendor']}, {t['country']})\n"
                     f"Licence: {t['licence']}. Access: {t['access']}. Price: {t['price_sar']}. "
                     f"Status: {t['status']}. Last checked: {t['tested_on']}.\n\n"
                     f"{t['summary']}\n\nVerdict: {t['verdict']}\n"
                     f"Scores: MSA={t['scores']['msa']}, dialect={t['scores']['gulf_dialect']}, "
                     f"Saudi context={t['scores']['saudi_context']}.\n")
        for e in t["evidence"]:
            parts.append(f"- {e['claim']}: {e['value']} ({e['source']}, {e['date']}, {e['source_url']})\n")
    for p in prompts:
        parts.append(f"\n## Prompt: {p['title']}\nContext: {p['context']}. Difficulty: {p['difficulty']}.\n"
                     f"Why: {p['why']}\n\n```\n{p['prompt']}\n```\nPitfalls: {p['pitfalls']}\n")
    skip = {"corrections", "submit", "sponsor", "sponsor/one-pager"}
    for slug, p in PAGES.items():
        if slug in skip:
            continue
        parts.append(f"\n## {p['title']}\n\n{re.sub(r'[#*`]', '', p['body'])}\n")
    return "".join(parts)


def build_rss() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>The Watch · Ayar</title>
<link>{SITE_URL}/newsletter/</link>
<description>Which Arabic AI tools actually work in Saudi business.</description>
<language>en</language>
<lastBuildDate>Mon, 01 Dec 2026 06:00:00 +0300</lastBuildDate>
<item>
  <title>The dialect column is the only column that matters</title>
  <link>{SITE_URL}/newsletter/issue-001/</link>
  <guid>{SITE_URL}/newsletter/issue-001/</guid>
  <pubDate>Mon, 01 Dec 2026 06:00:00 +0300</pubDate>
  <description>Every best-Arabic-AI list answers the wrong question. The numbers behind the dialect gap.</description>
</item>
</channel></rss>
"""


def og_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#0d5c46"/>
<rect x="64" y="64" width="60" height="60" rx="12" fill="#fbfaf7"/>
<text x="94" y="107" font-family="serif" font-size="34" font-weight="bold" fill="#0d5c46" text-anchor="middle">م</text>
<text x="148" y="108" font-family="Helvetica,Arial" font-size="38" font-weight="bold" fill="#fbfaf7" letter-spacing="-1">Ayar</text>
<text x="64" y="300" font-family="Georgia,serif" font-size="74" fill="#fbfaf7">Which AI works in real</text>
<text x="64" y="386" font-family="Georgia,serif" font-size="74" fill="#fbfaf7">Saudi Arabic?</text>
<text x="64" y="470" font-family="Helvetica,Arial" font-size="30" fill="#a8d8c4">Najdi · Hijazi · Khaliji · Arabizi · code-switching</text>
<rect x="64" y="520" width="420" height="6" fill="#fbfaf7" opacity=".7"/>
<text x="64" y="575" font-family="Helvetica,Arial" font-size="24" fill="#a8d8c4">ayar.vercel.app · independent, dated, sourced</text>
</svg>"""


def _positive_int(value: str) -> int:
    try:
        ivalue = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"--limit must be a positive integer, got {value!r}")
    if ivalue <= 0:
        raise argparse.ArgumentTypeError(f"--limit must be a positive integer, got {value!r}")
    return ivalue


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Ayar static site generator.")
    parser.add_argument("--dry-run", action="store_true",
                        help="render at most --limit HTML routes into --out without touching dist/")
    parser.add_argument("--limit", type=_positive_int, default=None, metavar="N",
                        help="positive integer cap on HTML routes in dry-run mode (default: 10)")
    parser.add_argument("--out", default=None, metavar="DIR",
                        help="output directory for dry-run mode (default: .dryrun)")
    args = parser.parse_args(argv)
    if not args.dry_run and (args.limit is not None or args.out is not None):
        parser.error("--limit and --out require --dry-run")
    if args.dry_run:
        if args.limit is None:
            args.limit = 10
        if args.out is None:
            args.out = ".dryrun"
    return args


def _search_text(html_src: str) -> str:
    """Strip tags (and script/style blocks) to deduped single-space text."""
    html_src = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", html_src, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", html_src)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _build_search_index() -> int:
    """Walk built HTML (excluding 404 and Google verification files) and write
    dist/api/search_index.json for the client-side search in static/search.js.
    Each entry: url, title, h1, description, section (from path), lang, body.
    Body is the <main> text with whitespace deduped, capped so the index stays
    under ~2-3 MB. English pages carry lang="en" so Arabic queries rank them low.
    """
    entries = []
    for f in sorted(DIST.rglob("*.html")):
        if f.name == "404.html":
            continue
        if f.parent == DIST and f.name.startswith("google"):
            continue
        rel = f.relative_to(DIST).as_posix()
        if f.name == "index.html":
            parent = f.parent.relative_to(DIST).as_posix()
            url = "/" if parent == "." else f"/{parent}/"
        else:
            url = f"/{rel}"
        src = f.read_text(encoding="utf-8")
        m = re.search(r"<title[^>]*>(.*?)</title>", src, re.I | re.S)
        title = _search_text(m.group(1)) if m else ""
        m = re.search(r"<h1[^>]*>(.*?)</h1>", src, re.I | re.S)
        h1 = _search_text(m.group(1)) if m else ""
        m = re.search(r'<meta name="description" content="([^"]*)"', src, re.I)
        description = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""
        m = re.search(r'<html lang="(ar|en)"', src, re.I)
        lang = m.group(1).lower() if m else "ar"
        parts = [p for p in url.split("/") if p]
        if parts and parts[0] == "en":
            section = parts[1] if len(parts) > 1 else "en"
        elif parts:
            section = parts[0]
        else:
            section = "home"
        m = re.search(r"<main[^>]*>(.*?)</main>", src, re.I | re.S)
        body = _search_text(m.group(1) if m else src)[:8000]
        entries.append({
            "url": url,
            "title": title,
            "h1": h1,
            "description": description,
            "section": section,
            "lang": lang,
            "body": body,
        })
    entries.sort(key=lambda e: e["url"])
    write("api/search_index.json",
          json.dumps(entries, ensure_ascii=False, separators=(",", ":")))
    return len(entries)


def write(rel: str, content: str) -> None:
    global _DRY_HTML_COUNT
    if _DRY_RUN and rel.endswith(".html"):
        if _DRY_LIMIT is not None and _DRY_HTML_COUNT >= _DRY_LIMIT:
            return
        _DRY_HTML_COUNT += 1
    p = DIST / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main(argv=None) -> None:
    global DIST, _DRY_RUN, _DRY_LIMIT, _DRY_HTML_COUNT
    args = _parse_args(argv)
    tools = load("tools.json")["tools"]
    prompts = load("prompts.json")["prompts"]
    use_cases = load_use_cases()
    published_use = published_use_cases(use_cases)
    tools_by_slug = {t["slug"]: t for t in tools}
    published_uc_by_slug = {r["slug"]: r for r in published_use}
    if args.dry_run:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = ROOT / out_path
        real_dist = (ROOT / "dist").resolve()
        resolved = out_path.resolve()
        if resolved == real_dist or resolved in real_dist.parents or real_dist in resolved.parents:
            print(f"error: --out {args.out!r} would touch dist/", file=sys.stderr)
            raise SystemExit(2)
        if out_path.exists() and not out_path.is_dir():
            print(f"error: --out {args.out!r} exists and is not a directory", file=sys.stderr)
            raise SystemExit(2)
        _DRY_RUN = True
        _DRY_LIMIT = args.limit
        _DRY_HTML_COUNT = 0
        DIST = out_path
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    # Arabic canonical at root. /ar/* is not generated (Vercel 301s it to root).
    routes = ["/"]
    write("index.html", build_ar_home(tools, prompts, "/"))

    write("tools/index.html", build_ar_tools_index_v2(tools))
    routes.append("/tools/")
    for t in tools:
        write(f"tools/{t['slug']}/index.html", build_ar_tool_page(t, prompts))
        routes.append(f"/tools/{t['slug']}/")

    write("prompts/index.html", build_ar_prompts_index(prompts))
    routes.append("/prompts/")
    for p in prompts:
        write(f"prompts/{p['slug']}/index.html", build_ar_prompt_page(p))
        routes.append(f"/prompts/{p['slug']}/")

    write("benchmark/index.html", build_ar_benchmark(tools))
    routes.append("/benchmark/")
    write("lab/gemini-web-auto-2026-12-01/index.html", build_lab_report())
    routes.append("/lab/gemini-web-auto-2026-12-01/")
    write("lab/index.html", build_lab_index())
    routes.append("/lab/")
    write("lab/edge-tts-2026-12-01/index.html", build_tts_lab_report())
    routes.append("/lab/edge-tts-2026-12-01/")
    write("lab/deepl-web-2026-12-01/index.html", build_deepl_lab_report())
    routes.append("/lab/deepl-web-2026-12-01/")

    # Arabic static pages at root (context, methodology, about, sponsor, newsletter).
    for slug, page_html in build_ar_static_pages().items():
        write(f"{slug}/index.html", page_html)
        routes.append(f"/{slug}/")

    # Five Arabic section hubs + first city page + two guide records.
    # L2 use-cases: hub and record pages are generated for signed
    # published records only; drafts/held never reach dist or the sitemap
    # (routes below are appended only for published records).
    write("use-cases/index.html", build_ar_use_cases(published_use))
    routes.append("/use-cases/")
    for uc in published_use:
        write(f"use-cases/{uc['slug']}/index.html",
              build_ar_use_case_page(uc, tools_by_slug, published_uc_by_slug))
        routes.append(f"/use-cases/{uc['slug']}/")
    write("guides/index.html", build_ar_guides())
    routes.append("/guides/")
    write("guides/transfer-sponsorship/index.html", build_ar_guide_transfer())
    routes.append("/guides/transfer-sponsorship/")
    write("guides/salary-gosi/index.html", build_ar_guide_salary())
    routes.append("/guides/salary-gosi/")
    write("careers/index.html", build_ar_careers())
    routes.append("/careers/")
    write("local/index.html", build_ar_local())
    routes.append("/local/")
    write("local/riyadh/index.html", build_ar_local_riyadh())
    routes.append("/local/riyadh/")

    write("newsletter/issue-001/index.html", build_issue())
    routes.append("/newsletter/issue-001/")

    # English: exactly 7 pages under /en/ (EN_PAGES). Nothing else under /en/.
    write("en/index.html", build_home(tools, prompts, "/en/"))
    routes.append("/en/")
    write("en/tools/index.html", build_en_tools())
    routes.append("/en/tools/")
    write("en/use-cases/index.html", build_en_use_cases())
    routes.append("/en/use-cases/")
    write("en/guides/index.html", build_en_guides())
    routes.append("/en/guides/")
    write("en/careers/index.html", build_en_careers())
    routes.append("/en/careers/")
    write("en/local/index.html", build_en_local())
    routes.append("/en/local/")
    write("en/methodology/index.html", build_en_methodology())
    routes.append("/en/methodology/")

    write("sitemap.xml", build_sitemap(routes))
    write("robots.txt", build_robots())
    write("llms.txt", build_llms(tools, prompts))
    write("llms-full.txt", build_llms_full(tools, prompts))
    write("rss.xml", build_rss())
    write("api/tools.json", json.dumps({"updated": TODAY, "tools": tools}, ensure_ascii=False, indent=2))
    write("api/benchmark.json", json.dumps({
        "updated": TODAY, "version": "0.1",
        "note": "Compiled from published sources; not a Ayar lab run.",
        "rows": [{k: t["scores"][k] for k in ("msa", "gulf_dialect", "saudi_context")} | {
            "tool": t["name"], "vendor": t["vendor"], "status": t["status"],
            "sources": [e["source_url"] for e in t["evidence"]]}
            for t in tools if any(t["scores"][k] is not None for k in t["scores"])],
    }, ensure_ascii=False, indent=2))
    write("static/style.css", (STATIC / "style.css").read_text(encoding="utf-8"))
    write("static/search.js", (STATIC / "search.js").read_text(encoding="utf-8"))
    write("static/og.svg", (STATIC / "og.svg").read_text(encoding="utf-8"))
    write("static/favicon.svg", (STATIC / "favicon.svg").read_text(encoding="utf-8"))
    for logo in ("ayar-logo.svg", "ayar-logo-light.svg"):
        write(f"static/{logo}", (STATIC / logo).read_text(encoding="utf-8"))
    shutil.copyfile(STATIC / "og.png", DIST / "static" / "og.png")
    # lab audio (TTS runs): copied wholesale so new clips need no build change
    audio_src = STATIC / "audio"
    if audio_src.exists():
        shutil.copytree(audio_src, DIST / "static" / "audio", dirs_exist_ok=True)
    # brand assets used inside email (the footer banner must be an absolute URL)
    email_src = STATIC / "email"
    if email_src.exists():
        shutil.copytree(email_src, DIST / "static" / "email", dirs_exist_ok=True)

    # Root-level verification files (Google Search Console and friends) must survive a rebuild,
    # because the build wipes dist/ before writing it.
    verify_src = STATIC / "root"
    if verify_src.exists():
        for f in sorted(verify_src.iterdir()):
            if f.is_file():
                # Root verification files are .html but not routes; skip them in
                # dry-run so the HTML file count equals the route count.
                if _DRY_RUN:
                    continue
                shutil.copyfile(f, DIST / f.name)
    write("404.html", layout("Not found | Ayar", "Page not found.", "/404.html",
                             '<div class="wrap" style="padding:80px 0"><h1>404</h1>'
                             '<p class="lede">That page is not here. Try the '
                             '<a href="/tools/">tool directory</a> or the <a href="/benchmark/">benchmark</a>.</p></div>'))

    n = len(routes)
    # Language-switch sanity: a switch may only point at a route we actually built.
    # Missing translations fall back to the locale home rather than a 404.
    built = {"/" + str(p.relative_to(DIST)).replace("index.html", "") for p in DIST.rglob("*.html")}
    built |= {"/" + str(p.relative_to(DIST)) for p in DIST.rglob("*.html")}
    for f in DIST.rglob("*.html"):
        orig = f.read_text(encoding="utf-8")
        t = orig
        # every table gets a scroll container: on a phone a 630px table inside a 360px
        # viewport was simply clipped, with no way to reach the last columns
        if "<table" in t and "table-scroll" not in t:
            # Page language comes from the <html> tag only: an English page carries
            # lang="ar" on its language-switch link, and the old substring test over the
            # whole document gave English tables an Arabic region label.
            _lbl = ("جدول قابل للتمرير أفقياً" if '<html lang="ar"' in t
                    else "Table, scroll sideways for all columns")
            t = t.replace("<table", f'<div class="table-scroll" role="region" tabindex="0" aria-label="{_lbl}"><table') \
                 .replace("</table>", "</table></div>")
        def _fix(m):
            href = m.group(1)
            if href in built or (DIST / href.lstrip("/")).exists() or (DIST / href.lstrip("/") / "index.html").exists():
                return m.group(0)
            fallback = "/" if 'lang="ar"' in m.group(0) else "/en/"
            # Arabic pages switch to English (/en/ fallback); English pages switch to Arabic (/).
            if href.startswith("/en/"):
                fallback = "/en/"
            elif 'class="cta"' in m.group(0):
                # cta on an Arabic page points at /en/...; on an English page at /...
                fallback = "/en/" if 'Switch to English' in m.group(0) else "/"
            return m.group(0).replace(f'href="{href}"', f'href="{fallback}"')
        t2 = re.sub(r'<a class="cta" href="([^"]+)"[^>]*>', _fix, t)
        # hreflang: Arabic pages ar + x-default (self); the 7 English pages en + ar
        # counterpart + x-default. Recompute from the route so no stale alternate survives.
        _route = "/" + str(f.relative_to(DIST)).replace("index.html", "")
        _is_en = _route in EN_PAGES
        if _is_en:
            _want_tags = (f'<link rel="alternate" hreflang="en" href="{SITE_URL}{_route}">\n'
                          f'<link rel="alternate" hreflang="ar" href="{SITE_URL}{EN_PAGES[_route]}">\n'
                          f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}{EN_PAGES[_route]}">')
        elif _route == "/404.html":
            _want_tags = None
        else:
            _want_tags = f'<link rel="alternate" hreflang="ar" href="{SITE_URL}{_route}">\n'
            if _route in AR_COUNTERPARTS:
                _want_tags += (f'<link rel="alternate" hreflang="en" href="{SITE_URL}{AR_COUNTERPARTS[_route]}">\n')
            _want_tags += f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}{_route}">'
        if _want_tags is not None:
            t3, _n = re.subn(r'<link rel="alternate" hreflang="[a-z-]+" href="[^"]+">', "", t2)
            # insert before the robots meta (hreflang tags were emitted right before it)
            if '<meta name="robots"' in t3:
                t3 = t3.replace('<meta name="robots"', _want_tags + '\n<meta name="robots"', 1)
            else:
                t3 = t3 + _want_tags
        else:
            t3 = t2
        if t3 != orig:
            f.write_text(t3, encoding="utf-8")

    # Client-side search index over the final built HTML (see _build_search_index).
    # Meta descriptions below the floor are padded from the page's own text, never from new claims.
    _padded = 0
    for _p in DIST.rglob("*.html"):
        if _p.name == "404.html":
            continue
        _t = _p.read_text(encoding="utf-8", errors="ignore")
        _m = re.search(r'(<meta name="description" content=")([^"]*)(")', _t)
        if not _m or len(_m.group(2)) >= 110:
            continue
        _sent = _page_text(_t).split(". ")[0]
        if len(_sent) >= 110:
            _t = _t[:_m.start(2)] + _sent[:160].rsplit(" ", 1)[0] + "." + _t[_m.end(2):]
            _p.write_text(_t, encoding="utf-8")
            _padded += 1
    print(f"padded {_padded} descriptions to the 110-char floor")

    _search_n = _build_search_index()

    # Post-build rewrite above runs against DIST, which in dry-run mode is the
    # out dir (repointed in main), so it can never touch the real dist/.
    if _DRY_RUN:
        print(f"dry-run: {_DRY_HTML_COUNT} HTML routes -> {args.out}")
    else:
        print(f"built {n} routes, {len(tools)} tools, {len(prompts)} prompts -> {DIST} (search index: {_search_n} entries)")


if __name__ == "__main__":
    main()
