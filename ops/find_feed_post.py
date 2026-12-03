#!/usr/bin/env python3
"""Find my own post in the feed by its text and report the controls available on it."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "scripts"))
from linkedin_bot import connect

NEEDLE = "Lab run"
pw, browser, page = connect()
try:
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    for _ in range(5):
        page.mouse.wheel(0, 1000)
        page.wait_for_timeout(1200)

    found = page.evaluate("""(needle) => {
      const all = [...document.querySelectorAll('div[data-id], div.feed-shared-update-v2, article, section')];
      const hits = all.filter(el => (el.innerText || '').includes(needle));
      const smallest = hits.sort((a,b) => (a.innerText||'').length - (b.innerText||'').length)[0];
      if (!smallest) return {hit: false};
      // climb to the post container (it holds the actor name and the control menu)
      let post = smallest;
      for (let i = 0; i < 8 && post.parentElement; i++) {
        const t = post.innerText || '';
        if (t.length > 60 && [...post.querySelectorAll('button')].some(b => (b.getAttribute('aria-label')||'').toLowerCase().includes('control menu'))) break;
        post = post.parentElement;
      }
      post.setAttribute('data-target-post', '1');
      return {hit: true, size: (post.innerText||'').length,
              head: (post.innerText||'').replace(/\\s+/g,' ').slice(0,120),
              buttons: [...post.querySelectorAll('button')].map(b => (b.getAttribute('aria-label')||b.innerText||'').trim().slice(0,60))};
    }""", NEEDLE)
    print("feed search:", found)
finally:
    pw.stop()
