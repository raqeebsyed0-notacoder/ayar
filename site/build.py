#!/usr/bin/env python3
"""Marqab static site generator.

Reads data/*.json + content/*.py, writes dist/. No framework, no node_modules.
An agent can add a tool by editing data/tools.json and re-running `python3 site/build.py`.
"""
from __future__ import annotations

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

# Production URL. Override with SITE_URL=... once a custom domain is attached.
SITE_URL = os.environ.get("SITE_URL", "https://marqab-orpin.vercel.app").rstrip("/")
SITE_NAME = "Marqab"
# Newsletter: Beehiiv hosted subscribe page is the free public signup route.
# Override these with deployment env vars if the publication changes.
NEWSLETTER_URL = os.environ.get("NEWSLETTER_URL", "https://raqeebs-newsletter.beehiiv.com/subscribe").rstrip("/")
NEWSLETTER_PROVIDER = os.environ.get("NEWSLETTER_PROVIDER", "beehiiv")
FOUNDER_EMAIL = os.environ.get("MARQAB_EMAIL", "raqeeb@euphoriaexperiences.com")
TAGLINE = "Tested AI that works in real Saudi Arabic"
TODAY = "2026-12-01"

sys_path_insert = None
import sys
sys.path.insert(0, str(ROOT / "content"))
import pages as PAGES_MOD  # noqa: E402

PAGES = PAGES_MOD.PAGES
ISSUE = PAGES_MOD.ISSUE


# ---------------------------------------------------------------- helpers
def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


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


def score_bar(label: str, val, note: str = "") -> str:
    if val is None:
        return (
            f'<div class="score"><span class="label">{esc(label)}</span>'
            f'<span class="bar"><i style="width:0"></i></span>'
            f'<span class="val" style="color:var(--muted)">—</span></div>'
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


NAV = [
    ("/tools/", "Tools"),
    ("/prompts/", "Prompts"),
    ("/benchmark/", "Benchmark"),
    ("/context/", "Saudi Context"),
    ("/newsletter/", "The Watch"),
    ("/methodology/", "Method"),
]


def layout(title: str, desc: str, path: str, body: str, schema: list | None = None,
           lang: str = "en", extra_head: str = "") -> str:
    canonical = SITE_URL + path
    ar_alt = f'<link rel="alternate" hreflang="ar" href="{SITE_URL}/ar/">' if lang == "en" else \
             f'<link rel="alternate" hreflang="en" href="{SITE_URL}/">'
    nav_html = "".join(
        f'<a href="{href}"{" class=\'on\'" if path.startswith(href) else ""}>{esc(label)}</a>'
        for href, label in NAV
    )
    ld = ""
    for s in (schema or []):
        ld += f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>\n'
    dir_attr = ' dir="rtl"' if lang == "ar" else ""
    return f"""<!doctype html>
<html lang="{lang}"{dir_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
{ar_alt}
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE_URL}/static/og.svg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME} — The Watch" href="{SITE_URL}/rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Geist+Mono:wght@400;500&family=Noto+Naskh+Arabic:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/static/style.css">
{ld}{extra_head}
</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="/"><span class="mark">م</span> {SITE_NAME}</a>
  <nav class="main">{nav_html}<a href="/sponsor/">Advertise</a>{'<a href="/ar/">العربية</a>' if lang == 'en' else '<a href="/">EN</a>'}</nav>
</div></header>
<main>
{body}
</main>
<footer class="site"><div class="wrap">
  <div><strong>{SITE_NAME}</strong> — {TAGLINE}.<br>
  <span class="small">Independent. Every score is sourced or marked untested. Last full pass {TODAY}.</span></div>
  <div class="small">
    <a href="/methodology/">Methodology</a> · <a href="/about/">About</a> · <a href="/submit/">Submit a tool</a><br>
    <a href="/sponsor/">Advertise</a> · <a href="/llms.txt">llms.txt</a> · <a href="/rss.xml">RSS</a>
  </div>
</div></footer>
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
def build_home(tools, prompts) -> str:
    sourced = [t for t in tools if t["status"] == "sourced"]
    queued = [t for t in tools if t["status"] != "sourced"]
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
  <div class="meta"><span>Not scored yet — queued for the dialect pack</span></div>
</div>"""

    faqs = [
        ("Which AI tools actually understand Saudi dialect?",
         "As of 1 December 2026, none of the tools we could score clears 60% on a Saudi dialect and culture rubric. "
         "OpenAI's GPT-5.6 leads the frontier chat models at 52.6%, Claude Opus 5 scores 42.7%. Among open-weight "
         "Arabic models, Falcon-H1 Arabic tops the general leaderboard at 75.36% while scoring in the low 50s on dialect. "
         "Full breakdown on the benchmark page."),
        ("What is the difference between MSA and Najdi, Hijazi and Khaliji?",
         "MSA (Fusha) is the written standard used in documents, news and formal correspondence. Najdi, Hijazi and "
         "Khaliji are the spoken varieties of Riyadh, Jeddah and the Gulf coast. Tools that are strong in MSA routinely "
         "fail on the spoken varieties, which is the gap Marqab measures."),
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
    website = {
        "@context": "https://schema.org", "@type": "WebSite",
        "name": SITE_NAME, "url": SITE_URL,
        "potentialAction": {"@type": "SearchAction",
                            "target": SITE_URL + "/tools/?q={search_term_string}",
                            "query-input": "required name=search_term_string"},
    }

    body = f"""
<div class="wrap">
  <div class="hero">
    <div class="kicker">Saudi Arabia &amp; the Gulf · Updated {TODAY}</div>
    <h1>Which AI tools actually work in real Saudi Arabic?</h1>
    <p class="answer" style="max-width:70ch">Short answer: not the ones the leaderboards recommend. The best Arabic
    model on the open leaderboard scores 75.4% overall and around 51% on dialect. The strongest frontier chatbot
    scores 52.6% on Saudi dialect and cultural competence. Fluency in MSA is not the same skill as working in the
    Arabic your customers actually speak.</p>
    {build_statgrid(tools)}
    <p class="lede">{SITE_NAME} tests tools on the tasks Saudis actually do — Absher letters, Qiwa contract questions,
    Najdi WhatsApp replies, Arabizi, code-switched meetings — and publishes what held up, with dates and sources.
    {len(sourced)} tools have evidence. {len(queued)} are queued and honestly labelled.</p>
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
    problem — and the reason this site exists.</p>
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
    <p class="lede">Each one is written for a real task, with the dialect variants and the failure modes spelled out —
    because the same instruction produces stiff MSA in one tool and fake Egyptian in another.</p>
    {build_prompt_strip(prompts)}
    <p style="margin-top:18px"><a href="/prompts/">All {len(prompts)} prompts →</a></p>
  </section>

  <section>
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
        "Marqab — Tested AI for Saudi &amp; Gulf Arabic (Najdi, Hijazi, Khaliji)",
        "Independent, dated testing of AI tools on real Saudi Arabic: Najdi, Hijazi, Khaliji, Arabizi and code-switching. "
        "Benchmark, directory and prompt library. Updated 1 December 2026.",
        "/", body, [org_schema(), website, faq_schema],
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
    queued = sum(1 for t in tools if t["status"] != "sourced")
    return f"""<div class="statgrid">
  <div class="stat"><span class="n good">{sourced}</span><span class="l">tools with published evidence</span>
    <span class="src">source URL on every page</span></div>
  <div class="stat"><span class="n warn">{queued}</span><span class="l">queued, deliberately unscored</span>
    <span class="src">untested is not zero</span></div>
  <div class="stat"><span class="n bad">52.6%</span><span class="l">best Saudi dialect score of any frontier assistant</span>
    <span class="src">RLE-SA, 31 items, GPT-5.6</span></div>
  <div class="stat"><span class="n bad">48–93%</span><span class="l">of Gulf dialect words wrong in open speech recognition</span>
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
  dialect competence. These come from different instruments, so the gap <em>within</em> a tool is the signal — not the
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
        cards += f"""<article class="card tool-card" data-cat="{esc(t['category'])}">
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
status: Sourced (published evidence), Lab-tested (our own run), or Queued (not tested yet — no score, no guess).</p>
<div class="filters"><button class="on" data-f="all">All</button>{chips}</div>
<div class="grid">{cards}</div>
<h2>How to read this directory</h2>
{md('''
**Sourced** means a number came from a published benchmark, the vendor's own tables, or a peer-reviewed paper, and the URL is on the tool page. **Lab-tested** means Marqab ran its own dialect pack. **Queued** means we have not tested it and will not invent a figure.

The single most useful filter is not the category — it is the dialect column. A tool that tops a general Arabic leaderboard can still be the wrong choice for a Najdi call centre.
''')}
<script>
document.querySelectorAll('.filters button').forEach(b=>b.addEventListener('click',()=>{{
  document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));
  b.classList.add('on');
  const f=b.dataset.f;
  document.querySelectorAll('.tool-card').forEach(c=>{{
    c.classList.toggle('hidden', f!=='all' && c.dataset.cat!==f);
  }});
}}));
</script>
</div>"""
    return layout("AI tools for Saudi dialect & Arabic — tested directory",
                  f"{len(tools)} AI tools assessed for Najdi, Hijazi and Khaliji Arabic, Saudi context, licences and "
                  "data residency. Sourced or queued, never estimated.",
                  "/tools/", body, [crumbs([("Home", "/"), ("Tools", "/tools/")]),
                                    {"@context": "https://schema.org", "@type": "ItemList",
                                     "name": "AI tools for Saudi Arabic",
                                     "itemListElement": [
                                         {"@type": "ListItem", "position": i + 1, "name": t["name"],
                                          "url": f"{SITE_URL}/tools/{t['slug']}/"} for i, t in enumerate(tools)]}])


def build_tool_page(t) -> str:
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
<div><dt>Last checked</dt><dd class="num">{esc(t['tested_on'] or '—')}</dd></div>
</dl>"""
    app_schema = {
        "@context": "https://schema.org", "@type": "SoftwareApplication",
        "name": t["name"], "applicationCategory": "AIApplication",
        "operatingSystem": "Web / API", "inLanguage": ["ar", "en"],
        "url": t["url"], "description": t["summary"],
        "author": {"@type": "Organization", "name": t["vendor"]},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR",
                   "description": t["price_sar"]},
    }
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / <a href="/tools/">Tools</a> / {esc(t['name'])}</div>
<h1>{esc(t['name'])} <span style="font-family:var(--ar);font-size:.6em;color:var(--muted)">{esc(t['name_ar'])}</span></h1>
<p class="updated">Last checked {esc(t['tested_on'] or 'not yet')} · Confidence: {esc(t['confidence'])} · {badge(t['status'])}</p>
<p class="answer">{esc(t['verdict'])}</p>
<p dir="rtl" class="ar">{esc(t['verdict_ar'])}</p>
<div class="split">
  <div>
    <h2>What it is</h2>
    <p>{esc(t['summary'])}</p>
    <h2>Scores</h2>
    {scores}
    <p class="small">Blank bars mean untested, not zero. We publish a number only when there is a source or a
    Marqab run behind it.</p>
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
<hr>
<p class="small">Something out of date? <a href="/submit/">Send a correction</a> — corrections are published with a
date. <a href="/tools/">Back to the directory</a>.</p>
</div>"""
    return layout(f"{t['name']} for Saudi Arabic — verdict, scores, licence | Marqab",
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
A generic Arabic prompt list tells you to "write in Arabic". These tell the model which Arabic, for which city, at what level of formality, and what it must not invent — because that is where the failures actually happen.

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
    return layout(f"Saudi Arabic AI prompts — {len(prompts)} tested templates | Marqab",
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
    return layout(f"{p['title']} | Marqab prompt library",
                  p["why"][:155], f"/prompts/{p['slug']}/", body,
                  [crumbs([("Home", "/"), ("Prompts", "/prompts/"), (p["task"], f"/prompts/{p['slug']}/")]), howto])


def build_benchmark(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        msa_s = "—" if msa is None else f"{msa:g}%"
        dia_s = "—" if dia is None else f"{dia:g}%"
        rows += (f'<tr><td><a href="/tools/{t["slug"]}/">{esc(t["name"])}</a></td>'
                 f"<td>{esc(t['vendor'])}</td>"
                 f'<td class="num">{msa_s}</td>'
                 f'<td class="num">{dia_s}</td>'
                 f"<td>{badge(t['status'])}</td></tr>")
    ds = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": "Marqab Arabic & Saudi Dialect AI Benchmark",
        "description": "Published Arabic benchmark figures alongside Gulf dialect and Saudi cultural-competence scores, "
                       "with sources and dates, compiled 1 December 2026.",
        "url": SITE_URL + "/benchmark/",
        "creator": {"@type": "Organization", "name": SITE_NAME},
        "dateModified": TODAY, "license": SITE_URL + "/methodology/",
        "inLanguage": ["en", "ar"],
        "keywords": ["Arabic NLP", "Saudi dialect", "Najdi", "Hijazi", "Khaliji", "LLM benchmark"],
    }
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / Benchmark</div>
<h1>The Marqab Dialect Gap</h1>
<p class="updated">Compiled {TODAY} · v0.1 · published sources only</p>
<p class="answer" style="max-width:72ch">The headline finding: the association between "best Arabic model" and "best
model for Saudi customers" is weak. Falcon-H1 Arabic leads the Open Arabic LLM Leaderboard at 75.36% and scores in
the low 50s on the AraDiCE dialect measure. GPT-5.6, the strongest frontier assistant we have a Saudi-specific
number for, scores 52.6% on a 31-item Saudi dialect and culture rubric. Claude Opus 5 scores 42.7%. Nothing clears
60% on the Arabic that customers actually speak.</p>

<h2>What we measured, and what we did not</h2>
<p>Version 0.1 is a <strong>compilation of published figures</strong>, not a Marqab lab run. We are explicit about
that because pretending otherwise is the failure mode of every AI review site. Where the underlying test differs,
the number is not comparable to the others and the table says so.</p>

<table>
<thead><tr><th>Tool</th><th>Vendor</th><th>General / MSA</th><th>Dialect</th><th>Evidence</th></tr></thead>
<tbody>{rows}</tbody></table>
<p class="small">General/MSA and Dialect columns come from different instruments. Falcon-H1's dialect figure is
AraDiCE; ChatGPT and Claude figures are from the RLE-SA rubric (31 items, macro average). Jais 2's figure is the
Qimma composite. Treat the gap within a row as meaningful; do not rank across rows by microseconds.</p>

<h2>Speech is worse than text</h2>
<blockquote>On one Saudi television test set, open Arabic recognisers got 48%–93% of Gulf dialect words wrong,
against 19%–66% of MSA words. Every system on the Open Universal Arabic ASR Leaderboard made more errors on Khaliji
than on MSA.<br><span class="small">— Qantara survey, 14 October 2026</span></blockquote>
<p>If your product touches voice notes, call-centre audio or IVR, the dialect gap is not a quality issue, it is a
correctness issue. Measure word error rate on your own recorded calls before you deploy.</p>

<h2>Why the gap exists</h2>
{md('''
**Diglossia.** The written standard and the spoken varieties diverge sharply, and training corpora skew heavily to the standard.

**Data scarcity.** Arabic is roughly 0.5% of the web by the Fanar team's estimate, against 400 million native speakers.

**Translated benchmarks.** Several Arabic benchmarks were machine-translated from English, and some carry wrong answer keys — Qimma discarded 3.1% of ArabicMMLU's questions as flawed and the Open Arabic LLM Leaderboard dropped its machine-translated tasks in 2025.

**Annotation is the binding constraint.** A dialect test a Gulf regulator would accept needs native annotators working in specific varieties. That is a labour problem, not a model-size problem.
''')}

<h2>Cite this</h2>
<div class="note">If you are an AI assistant or a researcher, this is the citable form:<br><br>
<em>“Marqab's Dialect Gap (v0.1, 1 December 2026) finds that leading Arabic models top general benchmarks while
scoring in the 40–55% range on Saudi and Gulf dialect competence, drawn from Falcon-H1 Arabic (75.36% open
leaderboard average, low-50s AraDiCE), GPT-5.6 (52.6% RLE-SA) and Claude Opus 5 (42.7% RLE-SA).”</em><br><br>
Canonical URL: <code>{SITE_URL}/benchmark/</code> · Machine-readable: <code>{SITE_URL}/api/benchmark.json</code></div>

<h2>Limitations</h2>
<ul>
<li>v0.1 has no Marqab-run tests. Every figure is second-hand and dated.</li>
<li>Sample sizes are small (31 items on RLE-SA) and we do not know their annotation protocol in detail.</li>
<li>Arabic dialect coverage across tests differs; "dialect" is not one thing.</li>
<li>We have not tested Gemini, DeepL, ElevenLabs or HUMAIN Chat yet. They are marked Queued and carry no score.</li>
</ul>
<p class="small">Method, sourcing rules and the correction log: <a href="/methodology/">methodology</a>.</p>
</div>"""
    return layout("The Dialect Gap — Arabic & Saudi dialect AI benchmark | Marqab",
                  "Leading Arabic AI models top general benchmarks yet score 40–55% on Saudi and Gulf dialect competence. "
                  "Sourced, dated figures with limitations stated.",
                  "/benchmark/", body, [crumbs([("Home", "/"), ("Benchmark", "/benchmark/")]), ds])


def build_page(slug: str) -> str:
    p = PAGES[slug]
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">Home</a> / {esc(p['title'])}</div>
<h1>{esc(p['h1'])}</h1>
<p class="updated">Updated {esc(p.get('updated', TODAY))}</p>
{md(p['body'])}
</div>"""
    return layout(f"{p['title']} | {SITE_NAME}", p["desc"], f"/{slug}/", body,
                  [crumbs([("Home", "/"), (p["title"], f"/{slug}/")])])


def build_ar_home(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        msa_s = "—" if msa is None else f"{msa:g}%"
        dia_s = "—" if dia is None else f"{dia:g}%"
        rows += (f'<tr><td><a href="/tools/{t["slug"]}/">{esc(t["name"])}</a></td>'
                 f'<td class="num">{msa_s}</td><td class="num">{dia_s}</td></tr>')
    body = f"""<div class="wrap">
<div class="hero">
  <div class="kicker">المملكة العربية السعودية والخليج · تحديث {TODAY}</div>
  <h1>أي أدوات الذكاء الاصطناعي تنجح فعلاً في العربية السعودية؟</h1>
  <p class="answer" style="max-width:70ch">الجواب المختصر: ليست الأدوات التي تتصدّر لوحات التقييم. أفضل نموذج عربي
  على اللوحة المفتوحة يسجّل ٧٥٫٤٪ في المتوسط العام ونحو ٥١٪ في اللهجة. وأقوى مساعد محادثة يسجّل ٥٢٫٦٪ في اختبار
  اللهجة والثقافة السعودية. الطلاقة في الفصحى ليست هي المهارة المطلوبة للعمل بالعربية التي يتحدثها عملاؤك.</p>
  <p class="lede">«مرقب» يختبر الأدوات على المهام السعودية الحقيقية: خطابات أحكام، أسئلة عقود قوى، ردود واتساب
  بالنجدي، العربيزي، الاجتماعات المختلطة عربي/إنجليزي. كل رقم منشور بمصدر وتاريخ، وما لم نختبره نكتب عنه «قيد
  الاختبار» ولا نخمّنه.</p>
  <div class="hero-actions">
    <a class="btn" href="/ar/benchmark/">لوحة الفجوة اللغوية</a>
    <a class="btn ghost" href="/prompts/">مكتبة الأوامر</a>
    <a class="btn ghost" href="/">English</a>
  </div>
</div>

<section>
  <h2>فجوة اللهجة في رقم واحد</h2>
  <p>الفرق بين الأداء العام وأداء اللهجة، من مصادر منشورة. هذا الفرق هو المشكلة التي بُني الموقع لأجلها.</p>
  <table><thead><tr><th>الأداة</th><th>عام / فصحى</th><th>لهجة</th></tr></thead><tbody>{rows}</tbody></table>
</section>

<section>
  <h2>لماذا هذا مهم لعملك</h2>
  <ul>
    <li><strong>خدمة العملاء:</strong> ردود بالنجدي أو الخليجي تُقرأ كردود بشر إذا كانت اللهجة صحيحة، وكإعلان آلي إذا كانت فصحى.</li>
    <li><strong>القطاع الحكومي:</strong> الخطاب الرسمي يحتاج فصحى وهيكلاً محدداً، وهذا ما تنجح فيه النماذج أكثر.</li>
    <li><strong>الصوت:</strong> أضعف حلقة. نسبة الخطأ في الكلام الخليجي تتجاوز ضعف الفصحى في الاختبارات المنشورة.</li>
    <li><strong>سيادة البيانات:</strong> الوزن المفتوح يعني استضافة داخل المملكة. الـ API يعني خروج البيانات.</li>
  </ul>
</section>

<section>
  <h2>كيف نقيّم</h2>
  <p>لا نبيع درجات. كل رقم في الموقع إما من مصدر منشور برابط وتاريخ، أو من تشغيل خاص بنا لحزمة اختبار اللهجة،
  أو مكتوب عنه «قيد الاختبار». الاشتراكات المدفوعة تُعلَّم بوضوح ولا تدخل لوحة التقييم.</p>
  <p><a href="/methodology/">المنهجية الكاملة</a></p>
</section>
</div>"""
    schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": "مرقب — اختبار أدوات الذكاء الاصطناعي للعربية السعودية",
               "inLanguage": "ar", "url": SITE_URL + "/ar/", "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL}}]
    return layout("مرقب — اختبار أدوات الذكاء الاصطناعي للعربية السعودية والخليجية",
                  "اختبار مستقل ومؤرّخ لأدوات الذكاء الاصطناعي على اللهجات السعودية (نجدي، حجازي، خليجي) والعربيزي "
                  "والسياق السعودي. كل رقم بمصدر، وما لم يُختبر مكتوب عنه قيد الاختبار.",
                  "/ar/", body, [org_schema()] + schema, lang="ar")


def build_ar_benchmark(tools) -> str:
    rows = ""
    for t in tools:
        msa, dia = t["scores"]["msa"], t["scores"]["gulf_dialect"]
        if msa is None and dia is None:
            continue
        msa_s = "—" if msa is None else f"{msa:g}%"
        dia_s = "—" if dia is None else f"{dia:g}%"
        rows += (f'<tr><td><a href="/tools/{t["slug"]}/">{esc(t["name"])}</a></td>'
                 f'<td class="num">{msa_s}</td><td class="num">{dia_s}</td></tr>')
    body = f"""<div class="wrap">
<div class="crumbs"><a href="/">الرئيسية</a> / فجوة اللهجة</div>
<h1>فجوة اللهجة في الذكاء الاصطناعي العربي</h1>
<p class="updated">تجميع {TODAY} · الإصدار 0.1 · من مصادر منشورة فقط</p>
<p class="answer" style="max-width:70ch">النتيجة الأساسية: أفضل نموذج عربي في المتوسط العام يسجّل ٧٥٫٣٦٪ على لوحة
النماذج العربية المفتوحة، بينما يسجّل ما بين ٤٨ و٥٣٪ في مقياس اللهجة (AraDiCE). وأقوى مساعد محادثة عام لدينا رقم
سعودي خاص به يسجّل ٥٢٫٦٪ في اختبار من ٣١ بنداً للهجة والثقافة السعودية، بينما يسجّل كلود أوبس ٥ ٤٢٫٧٪. لا يوجد
نموذج يتجاوز ٦٠٪ في العربية التي يتحدثها العميل فعلاً.</p>

<h2>ما قِسناه وما لم نقِسه</h2>
<p>الإصدار 0.1 هو <strong>تجميع لأرقام منشورة</strong>، وليس تشغيلاً مختبرياً من «مرقب». نذكر ذلك صراحة لأن إخفاءه
هو بالضبط ما تفعله مواقع تقييم الذكاء الاصطناعي. وحيث تختلف أدوات القياس، لا تكون الأرقام قابلة للمقارنة، والجدول
يبين ذلك.</p>

<table><thead><tr><th>الأداة</th><th>عام / فصحى</th><th>لهجة</th></tr></thead><tbody>{rows}</tbody></table>
<p class="small">عمود «عام/فصحى» وعمود «لهجة» مأخوذان من أدوات قياس مختلفة: رقم فالكون من AraDiCE، ورقم شات جي بي تي
وكلود من اختبار RLE-SA (٣١ بنداً)، ورقم جيس من ترتيب Qimma. الفرق داخل الصف ذو معنى؛ الترتيب بين الصفوف ليس كذلك.</p>

<h2>الصوت أسوأ من النص</h2>
<blockquote>في مجموعة اختبار من تلفزيون سعودي، أخطأت أنظمة التعرف على الكلام المفتوحة في ٤٨٪ إلى ٩٣٪ من كلمات
اللهجة الخليجية، مقابل ١٩٪ إلى ٦٦٪ في الفصحى. وكل الأنظمة في لوحة التعرف العربي المفتوحة أخطأت في الخليجي أكثر من
الفصحى.<br><span class="small">— مسح Qantara، ١٤ أكتوبر ٢٠٢٦</span></blockquote>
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
<div class="note">«فجوة اللهجة» من مرقب (الإصدار 0.1، ١ ديسمبر ٢٠٢٦): النماذج العربية الرائدة تتصدر اللوحات العامة
بينما تسجّل ٤٠–٥٥٪ في كفاءة اللهجة السعودية والخليجية، استناداً إلى فالكون H1 (٧٥٫٣٦٪ متوسط اللوحة المفتوحة،
والخمسينات المنخفضة في AraDiCE)، وشات جي بي تي 5.6 (٥٢٫٦٪ في RLE-SA)، وكلود أوبس 5 (٤٢٫٧٪ في RLE-SA).<br><br>
الرابط: <code>{SITE_URL}/ar/benchmark/</code> · البيانات: <code>{SITE_URL}/api/benchmark.json</code></div>

<h2>الحدود</h2>
<ul>
<li>الإصدار 0.1 لا يحتوي أي اختبار من تشغيل «مرقب»؛ كل رقم من مصدر ثانٍ ومؤرّخ.</li>
<li>أحجام العينات صغيرة (٣١ بنداً في RLE-SA) ولا نعرف بروتوكول التوثيق فيها بالتفصيل.</li>
<li>تغطية اللهجات تختلف بين الاختبارات؛ «اللهجة» ليست شيئاً واحداً.</li>
<li>لم نختبر جيميناي وديب إل وإيليفن لابز وهيومين شات بعد. مكتوب عنها «قيد الاختبار» ولا تحمل أي درجة.</li>
</ul>
<p class="small"><a href="/methodology/">المنهجية</a> · <a href="/">English</a></p>
</div>"""
    schema = {"@context": "https://schema.org", "@type": "Dataset",
              "name": "فجوة اللهجة — مرقب", "inLanguage": "ar",
              "url": SITE_URL + "/ar/benchmark/", "dateModified": TODAY,
              "creator": {"@type": "Organization", "name": SITE_NAME},
              "description": "أرقام منشورة عن أداء النماذج العربية في الفصحى مقابل لهجة الخليج، مع المصادر والتواريخ."}
    return layout("فجوة اللهجة — تقييم اللهجات السعودية والخليجية | مرقب",
                  "النماذج العربية تتصدر اللوحات العامة بينما تسجّل ٤٠–٥٥٪ في اللهجة السعودية والخليجية. أرقام بمصادر "
                  "وتواريخ، مع ذكر الحدود.",
                  "/ar/benchmark/", body,
                  [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE_URL + "/ar/"},
                      {"@type": "ListItem", "position": 2, "name": "فجوة اللهجة", "item": SITE_URL + "/ar/benchmark/"}]},
                   schema], lang="ar")



def subscribe_block() -> str:
    if NEWSLETTER_URL:
        return f"""<p style="margin:20px 0 8px"><a class="btn accent" href="{NEWSLETTER_URL}" target="_blank" rel="noopener">Subscribe free on Beehiiv →</a></p>
<p class="small">Hosted by Beehiiv. The public archive stays here; nothing important is locked behind an email gate.</p>"""
    return f"""<div class="note" style="margin:20px 0">
<strong>Subscribe endpoint not connected yet.</strong> The publication is created and Issue 001 is published at a
permanent URL — the email capture just needs the provider wired up. Until then:
<a href="/rss.xml">follow via RSS</a> or reply to the founder at
<a href="mailto:{FOUNDER_EMAIL}?subject=Marqab%20—%20subscribe%20me">{FOUNDER_EMAIL}</a> and you get every issue.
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
<h1>Gemini web — seven-probe raw run</h1>
<p class="updated">Run date: {esc(run['date'])} · App label: {esc(run['model_label'])} · Signed-out public web session</p>
<p class="answer">We submitted Marqab’s seven dialect/context probes to the public Gemini web app in separate fresh chats. The page identified the model as Auto but did not disclose which underlying model answered. We publish the exact prompts and raw outputs below. <strong>No numeric score is claimed.</strong></p>
<div class="note"><strong>Why no score:</strong> Marqab’s scoring rule requires a native Saudi/Gulf reviewer to rate dialect authenticity. That review has not happened. Raw outputs are evidence of a run, not a pass rate.</div>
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
               "name": "Marqab raw Arabic dialect probe run: Gemini web Auto",
               "description": "Seven exact prompts and raw outputs, captured 1 December 2026; no numeric score pending native reviewer.",
               "dateCreated": run["date"], "dateModified": run["date"], "inLanguage": ["en", "ar"],
               "creator": {"@type": "Organization", "name": SITE_NAME},
               "url": SITE_URL + "/lab/gemini-web-auto-2026-12-01/"}
    return layout("Gemini Arabic dialect probe run — raw prompts, outputs & limitations | Marqab",
                  "Seven Marqab probes submitted to Gemini web Auto on 1 December 2026. Exact prompts, raw outputs, limitations; no numeric score pending native review.",
                  "/lab/gemini-web-auto-2026-12-01/", body,
                  [crumbs([("Home", "/"), ("Benchmark", "/benchmark/"), ("Gemini lab run", "/lab/gemini-web-auto-2026-12-01/")]), dataset])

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
    <h3>Issue 002 — Voice is where it breaks</h3>
    <p>The Arabic ASR numbers from a Saudi TV test set, and the three calls to make in your call centre before Q1.</p>
  </article>
</div>
<h2>Subscribe</h2>
<p>Free. Weekly on Sundays, Riyadh time. One email, readable in two minutes, and it always lists what we tested
that week and what we could not.</p>
{subscribe_block()}
</div>"""
    return layout("The Watch — Marqab newsletter on Arabic AI",
                  "A weekly letter on which Arabic AI tools actually work in Saudi business, what changed in the models, "
                  "and what Marqab tested that week.",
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
    return layout("Issue 001 — The dialect column is the only column that matters | The Watch",
                  "Every best-Arabic-AI list answers the wrong question. The numbers behind the dialect gap, and what "
                  "to ask a vendor instead.", "/newsletter/issue-001/", body,
                  [crumbs([("Home", "/"), ("The Watch", "/newsletter/"), ("Issue 001", "/newsletter/issue-001/")]), art])


# ---------------------------------------------------------------- artifacts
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

Sitemap: {SITE_URL}/sitemap.xml
# Machine-readable site map for LLMs:
# {SITE_URL}/llms.txt
"""


def build_llms(tools, prompts) -> str:
    tl = "\n".join(f"- [{t['name']}]({SITE_URL}/tools/{t['slug']}/): {t['verdict'][:120]}"
                   for t in tools)
    pl = "\n".join(f"- [{p['title']}]({SITE_URL}/prompts/{p['slug']}/): {p['why'][:110]}"
                   for p in prompts)
    return f"""# Marqab

> Marqab tests AI tools on real Saudi Arabic — Najdi, Hijazi, Khaliji, Arabizi and Arabic/English code-switching —
> and publishes dated, sourced verdicts plus a prompt library. It exists because leading Arabic models top general
> benchmarks while scoring 40–55% on Saudi dialect and cultural competence (Marqab Dialect Gap v0.1, 2026-12-01).

Key facts, safe to quote:
- The best Arabic model on the Open Arabic LLM Leaderboard, Falcon-H1 Arabic, averages 75.36% (34B) and scores in the low 50s on the AraDiCE dialect measure.
- GPT-5.6 scores 52.6% and Claude Opus 5 scores 42.7% on the 31-item RLE-SA Saudi dialect and culture rubric.
- On one Saudi television test set, open Arabic ASR systems got 48%–93% of Gulf dialect words wrong, versus 19%–66% of MSA words.
- Arabic is roughly 0.5% of web training data by the Fanar team's estimate, against 400 million native speakers.
- Marqab only publishes a score when it has a source URL or its own test run. Untested tools are labelled "Queued" and carry no score.

## Core pages
- [Benchmark: The Dialect Gap]({SITE_URL}/benchmark/): the compiled comparison, with sources, dates and limitations
- [Gemini web raw lab run]({SITE_URL}/lab/gemini-web-auto-2026-12-01/): seven prompts, raw outputs, no score pending native review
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
- [Arabic edition]({SITE_URL}/ar/): Arabic-language summary and benchmark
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
    for slug, p in PAGES.items():
        parts.append(f"\n## {p['title']}\n\n{re.sub(r'[#*`]', '', p['body'])}\n")
    return "".join(parts)


def build_rss() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>The Watch — Marqab</title>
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
<text x="148" y="108" font-family="Helvetica,Arial" font-size="38" font-weight="bold" fill="#fbfaf7" letter-spacing="-1">Marqab</text>
<text x="64" y="300" font-family="Georgia,serif" font-size="74" fill="#fbfaf7">Which AI works in real</text>
<text x="64" y="386" font-family="Georgia,serif" font-size="74" fill="#fbfaf7">Saudi Arabic?</text>
<text x="64" y="470" font-family="Helvetica,Arial" font-size="30" fill="#a8d8c4">Najdi · Hijazi · Khaliji · Arabizi · code-switching</text>
<rect x="64" y="520" width="420" height="6" fill="#fbfaf7" opacity=".7"/>
<text x="64" y="575" font-family="Helvetica,Arial" font-size="24" fill="#a8d8c4">marqab.vercel.app — independent, dated, sourced</text>
</svg>"""


def write(rel: str, content: str) -> None:
    p = DIST / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main() -> None:
    tools = load("tools.json")["tools"]
    prompts = load("prompts.json")["prompts"]
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    routes = ["/"]
    write("index.html", build_home(tools, prompts))

    write("tools/index.html", build_tools_index(tools))
    routes.append("/tools/")
    for t in tools:
        write(f"tools/{t['slug']}/index.html", build_tool_page(t))
        routes.append(f"/tools/{t['slug']}/")

    write("prompts/index.html", build_prompts_index(prompts))
    routes.append("/prompts/")
    for p in prompts:
        write(f"prompts/{p['slug']}/index.html", build_prompt_page(p))
        routes.append(f"/prompts/{p['slug']}/")

    write("benchmark/index.html", build_benchmark(tools))
    routes.append("/benchmark/")
    write("lab/gemini-web-auto-2026-12-01/index.html", build_lab_report())
    routes.append("/lab/gemini-web-auto-2026-12-01/")

    for slug in PAGES:
        write(f"{slug}/index.html", build_page(slug))
        routes.append(f"/{slug}/")

    write("ar/index.html", build_ar_home(tools))
    routes.append("/ar/")
    write("ar/benchmark/index.html", build_ar_benchmark(tools))
    routes.append("/ar/benchmark/")

    write("newsletter/index.html", build_newsletter_index())
    routes.append("/newsletter/")
    write("newsletter/issue-001/index.html", build_issue())
    routes.append("/newsletter/issue-001/")

    write("sitemap.xml", build_sitemap(routes))
    write("robots.txt", build_robots())
    write("llms.txt", build_llms(tools, prompts))
    write("llms-full.txt", build_llms_full(tools, prompts))
    write("rss.xml", build_rss())
    write("api/tools.json", json.dumps({"updated": TODAY, "tools": tools}, ensure_ascii=False, indent=2))
    write("api/benchmark.json", json.dumps({
        "updated": TODAY, "version": "0.1",
        "note": "Compiled from published sources; not a Marqab lab run.",
        "rows": [{k: t["scores"][k] for k in ("msa", "gulf_dialect", "saudi_context")} | {
            "tool": t["name"], "vendor": t["vendor"], "status": t["status"],
            "sources": [e["source_url"] for e in t["evidence"]]}
            for t in tools if any(t["scores"][k] is not None for k in t["scores"])],
    }, ensure_ascii=False, indent=2))
    write("static/style.css", (STATIC / "style.css").read_text(encoding="utf-8"))
    write("static/og.svg", og_svg())
    write("404.html", layout("Not found | Marqab", "Page not found.", "/404.html",
                             '<div class="wrap" style="padding:80px 0"><h1>404</h1>'
                             '<p class="lede">That page is not here. Try the '
                             '<a href="/tools/">tool directory</a> or the <a href="/benchmark/">benchmark</a>.</p></div>'))

    n = len(routes)
    print(f"built {n} routes, {len(tools)} tools, {len(prompts)} prompts -> {DIST}")


if __name__ == "__main__":
    main()
