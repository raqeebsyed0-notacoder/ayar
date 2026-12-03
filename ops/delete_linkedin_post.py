#!/usr/bin/env python3
"""Locate (and with --yes, delete) the unapproved infographic post on my own profile."""
import sys, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

ACT = "https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/"
NEEDLE = "Lab run"

FIND = """(needle) => {
  const cands = [...document.querySelectorAll('div, li, article, section')]
    .filter(el => (el.innerText || '').includes(needle));
  if (!cands.length) return {hit: false, total: (document.body.innerText||'').includes(needle)};
  const smallest = cands.sort((a,b) => (a.innerText||'').length - (b.innerText||'').length)[0];
  let post = smallest, menu = null;
  for (let i = 0; i < 12 && post && post.parentElement; i++) {
    const b = [...post.querySelectorAll('button')]
      .find(x => (x.getAttribute('aria-label') || '').toLowerCase().includes('control menu'));
    if (b) { menu = b; break; }
    post = post.parentElement;
  }
  if (!menu) return {hit: true, menu: false, head: (post ? post.innerText : smallest.innerText || '').slice(0,150)};
  post.setAttribute('data-target-post', '1');
  menu.setAttribute('data-menu-btn', '1');
  return {hit: true, menu: true, size: (post.innerText||'').length,
          head: (post.innerText||'').replace(/\\s+/g,' ').slice(0,110),
          menuLabel: menu.getAttribute('aria-label')};
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true", help="actually delete; default is find-only")
    a = ap.parse_args()

    pw, browser, page = connect()
    try:
        page.goto(ACT, wait_until="domcontentloaded")
        page.wait_for_timeout(6000)
        info = page.evaluate(FIND, NEEDLE)
        print("find:", info)
        if not info.get("hit"):
            print("STOP: text not present on the activity page")
            return 1
        if not info.get("menu"):
            print("STOP: no control menu found on that post")
            return 1
        if not a.yes:
            return 0

        page.evaluate("() => document.querySelector('[data-menu-btn]').click()")
        page.wait_for_timeout(2000)
        items = page.evaluate("""() => [...document.querySelectorAll('div[role="button"], li div[role="button"], .artdeco-dropdown__item, li button, div[role="menuitem"], button')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText || '').trim()).filter(Boolean).slice(0, 25)""")
        print("menu items:", items)
        clicked = page.evaluate("""() => {
          const els = [...document.querySelectorAll('div[role="button"], li div[role="button"], .artdeco-dropdown__item, li button, div[role="menuitem"], button')]
            .filter(e => e.offsetParent !== null);
          const del = els.find(e => /^\\s*delete( post)?\\s*$/i.test((e.innerText || '').trim()));
          if (!del) return false;
          del.click(); return true;
        }""")
        print("delete clicked:", clicked)
        if not clicked:
            return 1
        page.wait_for_timeout(2000)
        confirm = page.evaluate("""() => {
          const btns = [...document.querySelectorAll('button')].filter(b => b.offsetParent !== null);
          const d = btns.find(b => /^\\s*delete\\s*$/i.test((b.innerText || '').trim()));
          if (!d) return false;
          d.click(); return true;
        }""")
        print("confirm clicked:", confirm)
        page.wait_for_timeout(5000)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        still = page.evaluate("(n) => (document.body.innerText || '').includes(n)", NEEDLE)
        print("text still present after delete:", still)
        return 0 if not still else 1
    finally:
        pw.stop()


if __name__ == "__main__":
    raise SystemExit(main())
