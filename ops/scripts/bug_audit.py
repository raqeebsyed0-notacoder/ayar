#!/usr/bin/env python3
"""Daily bug audit for the live Ayar site.

Checks the things that break silently: dead links, language switches that point at
themselves, wrong lang/dir, endpoints that 404, console errors, tables clipped on a
phone, and drift between the built data and the rendered counts.

Exit 0 = clean. Exit 1 = findings (the cron fixes them, one class per run).
"""
from __future__ import annotations
import json, os, re, subprocess, sys, urllib.request


def _ensure_playwright() -> None:
    """Run the browser checks under an interpreter that actually ships playwright.

    The cron entry point calls a bare `python3`, which on this host resolves to a
    runtime venv without playwright, so console, overflow and clipped-table checks
    were skipped every day while the audit still printed a clean sweep. Re-exec
    once into a known-good interpreter instead of silently degrading.
    """
    try:
        import playwright.sync_api  # noqa: F401
        return
    except Exception:
        pass
    if os.environ.get("AYAR_BUG_AUDIT_REEXEC") == "1":
        return                      # already tried once; check_browser reports it
    for cand in ("/usr/bin/python3", "/home/euphoria/.camoufox-venv/bin/python3"):
        if cand == sys.executable or not os.access(cand, os.X_OK):
            continue
        try:
            probe = subprocess.run([cand, "-c", "import playwright.sync_api"],
                                   capture_output=True, timeout=60)
        except Exception:
            continue
        if probe.returncode == 0:
            env = dict(os.environ, AYAR_BUG_AUDIT_REEXEC="1")
            os.execve(cand, [cand, os.path.abspath(__file__), *sys.argv[1:]], env)


_ensure_playwright()

BASE = "https://ayar-orpin.vercel.app"
# Arabic is canonical at the root and English lives only under /en/ (site/build.py
# EN_PAGES); /ar/* is a 301 to the root, so listing it here measured the Arabic page
# twice and mislabelled it English. Check the set the site actually publishes.
PAGES = ["/", "/en/", "/tools/", "/en/tools/", "/benchmark/", "/prompts/", "/sponsor/",
         "/methodology/", "/en/methodology/", "/about/", "/use-cases/", "/en/use-cases/",
         "/guides/", "/en/guides/", "/careers/", "/en/careers/", "/local/", "/en/local/"]
ENDPOINTS = ["/llms.txt", "/llms-full.txt", "/robots.txt", "/rss.xml", "/api/tools.json", "/api/benchmark.json"]

problems: list[str] = []


def get(path: str) -> tuple[int, str]:
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "ayar-bug-audit/1"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except Exception as e:
        return 0, str(e)


def check_http() -> None:
    for p in PAGES + ENDPOINTS:
        st, _ = get(p)
        if st != 200:
            problems.append(f"HTTP {st} on {p}")


def check_switches() -> None:
    """Every page carries exactly ONE language switch, it resolves, and it is not the page itself."""
    for p in PAGES:
        st, html = get(p)
        if st != 200:
            continue
        toggles = re.findall(r'<a[^>]*class="lang-toggle"[^>]*href="([^"]+)"', html)
        if not toggles:
            problems.append(f"no language switch on {p}")
            continue
        if len(toggles) > 1:
            problems.append(f"{len(toggles)} language switches on {p} — one control per page")
            continue
        tgt = toggles[0]
        norm = lambda u: u.rstrip("/") or "/"
        if norm(tgt) == norm(p):
            problems.append(f"switch on {p} points at itself ({tgt})")
            continue
        st2, _ = get(tgt)
        if st2 != 200:
            problems.append(f"switch on {p} -> {tgt} returns {st2}")


def check_lang_dir() -> None:
    for p in PAGES:
        st, html = get(p)
        if st != 200:
            continue
        tag = re.search(r"<html[^>]*>", html)
        if not tag:
            problems.append(f"no <html> on {p}")
            continue
        want_ar = not p.startswith("/en/")
        tag = tag.group(0)
        if want_ar and 'dir="rtl"' not in tag:
            problems.append(f"{p} is Arabic but not dir=rtl")
        if not want_ar and 'dir="ltr"' not in tag:
            problems.append(f"{p} is English but not dir=ltr")


def check_counts() -> None:
    _, html = get("/en/")
    api = json.loads(get("/api/tools.json")[1])
    n = len(api["tools"])
    m = re.search(r"All (\d+) tools in the directory", html)
    if not m:
        problems.append("EN home lost its tool-count CTA")
    elif int(m.group(1)) != n:
        problems.append(f"EN CTA says {m.group(1)} tools, API says {n}")
    if re.search(r"75\.\d{2,}%", html):
        problems.append("EN home shows a score with more than one decimal")


def check_browser() -> None:
    """Console errors, phone overflow, clipped tables — needs a real browser."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        problems.append("playwright missing — browser checks skipped")
        return
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for p in ("/", "/en/", "/ar/tools/", "/benchmark/"):
            for w in (390, 1440):
                pg = b.new_page(viewport={"width": w, "height": 900}, is_mobile=w < 600)
                errs: list[str] = []
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(BASE + p, wait_until="load", timeout=45000)
                pg.wait_for_timeout(800)
                if errs:
                    problems.append(f"console error on {p} @{w}: {errs[0][:80]}")
                ox = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                if ox > 1:
                    problems.append(f"horizontal overflow {ox}px on {p} @{w}")
                bad = pg.evaluate("""(() => {
                  const t = document.querySelector('table');
                  if (!t) return 0;
                  const w = t.parentElement;
                  return (w.scrollWidth > w.clientWidth + 1 && getComputedStyle(w).overflowX === 'visible') ? 1 : 0;
                })()""")
                if bad:
                    problems.append(f"table clipped with no scroll on {p} @{w}")
                pg.close()
        b.close()


def main() -> int:
    print("== ayar bug audit ==")
    for fn in (check_http, check_switches, check_lang_dir, check_counts, check_browser):
        before = len(problems)
        fn()
        print(f"{fn.__name__:18} {'ok' if len(problems) == before else str(len(problems)-before) + ' finding(s)'}")
    print(f"\n{len(problems)} finding(s)")
    for p in problems:
        print(" -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
