#!/usr/bin/env python3
"""Marqab operator for the founder's PERSONAL LinkedIn account (Ravoof Hussain Raqeeb Syed).

Drives the real logged-in Chrome on the bot screen over CDP (127.0.0.1:9333) — the same
persistent profile the guard keeps alive. No API keys, no scraping services.

  python3 ops/scripts/linkedin_bot.py status
  python3 ops/scripts/linkedin_bot.py post --text-file path.txt [--image path.png] [--dry-run]
  python3 ops/scripts/linkedin_bot.py comment --url https://www.linkedin.com/feed/update/urn:li:activity:123 --text "..."
  python3 ops/scripts/linkedin_bot.py check

Every post is written to data/linkedin.json with the text, the time and whether the
composer confirmed. A send is only recorded once the dialog closes and the post appears.

Human pace: this script refuses to post more than 2 items per calendar day or twice
within 20 minutes. LinkedIn flags accounts that publish in bursts.
"""
from __future__ import annotations

import argparse, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path

CDP = "http://127.0.0.1:9333"
LOG = Path(__file__).resolve().parents[1] / "data" / "linkedin.json"
MAX_PER_DAY = 2
MIN_GAP_SECONDS = 20 * 60

DEEP_EDITOR_JS = """(() => {
  function deep(root, sel, out){ root.querySelectorAll('*').forEach(e=>{ if(e.matches && e.matches(sel)) out.push(e); if(e.shadowRoot) deep(e.shadowRoot, sel, out); }); return out; }
  const eds = deep(document, 'div[contenteditable="true"]', []).filter(e=>e.offsetParent!==null || e.getRootNode()!==document);
  if(!eds.length) return null;
  const ed = eds[0]; ed.focus();
  const r = ed.getBoundingClientRect();
  return JSON.stringify({x: r.x + r.width/2, y: r.y + r.height/2});
})()"""

DEEP_BUTTON_JS = """(() => {
  function deep(root, sel, out){ root.querySelectorAll('*').forEach(e=>{ if(e.matches && e.matches(sel)) out.push(e); if(e.shadowRoot) deep(e.shadowRoot, sel, out); }); return out; }
  const wanted = %s;
  const btns = deep(document, 'button', []).filter(b => (b.innerText||'').trim().toLowerCase() === wanted || (b.getAttribute('aria-label')||'').toLowerCase() === wanted);
  if(!btns.length) return null;
  const b = btns[0]; b.click();
  return 'clicked';
})()"""


def load() -> dict:
    if LOG.exists():
        try:
            return json.loads(LOG.read_text())
        except Exception:
            pass
    return {"posts": [], "comments": []}


def save(d: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(d, ensure_ascii=False, indent=2))


def pace_ok(d: dict) -> tuple[bool, str]:
    today = datetime.now(timezone.utc).date().isoformat()
    today_posts = [p for p in d["posts"] if p.get("at", "").startswith(today)]
    if len(today_posts) >= MAX_PER_DAY:
        return False, f"already {len(today_posts)} posts today (cap {MAX_PER_DAY})"
    if today_posts:
        last = datetime.fromisoformat(today_posts[-1]["at"].replace("Z", "+00:00"))
        gap = (datetime.now(timezone.utc) - last).total_seconds()
        if gap < MIN_GAP_SECONDS:
            return False, f"last post {int(gap/60)} min ago (min gap {MIN_GAP_SECONDS//60} min)"
    return True, "ok"


def connect():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(CDP)
    ctx = browser.contexts[0]
    page = next((p for p in ctx.pages if "linkedin.com" in p.url), None)
    if page is None:
        page = ctx.new_page()
        page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    return pw, browser, page


def whoami(page) -> str | None:
    try:
        return page.evaluate("""(() => {
          const a = document.querySelector('a[href*="/in/"][href*="edit"], a[href*="/in/"]');
          return a ? a.getAttribute('href') : null;
        })()""")
    except Exception:
        return None


def cmd_status() -> int:
    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    time.sleep(3)
    li = [c for c in browser.contexts[0].cookies("https://www.linkedin.com") if c["name"] == "li_at"]
    print(f"session: {'YES (li_at present)' if li else 'NO — sign in on the bot screen'}")
    print(f"profile: {whoami(page)}")
    print(f"title:   {page.title()[:60]}")
    d = load()
    print(f"logged:  {len(d['posts'])} posts, {len(d['comments'])} comments")
    browser.close(); pw.stop()
    return 0 if li else 2


def cmd_post(text: str, image: str | None, dry: bool) -> int:
    d = load()
    ok, why = pace_ok(d)
    if not ok and not dry:
        print(f"REFUSED — {why}")
        return 3
    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    time.sleep(3)
    page.click('div[aria-label="Start a post"]', timeout=15000)
    time.sleep(3)

    pos = page.evaluate(DEEP_EDITOR_JS)
    if not pos:
        print("FAIL — composer editor not found")
        browser.close(); pw.stop(); return 4
    x, y = json.loads(pos)["x"], json.loads(pos)["y"]
    page.mouse.click(x, y)
    time.sleep(0.6)
    # type in chunks: LinkedIn's editor drops long pastes
    for i in range(0, len(text), 400):
        page.keyboard.type(text[i:i+400], delay=8)
        time.sleep(0.3)

    if image and os.path.exists(image):
        # attach via the hidden file input so we never depend on the file dialog
        try:
            inputs = page.locator('input[type="file"]')
            if inputs.count():
                inputs.first.set_input_files(image)
                time.sleep(4)
                print(f"image attached: {image}")
        except Exception as e:
            print(f"image attach failed: {str(e)[:80]}")

    if dry:
        print("DRY RUN — text typed into the composer, not posted:")
        print(text[:400])
        page.keyboard.press("Escape"); time.sleep(1)
        browser.close(); pw.stop()
        return 0

    clicked = page.evaluate(DEEP_BUTTON_JS % json.dumps("post"))
    if not clicked:
        print("FAIL — Post button not found")
        browser.close(); pw.stop(); return 5
    time.sleep(6)

    dialog_open = page.evaluate("!!document.querySelector('div[role=\"dialog\"]')")
    snippet = text.strip().splitlines()[0][:60]
    appeared = False
    try:
        page.wait_for_function(
            "(s) => document.body.innerText.includes(s)", arg=snippet, timeout=20000)
        appeared = True
    except Exception:
        pass

    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "text": text, "chars": len(text), "image": image,
             "dialog_open_after": dialog_open, "appeared_in_feed": appeared}
    if appeared and not dialog_open:
        d["posts"].append(entry); save(d)
        print(f"POSTED — {len(text)} chars, confirmed in feed. {snippet!r}")
        rc = 0
    else:
        print(f"UNVERIFIED — dialog_open={dialog_open} appeared={appeared}; not recorded as a post")
        rc = 6
    browser.close(); pw.stop()
    return rc



def cmd_search(query: str, limit: int = 10) -> int:
    """Find recent LinkedIn posts worth commenting on, newest first."""
    import urllib.parse
    pw, browser, page = connect()
    url = ("https://www.linkedin.com/search/results/content/?keywords="
           + urllib.parse.quote(query) + "&datePosted=%22past-week%22&sortBy=%22date_posted%22")
    page.goto(url, wait_until="domcontentloaded")
    time.sleep(6)
    rows = page.evaluate(r"""(n) => {
      const seen = new Set(), out = [];
      const links = [...document.querySelectorAll('a[href*="/feed/update/"], a[href*="urn:li:activity"]')];
      for (const a of links) {
        if (out.length >= n) break;
        const href = a.href.split('?')[0];
        if (seen.has(href)) continue;
        seen.add(href);
        let box = a;
        for (let i = 0; i < 6 && box.parentElement; i++) box = box.parentElement;
        const text = (box.innerText || '').replace(/\s+/g, ' ').trim();
        if (text.length < 80) continue;
        out.push({url: href, text: text.slice(0, 260)});
      }
      return {count: links.length, items: out};
    }""", limit)
    d = load()
    d.setdefault("searches", []).append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                         "query": query, "results": len(rows)})
    save(d)
    print(f"matched {rows.get('count', 0)} post links")
    print(json.dumps(rows.get("items", []), ensure_ascii=False, indent=1))
    rows = rows.get("items", [])
    browser.close(); pw.stop()
    return 0


def cmd_comment_search(query: str, index: int, text: str, dry: bool) -> int:
    """Comment on the Nth post of a LinkedIn search, without needing its permalink.

    LinkedIn's 2026 search results are server-driven and do not expose /feed/update/ links,
    so the comment is written inside the result card itself.
    """
    import urllib.parse
    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/search/results/content/?keywords=" + urllib.parse.quote(query)
              + "&datePosted=%22past-week%22", wait_until="domcontentloaded")
    time.sleep(6)
    posts = page.evaluate(r"""() => {
      const cands = [...document.querySelectorAll('div')].filter(el => {
        const t = (el.innerText || '');
        if (!t.startsWith('Feed post') || t.length < 300) return false;
        if (!el.querySelector('button[aria-label*="Comment" i]')) return false;
        // keep the deepest container so we do not pick a wrapper of all results
        return ![...el.querySelectorAll('div')].some(c => (c.innerText || '').startsWith('Feed post')
          && c.innerText.length > 300 && c.querySelector('button[aria-label*="Comment" i]'));
      });
      return cands.map(c => (c.innerText || '').replace(/\s+/g, ' ').slice(0, 220));
    }""")
    print(f"posts found: {len(posts)}")
    for i, preview in enumerate(posts[:5]):
        print(f"  [{i}] {preview[:150]}")
    if index >= len(posts):
        print("FAIL — index out of range")
        browser.close(); pw.stop(); return 4

    ok = page.evaluate("""(idx) => {
      const cands = [...document.querySelectorAll('div')].filter(el => {
        const t = (el.innerText || '');
        if (!t.startsWith('Feed post') || t.length < 300) return false;
        if (!el.querySelector('button[aria-label*="Comment" i]')) return false;
        return ![...el.querySelectorAll('div')].some(c => (c.innerText || '').startsWith('Feed post')
          && c.innerText.length > 300 && c.querySelector('button[aria-label*="Comment" i]'));
      });
      const el = cands[idx];
      if (!el) return false;
      el.scrollIntoView({block: 'center'});
      el.querySelector('button[aria-label*="Comment" i]').click();
      return true;
    }""", index)
    if not ok:
        print("FAIL — could not open the comment box")
        browser.close(); pw.stop(); return 5
    time.sleep(2.5)
    editor = page.query_selector('div[contenteditable="true"]:focus, div[contenteditable="true"]')
    if not editor:
        print("FAIL — no comment editor")
        browser.close(); pw.stop(); return 6
    editor.click(); time.sleep(0.4)
    page.keyboard.type(text, delay=12)
    if dry:
        print("DRY RUN — typed into the comment box, not submitted:\n" + text)
        page.keyboard.press("Escape"); time.sleep(1)
        browser.close(); pw.stop(); return 0
    page.keyboard.press("Control+Return")
    time.sleep(5)
    landed = page.evaluate("(t) => document.body.innerText.includes(t)", text[:40])
    if landed:
        d = load(); d.setdefault("comments", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "query": query, "index": index, "text": text, "via": "search"})
        save(d)
        print("COMMENTED — visible in the result card")
    else:
        print("UNVERIFIED — not found on the page")
    browser.close(); pw.stop()
    return 0 if landed else 7

def cmd_comment(url: str, text: str) -> int:
    pw, browser, page = connect()
    page.goto(url, wait_until="domcontentloaded")
    time.sleep(4)
    try:
        page.evaluate("""() => { window.scrollTo(0, 600); }""")
        time.sleep(1)
        btn = page.locator('button[aria-label*="Comment"]').first
        btn.click(timeout=8000); time.sleep(1.5)
        pos = page.evaluate(DEEP_EDITOR_JS)
        if not pos:
            print("FAIL — comment editor not found"); browser.close(); pw.stop(); return 4
        p = json.loads(pos); page.mouse.click(p["x"], p["y"]); time.sleep(0.3)
        page.keyboard.type(text, delay=10)
        page.keyboard.press("Control+Return")
        time.sleep(4)
        ok = page.evaluate("(t) => document.body.innerText.includes(t)", text[:40])
        if ok:
            d = load(); d["comments"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                              "url": url, "text": text}); save(d)
            print("COMMENTED — visible on page")
        else:
            print("UNVERIFIED — comment text not found on page")
        browser.close(); pw.stop()
        return 0 if ok else 6
    except Exception as e:
        print("FAIL", str(e)[:120]); browser.close(); pw.stop(); return 7


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "post", "comment", "check", "search", "comment-search"])
    ap.add_argument("--text"); ap.add_argument("--text-file")
    ap.add_argument("--image"); ap.add_argument("--url")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--query")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--index", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "status":
        return cmd_status()
    if a.cmd == "check":
        d = load()
        for p in d["posts"][-5:]:
            print(p["at"], "|", p["text"][:70].replace("\n", " "), "| feed:", p.get("appeared_in_feed"))
        return 0
    text = a.text or (Path(a.text_file).read_text(encoding="utf-8") if a.text_file else "")
    if a.cmd == "post":
        if not text.strip():
            sys.exit("post needs --text or --text-file")
        return cmd_post(text.strip(), a.image, a.dry_run)
    if a.cmd == "comment-search":
        if not (a.query and text.strip()):
            sys.exit("comment-search needs --query and --text")
        return cmd_comment_search(a.query, a.index, text.strip(), a.dry_run)
    if a.cmd == "search":
        if not a.query:
            sys.exit("search needs --query")
        return cmd_search(a.query, a.limit)
    if a.cmd == "comment":
        if not (a.url and text.strip()):
            sys.exit("comment needs --url and --text")
        return cmd_comment(a.url, text.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
