#!/usr/bin/env python3
"""Audit every page, plus the interactive features, against the live build.

Static pass: every HTML file in dist/. Interactive pass: search, filters, copy,
language switch, ticker links, sponsor anchor — driven in the bot-screen Chrome.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

DIST = Path('/home/euphoria/ayar/dist')
BASE = 'https://ayar-orpin.vercel.app'

issues = []


def add(sev, page, what, detail=''):
    issues.append((sev, page, what, detail))


# ---------- static ----------
pages = sorted(DIST.rglob('*.html'))
for p in pages:
    rel = '/' + p.relative_to(DIST).as_posix()
    if p.name.startswith('google') and p.name.endswith('.html'):
        continue          # Google Search Console verification files, not site pages
    html = p.read_text(encoding='utf-8', errors='replace')
    # Arabic is the front door: the root page is Arabic by design, /en/ is the English mirror
    is_ar = rel.startswith('/ar/') or rel == '/index.html'

    title = re.search(r'<title>(.*?)</title>', html, re.S)
    title = title.group(1).strip() if title else ''
    desc = re.search(r'<meta name="description" content="([^"]*)"', html)
    desc = desc.group(1).strip() if desc else ''

    if not title:
        add('BLOCKER', rel, 'no <title>')
    elif len(title) > 75:
        add('NIT', rel, f'title {len(title)} chars', title[:70])
    if not desc:
        add('HIGH', rel, 'no meta description')
    elif not (40 <= len(desc) <= 190):
        add('NIT', rel, f'description {len(desc)} chars')

    h1s = re.findall(r'<h1[^>]*>', html)
    if len(h1s) == 0:
        add('HIGH', rel, 'no h1')
    elif len(h1s) > 1:
        add('HIGH', rel, f'{len(h1s)} h1 tags')

    root = re.search(r'<html([^>]*)>', html)
    root = root.group(1) if root else ''
    lang_ok = ('lang="ar"' in root) if is_ar else ('lang="en"' in root)
    dir_ok = ('dir="rtl"' in root) if is_ar else ('dir="rtl"' not in root)
    if not lang_ok:
        add('HIGH', rel, 'wrong html lang')
    if not dir_ok:
        add('HIGH', rel, 'wrong text direction')

    empties = re.findall(r'<a\b[^>]*href="(#|)"', html)
    if empties:
        add('HIGH', rel, f'{len(empties)} empty/hash links')

    imgs = re.findall(r'<img\b[^>]*>', html)
    for tag in imgs:
        if 'alt=' not in tag:
            add('HIGH', rel, 'img without alt', tag[:80])

    ids = re.findall(r'\bid="([^"]+)"', html)
    dupes = [k for k, v in Counter(ids).items() if v > 1]
    if dupes:
        add('MEDIUM', rel, f'duplicate ids: {dupes[:3]}')

    if is_ar:
        # visible raw ISO dates (outside schema/time machine attributes)
        stripped = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
        stripped = re.sub(r'<(time|meta)[^>]*>', ' ', stripped)
        raw = re.findall(r'>[^<]*\b(20\d\d-\d\d-\d\d)\b', stripped)
        if raw:
            add('HIGH', rel, 'raw ISO date in Arabic copy', str(raw[:3]))
        if 'Marqab' in html:
            add('BLOCKER', rel, 'old brand name')
        if '٣٦٪' in html:
            add('HIGH', rel, 'two-decimal percentage (٧٥٫٣٦)')

print(f"static: {len(pages)} pages checked")

# ---------- interactive ----------
with sync_playwright() as pw:
    b = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
    ctx = b.contexts[0]
    page = ctx.new_page()
    page.set_viewport_size({"width": 1440, "height": 900})
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.clearBrowserCache")

    def check(name, cond, detail=''):
        if not cond:
            add('HIGH', name, 'interaction failed', detail)
        return cond

    # 1. search filters the tool list
    for url, term in ((f'{BASE}/ar/tools/', 'جيم'), (f'{BASE}/tools/', 'gemini')):
        page.goto(url, wait_until="networkidle")
        sel = 'article, .tool-row, .tool-card'
        before = page.evaluate(f"[...document.querySelectorAll('{sel}')].filter(e => e.offsetParent !== null).length")
        inp = page.query_selector('#tool-search') or page.query_selector('.explore-controls input[type=search]')
        if inp:
            inp.fill(term)
            page.wait_for_timeout(700)
            after = page.evaluate(f"[...document.querySelectorAll('{sel}')].filter(e => e.offsetParent !== null).length")
            check(url, after < before and after > 0, f'{before} visible -> {after}')
        else:
            add('HIGH', url, 'no search input')

    # 2. filter tabs
    page.goto(f'{BASE}/ar/tools/', wait_until="networkidle")
    tabs = page.query_selector_all('.filter-tabs button')
    if tabs:
        tabs[-1].click()
        page.wait_for_timeout(500)
        states = page.evaluate("""[...document.querySelectorAll('.tool-row')]
            .filter(e => e.offsetParent !== null).map(e => e.dataset.status)""")
        check('/ar/tools/ filter', all(s == 'queued' for s in states) and states,
              f'visible statuses {set(states)}')
    else:
        add('MEDIUM', '/ar/tools/', 'no filter tabs')

    # 3. copy button on a prompt page
    page.goto(f'{BASE}/ar/prompts/', wait_until="networkidle")
    links = page.eval_on_selector_all('a[href*="/ar/prompts/"]', 'els => els.map(e => e.getAttribute("href"))')
    deep = [h for h in links if h and h.count('/') >= 4 and h.rstrip('/') != '/ar/prompts']
    if deep:
        href = BASE + deep[0] if deep[0].startswith('/') else deep[0]
        page.goto(href, wait_until="networkidle")
        btn = page.query_selector('.copybtn')
        if btn:
            btn.click()
            page.wait_for_timeout(400)
            check('prompt copy', 'تم النسخ' in btn.inner_text(), btn.inner_text())
        else:
            add('HIGH', 'prompt page', 'no copy button')

    # 4. language switch goes to the matching page
    for src, expect in ((f'{BASE}/en/', '/ar/'), (f'{BASE}/ar/tools/', '/tools/')):
        page.goto(src, wait_until="networkidle")
        link = page.query_selector('a[hreflang], a[lang="ar"], a[lang="en"], header a[href*="/ar/"], header a[href="/en/"]')
        if link:
            href = link.get_attribute('href') or ''
            check(f'{src} lang switch', expect in href, href)
        else:
            add('MEDIUM', src, 'no language switch link')

    # 5. ticker + sponsor anchors
    page.goto(f'{BASE}/ar/sponsor/', wait_until="networkidle")
    check('/ar/sponsor/ #inquire', page.query_selector('#inquire') is not None)
    page.goto(f'{BASE}/en/', wait_until="networkidle")
    ticker = page.query_selector('.ticker a')
    check('/ ticker has a link', ticker is not None)

    # 6. mobile horizontal overflow on the two homes
    for url in (f'{BASE}/en/', f'{BASE}/ar/'):
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(url, wait_until="networkidle")
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f'{url} no h-overflow', overflow <= 0, f'{overflow}px')
        page.set_viewport_size({"width": 1440, "height": 900})
    page.close()

# ---------- report ----------
issues.sort(key=lambda x: {'BLOCKER': 0, 'HIGH': 1, 'MEDIUM': 2, 'NIT': 3}[x[0]])
print(f"issues: {len(issues)}")
for sev, page_, what, detail in issues[:60]:
    print(f"{sev:<8} {page_:<46} {what}  {detail}")
Path('/home/euphoria/ayar/ops/state/audit.json').write_text(
    json.dumps([{'sev': a, 'page': b_, 'what': c, 'detail': d} for a, b_, c, d in issues],
               ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0)
