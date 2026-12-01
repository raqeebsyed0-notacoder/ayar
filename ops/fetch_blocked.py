#!/usr/bin/env python3
"""Fetch a bot-walled page with a real browser. Escalation path for ops/scan.py.

Ladder:
  1. playwright + chromium, realistic UA/locale  (default, fast, clears most walls)
  2. camoufox (anti-detect) — `--engine camoufox`, needs ~/.camoufox-venv with a working install
  3. the agent's own browser socket (browser_exec) — manual, for hard walls / JS challenges

Usage:
  python3 ops/fetch_blocked.py https://claude.ai/ [--engine camoufox] [--text]
Exit: 0 with body on stdout (or text with --text), 1 on failure.
"""
import argparse
import subprocess
import sys

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def via_playwright(url: str, text_only: bool) -> str:
    import os
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        except Exception:
            # Playwright's bundled browser may be absent; fall back to a system Chromium.
            exe = next((c for c in ("/usr/bin/google-chrome", "/usr/bin/chromium-browser",
                                    "/usr/bin/chromium", "/snap/bin/chromium") if os.path.exists(c)), None)
            if not exe:
                raise
            b = p.chromium.launch(headless=True, executable_path=exe,
                                  args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
        ctx = b.new_context(user_agent=UA, locale="ar-SA",
                            viewport={"width": 1440, "height": 900},
                            extra_http_headers={"Accept-Language": "ar,en;q=0.8"})
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)
        out = page.inner_text("body") if text_only else page.content()
        title = page.title()
        b.close()
        return f"<!-- {title} -->\n{out}"


def via_camoufox(url: str, text_only: bool) -> str:
    code = f"""
from camoufox.sync_api import Camoufox
with Camoufox(headless=True) as b:
    p = b.new_page(); p.goto({url!r}, wait_until="domcontentloaded", timeout=60000)
    p.wait_for_timeout(2500)
    print(p.inner_text("body") if {text_only!r} else p.content())
"""
    r = subprocess.run(["/home/euphoria/.camoufox-venv/bin/python", "-c", code],
                       capture_output=True, text=True, timeout=180,
                       env={"PATH": "/usr/bin:/bin", "HOME": "/home/euphoria"})
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr else "camoufox failed")
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--engine", choices=["playwright", "camoufox"], default="playwright")
    ap.add_argument("--text", action="store_true")
    a = ap.parse_args()
    try:
        out = via_camoufox(a.url, a.text) if a.engine == "camoufox" else via_playwright(a.url, a.text)
        print(out)
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"fetch failed ({a.engine}): {type(e).__name__}: {e}", file=sys.stderr)
        print("escalate to the browser_exec tool (real browser session) for hard walls", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
