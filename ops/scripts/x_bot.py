#!/usr/bin/env python3
"""Ayar operator for X (@zombie_1810), driven through the logged-in bot-screen Chrome.

  python3 ops/scripts/x_bot.py status
  python3 ops/scripts/x_bot.py post --text-file path.txt [--image path.png] [--dry-run]
  python3 ops/scripts/x_bot.py reply --url https://x.com/handle/status/123 --text "..."
  python3 ops/scripts/x_bot.py search --query "Arabic model dialect" [--limit 10]

Same rules as the LinkedIn operator: human pace (max 6 posts/day, 20 min apart),
every action recorded in data/x.json only after it is visible on the page.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path

CDP = "http://127.0.0.1:9333"
sys.path.insert(0, str(Path(__file__).resolve().parent))
# The house copy rules live in copy_rules so every publisher applies the same
# style and language gate before anything reaches a public surface.
from copy_rules import language_pair_gap, style_violations
LOG = Path(__file__).resolve().parents[2] / "data" / "x.json"
MAX_PER_DAY = 6
MIN_GAP_SECONDS = 20 * 60


def load() -> dict:
    if LOG.exists():
        try:
            return json.loads(LOG.read_text())
        except Exception:
            pass
    return {"posts": [], "replies": [], "searches": []}


def save(d: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(d, ensure_ascii=False, indent=2))


def pace_ok(d: dict) -> tuple[bool, str]:
    today = datetime.now(timezone.utc).date().isoformat()
    today_posts = [p for p in d["posts"] if p.get("at", "").startswith(today)]
    if len(today_posts) >= MAX_PER_DAY:
        return False, f"{len(today_posts)} posts today (cap {MAX_PER_DAY})"
    if today_posts:
        last = datetime.fromisoformat(today_posts[-1]["at"].replace("Z", "+00:00"))
        gap = (datetime.now(timezone.utc) - last).total_seconds()
        if gap < MIN_GAP_SECONDS:
            return False, f"last post {int(gap/60)} min ago"
    return True, "ok"


def connect():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(CDP)
    ctx = browser.contexts[0]
    page = next((p for p in ctx.pages if "x.com" in p.url or "twitter.com" in p.url), None)
    if page is None:
        page = ctx.new_page(); page.goto("https://x.com/home", wait_until="domcontentloaded")
    return pw, browser, page


def identity(page) -> str | None:
    try:
        return page.evaluate("""(() => {
          const b=document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
          return b ? b.innerText.replace(/\\n/g,' ') : null;})()""")
    except Exception:
        return None


def cmd_status() -> int:
    pw, browser, page = connect()
    page.goto("https://x.com/home", wait_until="domcontentloaded"); time.sleep(3)
    tok = [c for c in browser.contexts[0].cookies("https://x.com") if c["name"] == "auth_token"]
    print(f"session: {'YES (auth_token)' if tok else 'NO — sign in on the bot screen'}")
    print(f"account: {identity(page)}")
    d = load()
    print(f"logged:  {len(d['posts'])} posts, {len(d['replies'])} replies")
    browser.close(); pw.stop()
    return 0 if tok else 2


def cmd_post(text: str, image: str | None, dry: bool) -> int:
    d = load()
    problems = style_violations(text) + language_pair_gap([image] if image else [])
    if problems:
        print("REFUSED — copy style or language gap: " + "; ".join(problems)
              + ". The house copy rules block this class, so fix the copy and repost.")
        return 4
    ok, why = pace_ok(d)
    if not ok and not dry:
        print(f"REFUSED — {why}"); return 3
    pw, browser, page = connect()
    page.goto("https://x.com/compose/post", wait_until="domcontentloaded"); time.sleep(3)
    try:
        page.click('[data-testid="tweetTextarea_0"]', timeout=10000)
    except Exception:
        page.goto("https://x.com/home", wait_until="domcontentloaded"); time.sleep(3)
        page.click('[data-testid="SideNav_NewTweet_Button"], a[href="/compose/post"]', timeout=10000)
        time.sleep(2)
        page.click('[data-testid="tweetTextarea_0"]', timeout=10000)
    page.keyboard.type(text, delay=12)
    if image and os.path.exists(image):
        try:
            page.locator('input[type="file"]').first.set_input_files(image); time.sleep(4)
            print("image attached")
        except Exception as e:
            print("image attach failed:", str(e)[:70])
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
        print("DRY RUN — typed, not posted:\n" + text[:300])
        page.keyboard.press("Escape"); time.sleep(1)
        browser.close(); pw.stop(); return 0
    btn = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first
    btn.click(timeout=10000); time.sleep(6)
    # The composer clearing means the send was accepted. Confirmation is a NEW post on the
    # home timeline: reading the page body matched the text still in the composer, so a failed
    # post was once logged as published (2026-12-11). Never record without the new status id.
    sent = False
    for _ in range(12):
        try:
            left = page.evaluate("""()=>{const e=document.querySelector('[data-testid="tweetTextarea_0"]');
              return e ? (e.innerText || '').trim().length : 0;}""")
        except Exception:
            left = 0
        if left == 0:
            sent = True
            break
        time.sleep(1)
    if not sent:
        print("UNVERIFIED — composer still holds the text; not recorded")
        browser.close(); pw.stop()
        return 6
    permalink = None
    status_id = None
    try:
        page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=45000); time.sleep(5)
        for _ in range(6):
            rows = page.evaluate("""(t)=>[...document.querySelectorAll('article')].slice(0,12).map(a=>{
                const l=[...a.querySelectorAll('a[href*="/status/"]')].map(x=>x.href);
                const u=l.find(x=>x.includes('/status/'))||'';
                const m=u.match(/status\\/(\\d+)/);
                return {id:m?m[1]:null, has:(a.innerText||'').includes(t)};})""", text[:40])
            hit = next((r for r in rows if r["id"] and r["has"]), None)
            if hit:
                status_id = hit["id"]
                permalink = f"https://x.com/zombie_1810/status/{hit['id']}"
                break
            page.reload(wait_until="domcontentloaded"); time.sleep(4)
    except Exception:
        pass
    if permalink:
        d["posts"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           "text": text, "chars": len(text), "image": image,
                           "id": status_id, "url": permalink, "state": "PUBLISHED", "verified": True})
        save(d); print(f"POSTED — {len(text)} chars, visible on X {permalink}")
        rc = 0
    else:
        print("UNVERIFIED — composer cleared but no new post on the profile; not recorded"); rc = 6
    browser.close(); pw.stop()
    return rc


def _timeline_reply_ids(page) -> set[str]:
    """Status ids of our own posts on the with_replies timeline (top of the list)."""
    try:
        return set(page.evaluate("""()=>[...document.querySelectorAll('article')].slice(0,12)
          .filter(a=>(a.innerText||'').includes('@zombie_1810'))
          .map(a=>{const l=[...a.querySelectorAll('a[href*="/status/"]')].map(x=>x.href);
                   const m=(l.find(u=>u.includes('/status/'))||'').match(/status\\/(\\d+)/);
                   return m?m[1]:null;}).filter(Boolean)"""))
    except Exception:
        return set()


def cmd_reply(url: str, text: str) -> int:
    pw, browser, page = connect()
    problems = style_violations(text) + language_pair_gap([])
    if problems:
        print("REFUSED — copy style or language gap: " + "; ".join(problems)
              + ". The house copy rules block this class, so fix the copy and repost.")
        return 4
    timeline = "https://x.com/zombie_1810/with_replies"
    # Snapshot our own reply ids first: the confirmation below must find a reply that did not
    # exist before this send, or an identical older reply reads as success for a send that
    # never happened.
    before: set[str] = set()
    try:
        page.goto(timeline, wait_until="domcontentloaded", timeout=45000); time.sleep(5)
        before = _timeline_reply_ids(page)
    except Exception:
        before = set()
    page.goto(url, wait_until="domcontentloaded"); time.sleep(3)
    try:
        page.click('[data-testid="reply"]', timeout=10000); time.sleep(1.5)
        page.click('[data-testid="tweetTextarea_0"]', timeout=8000)
        page.keyboard.press("Control+A")  # clear a restored draft before typing
        page.keyboard.type(text, delay=12)
    except Exception as e:
        print("FAIL composer —", str(e)[:140]); browser.close(); pw.stop(); return 7
    typed = page.evaluate("""()=>{const e=document.querySelector('[data-testid="tweetTextarea_0"]');
      return e ? (e.innerText || '').trim().length : 0;}""")
    if typed < max(10, len(text) // 2):
        print(f"FAIL not typed — composer holds {typed} chars; nothing sent")
        browser.close(); pw.stop(); return 7
    page.keyboard.press("Control+Enter"); time.sleep(3)
    # The composer clearing means the send was accepted. Confirmation is a NEW reply on our
    # with_replies timeline: reading the thread page missed children, and reading the page body
    # matched the text still in the composer, so three live replies were once logged as failures
    # and would have been posted again the next hour (2026-12-08).
    sent = False
    for _ in range(12):
        try:
            left = page.evaluate("""()=>{const e=document.querySelector('[data-testid="tweetTextarea_0"]');
              return e ? (e.innerText || '').trim().length : 0;}""")
        except Exception:
            left = 0
        if left == 0:
            sent = True
            break
        time.sleep(1)
    if not sent:
        print("UNVERIFIED — composer still holds the text; not recorded")
        browser.close(); pw.stop(); return 6
    ok = False
    permalink = None
    try:
        page.goto(timeline, wait_until="domcontentloaded", timeout=45000)
        time.sleep(5)
        for _ in range(6):
            rows = page.evaluate("""(t)=>[...document.querySelectorAll('article')].slice(0,12).map(a=>{
                const l=[...a.querySelectorAll('a[href*="/status/"]')].map(x=>x.href);
                const u=l.find(x=>x.includes('/status/'))||'';
                const m=u.match(/status\\/(\\d+)/);
                return {id:m?m[1]:null, has:(a.innerText||'').includes(t)};})""", text[:40])
            hit = next((r for r in rows if r["id"] and r["id"] not in before and r["has"]), None)
            if hit:
                ok = True
                permalink = f"https://x.com/zombie_1810/status/{hit['id']}"
                break
            page.reload(wait_until="domcontentloaded")
            time.sleep(4)
    except Exception:
        ok = False
    if ok:
        d = load(); d["replies"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                         "url": url, "text": text, "permalink": permalink}); save(d)
        print(f"REPLIED — visible on the profile {permalink}")
    else:
        print("UNVERIFIED — composer cleared but no new reply on the profile; not recorded")
    browser.close(); pw.stop()
    return 0 if ok else 6


def cmd_search(query: str, limit: int) -> int:
    pw, browser, page = connect()
    import urllib.parse
    page.goto(f"https://x.com/search?q={urllib.parse.quote(query)}&f=live", wait_until="domcontentloaded")
    time.sleep(5)
    if "/account/access" in page.url or "Just a moment" in page.title():
        body = page.evaluate("document.body ? document.body.innerText.slice(0, 400) : ''")
        ray = " ".join(body.split()).split("Ray ID:")[-1].strip().split()[0] if "Ray ID:" in body else "unknown"
        d = load(); d.setdefault("searches", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "query": query, "results": 0, "blocked": f"cloudflare ray {ray}"})
        save(d)
        print(f"FAIL blocked by Cloudflare verification page {page.url} Ray ID: {ray}")
        browser.close(); pw.stop()
        return 8
    rows = page.evaluate("""(n) => [...document.querySelectorAll('article')].slice(0, n).map(a => {
        const link = a.querySelector('a[href*="/status/"]');
        const txt = (a.innerText || '').replace(/\\s+/g, ' ').slice(0, 240);
        return {url: link ? link.href : null, text: txt};
      })""", limit)
    d = load(); d.setdefault("searches", []).append(
        {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "query": query, "results": len(rows)})
    save(d)
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    browser.close(); pw.stop()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "post", "reply", "search"])
    ap.add_argument("--text"); ap.add_argument("--text-file"); ap.add_argument("--image")
    ap.add_argument("--url"); ap.add_argument("--query"); ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "status":
        return cmd_status()
    text = a.text or (Path(a.text_file).read_text(encoding="utf-8") if a.text_file else "")
    if a.cmd == "post":
        if not text.strip(): sys.exit("post needs --text or --text-file")
        return cmd_post(text.strip(), a.image, a.dry_run)
    if a.cmd == "reply":
        if not (a.url and text.strip()): sys.exit("reply needs --url and --text")
        return cmd_reply(a.url, text.strip())
    if a.cmd == "search":
        if not a.query: sys.exit("search needs --query")
        return cmd_search(a.query, a.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
