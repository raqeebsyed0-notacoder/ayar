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
LOG = Path(__file__).resolve().parents[2] / "data" / "linkedin.json"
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
    """Publish a post.

    LinkedIn moved the composer: the feed modal no longer opens from the "Start a post" box, and
    /feed/?shareActive=true now redirects to /sharing/compose, whose editor is
    div[role=textbox][contenteditable="true"] rather than a contenteditable inside a dialog.
    Success is only ever the text appearing in the profile's own recent activity.
    """
    d = load()
    ok, why = pace_ok(d)
    if not ok and not dry:
        print(f"REFUSED — {why}")
        return 3

    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/feed/?shareActive=true", wait_until="domcontentloaded")
    time.sleep(6)

    ed = page.locator('div[role=textbox][contenteditable="true"]').first
    if not ed.count():
        print(f"FAIL — composer editor not found (url {page.url[:60]})")
        browser.close(); pw.stop(); return 4
    ed.click()
    time.sleep(0.5)

    # LinkedIn's editor drops long single pastes; type in chunks
    for i in range(0, len(text), 300):
        page.keyboard.type(text[i:i + 300], delay=5)
        time.sleep(0.25)
    time.sleep(1.5)

    if image and os.path.exists(image):
        try:
            inputs = page.locator('input[type="file"]')
            if inputs.count():
                inputs.first.set_input_files(image)
                time.sleep(4)
                print(f"image attached: {image}")
        except Exception as e:
            print(f"image attach failed: {str(e)[:80]}")

    # Laya voice gate: advisory only, because its measured accuracy on this task is 0.50.
    # A flag the agent must look at is useful; an automatic block on a coin flip is not.
    try:
        import subprocess as _sp, sys as _s
        _q = _sp.run([_s.executable, "ops/laya.py", "choice", "--state", text[:900],
                      "--instructions", "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
                      "--options", "on-voice|hyped|vague"], capture_output=True, text=True, timeout=30).stdout.strip()
        if _q and not _q.startswith("on-voice"):
            print(f"VOICE FLAG — {_q} (advisory; reconsider the wording before posting)")
    except Exception:
        pass

    if dry:
        print("DRY RUN — text typed into the composer, not posted:")
        print(text[:400])
        browser.close(); pw.stop()
        return 0

    btn = page.locator('button:has-text("Post")').first
    if not btn.count():
        print("FAIL — Post button not found")
        browser.close(); pw.stop(); return 5
    if btn.is_disabled():
        print("FAIL — Post button still disabled after typing (over the account limit?)")
        browser.close(); pw.stop(); return 6
    btn.click()
    time.sleep(8)

    # verify on the profile, not on the page we just left
    snippet = text.strip().splitlines()[0][:50]
    page.goto("https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/",
              wait_until="domcontentloaded")
    time.sleep(6)
    appeared = page.evaluate("(s) => (document.body.innerText||'').includes(s)", snippet)

    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "text": text, "chars": len(text), "image": image,
             "verified_on_profile": appeared, "path": "sharing/compose"}
    if appeared:
        d.setdefault("posts", []).append(entry)
        save(d)
        print(f"POSTED — {len(text)} chars, verified on the profile")
    else:
        print("UNVERIFIED — composer accepted the text but the post is not on the profile; not recorded")
        browser.close(); pw.stop()
        return 7

    browser.close(); pw.stop()
    return 0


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
    ap.add_argument("cmd", choices=["status", "post", "comment", "check", "search", "comment-search", "find-people", "dm", "connect"])
    ap.add_argument("--text"); ap.add_argument("--text-file")
    ap.add_argument("--image"); ap.add_argument("--url")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--query")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--company")
    ap.add_argument("--person")
    ap.add_argument("--note")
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
    if a.cmd == "connect":
        if not (a.person and a.note):
            sys.exit("connect needs --person and --note")
        return cmd_connect(a.person, a.note, a.dry_run)
    if a.cmd == "find-people":
        if not a.company:
            sys.exit("find-people needs --company")
        return cmd_find_people(a.company, a.limit)
    if a.cmd == "dm":
        if not (a.person and text.strip()):
            sys.exit("dm needs --person and --text")
        return cmd_dm(a.person, text.strip(), a.dry_run)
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
