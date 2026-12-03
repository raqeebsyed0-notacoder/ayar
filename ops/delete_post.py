#!/usr/bin/env python3
"""Delete a LinkedIn post by matching its text. Used to pull an unapproved post immediately.

  python3 ops/delete_post.py --match "Lab run, 1 Dec 2026" --dry-run
  python3 ops/delete_post.py --match "Lab run, 1 Dec 2026"

Matches the post on the profile's activity page, opens its control menu, clicks Delete,
confirms in the dialog, and reads the page back to prove the post is gone. Never guesses:
if no post carries the text, or more than one does, it stops and prints what it saw.
"""
from __future__ import annotations
import argparse, re, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect  # noqa: E402

PROFILE_ACTIVITY = "https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", required=True, help="text from the post's own copy")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    pw, browser, page = connect()
    try:
        page.goto(PROFILE_ACTIVITY, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)
        for _ in range(4):
            page.mouse.wheel(0, 1200)
            page.wait_for_timeout(1200)

        handle = page.evaluate("""(needle) => {
          const posts = [...document.querySelectorAll('div.feed-shared-update-v2, article')];
          const hits = posts.filter(p => (p.innerText || '').includes(needle));
          if (hits.length !== 1) return {count: hits.length, texts: hits.slice(0,3).map(h => (h.innerText||'').slice(0,120))};
          hits[0].setAttribute('data-target-post', '1');
          return {count: 1, text: (hits[0].innerText || '').slice(0, 160)};
        }""", a.match)
        print("match:", handle)
        if handle.get("count") != 1:
            print("STOP: expected exactly one post carrying that text")
            return 1
        if a.dry_run:
            print("dry run: would open the control menu and delete")
            return 0

        # open the post's control menu
        opened = page.evaluate("""() => {
          const post = document.querySelector('[data-target-post="1"]');
          if (!post) return 'no post';
          const btns = [...post.querySelectorAll('button')];
          const menu = btns.find(b => (b.getAttribute('aria-label') || '').toLowerCase().includes('control menu'))
                    || btns[btns.length - 1];
          if (!menu) return 'no menu button';
          menu.setAttribute('data-menu-btn', '1');
          menu.click();
          return 'clicked: ' + (menu.getAttribute('aria-label') || 'button');
        }""")
        print("menu:", opened)
        page.wait_for_timeout(1500)

        deleted = page.evaluate("""() => {
          const items = [...document.querySelectorAll('div[role="button"], li div[role="button"], .artdeco-dropdown__item, li button, div[role="menuitem"]')];
          const del = items.find(el => /^\\s*delete( post)?\\s*$/i.test((el.innerText || '').trim()));
          if (!del) return {ok: false, seen: items.slice(0, 12).map(e => (e.innerText||'').trim().slice(0,24))};
          del.setAttribute('data-del-btn', '1');
          del.click();
          return {ok: true, label: (del.innerText || '').trim()};
        }""")
        print("delete item:", deleted)
        if not deleted.get("ok"):
            print("STOP: no Delete item in the opened menu")
            return 1
        page.wait_for_timeout(1500)

        confirm = page.evaluate("""() => {
          const btns = [...document.querySelectorAll('button')];
          const d = btns.find(b => /^\\s*delete\\s*$/i.test((b.innerText || '').trim()) && b.offsetParent !== null);
          if (!d) return {ok: false, seen: btns.filter(b=>b.offsetParent).slice(0,10).map(b=>(b.innerText||'').trim().slice(0,18))};
          d.click();
          return {ok: true};
        }""")
        print("confirm:", confirm)
        page.wait_for_timeout(4000)

        page.goto(PROFILE_ACTIVITY, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        still = page.evaluate("""(needle) => {
          const posts = [...document.querySelectorAll('div.feed-shared-update-v2, article')];
          return posts.filter(p => (p.innerText || '').includes(needle)).length;
        }""", a.match)
        print(f"posts still carrying the text: {still}")
        return 0 if still == 0 else 1
    finally:
        try:
            pw.stop()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
