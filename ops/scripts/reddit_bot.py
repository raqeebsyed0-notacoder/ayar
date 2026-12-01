#!/usr/bin/env python3
"""Marqab Reddit operator — drives the logged-in Chrome on the bot screen (:20).

The browser is a real Chrome instance with a persistent profile, started with
--remote-debugging-port so this script can attach over CDP. Nothing here solves
captchas or bypasses a wall: if Chrome shows a challenge, a human clears it and
the same profile carries the session.

Commands
  status                      who am I, karma, CDP health
  rules <sub>                 subreddit rules + subscriber count
  watch <sub> [--limit N]     newest posts (title, score, comments, permalink)
  comment <thread-url> <file> post a comment from a text file, verify it landed
  log                         print recorded actions

State: data/reddit.json  (append-only log of everything actually posted)
"""
import json, os, subprocess, sys, time
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(BASE, "data", "reddit.json")
CDP = "http://127.0.0.1:9333"
PROFILE = "/home/euphoria/.cache/google-chrome-bot"
DISPLAY = ":20"
XAUTH = "/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/bot-desktop/Xauthority"

def load():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            d = json.load(f)
    else:
        d = {}
    d.setdefault("posts", [])
    d.setdefault("comments", [])
    d.setdefault("recent_drafts", [])
    return d

def save(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def cdp_up():
    try:
        import urllib.request
        with urllib.request.urlopen(CDP + "/json/version", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False

def launch():
    env = dict(os.environ, DISPLAY=DISPLAY, XAUTHORITY=XAUTH, TMPDIR="/tmp")
    subprocess.Popen(
        ["google-chrome", f"--user-data-dir={PROFILE}", "--remote-debugging-port=9333",
         "--remote-allow-origins=*", "--no-first-run", "--no-default-browser-check",
         "--window-size=1400,800", "--window-position=20,50",
         "https://www.reddit.com/"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)

def browser():
    if not cdp_up():
        launch()
        for _ in range(30):
            time.sleep(1)
            if cdp_up():
                break
        else:
            sys.exit("Chrome CDP did not come up on 9333")
    from playwright.sync_api import sync_playwright
    p = sync_playwright().start()
    b = p.chromium.connect_over_cdp(CDP)
    return p, b, b.contexts[0].pages[0]

def me(page):
    return page.evaluate("""async () => {
        const r = await fetch('/api/me.json', {credentials:'include'});
        if (!r.ok) return null;
        const j = await r.json(); const d = j.data || {};
        return {name:d.name, link_karma:d.link_karma, comment_karma:d.comment_karma, created_utc:d.created_utc};
    }""")

def rules(page, sub):
    return page.evaluate("""async (s) => {
        const a = await fetch(`/r/${s}/about.json`,{credentials:'include'}).then(r=>r.ok?r.json():null).catch(()=>null);
        const ru = await fetch(`/r/${s}/about/rules.json`,{credentials:'include'}).then(r=>r.ok?r.json():null).catch(()=>null);
        return {subscribers: a?.data?.subscribers, rules: (ru?.rules||[]).map(r=>({name:r.short_name, desc:r.description}))};
    }""", sub)

def newest(page, sub, limit=10):
    page.goto(f"https://www.reddit.com/r/{sub}/new/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3500)
    return page.evaluate("""(n) => [...document.querySelectorAll('shreddit-post')].slice(0,n).map(p=>{
        const a=p.querySelector('a[href*="/comments/"]');
        return {title:p.getAttribute('post-title'), permalink:a?a.getAttribute('href').split('?')[0]:null,
                score:p.getAttribute('score'), comments:p.getAttribute('comment-count'),
                created:p.getAttribute('created-timestamp')};})""", limit)

def comment(page, url, text):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    for _ in range(8):
        vis = page.locator("faceplate-textarea-input:visible")
        if vis.count():
            break
        page.mouse.wheel(0, 1200); page.wait_for_timeout(600)
    else:
        raise RuntimeError("comment box never became visible")
    # The placeholder is a lazy element: it sometimes needs a second click and
    # a few seconds before shreddit-composer expands into an editor.
    box = None
    for attempt in range(4):
        vis = page.locator("faceplate-textarea-input:visible")
        if vis.count():
            try:
                vis.first.scroll_into_view_if_needed(timeout=5000)
                vis.first.click(timeout=15000)
            except Exception:
                pass
        for _ in range(20):
            page.wait_for_timeout(500)
            cand = page.locator('shreddit-composer div[role="textbox"]:visible')
            if cand.count():
                box = cand.first
                break
        if box is not None:
            break
        page.mouse.wheel(0, 400); page.wait_for_timeout(500)
    if box is None:
        raise RuntimeError("composer never expanded into an editor")
    box.click(); page.wait_for_timeout(400)
    page.keyboard.insert_text(text); page.wait_for_timeout(1200)
    typed = page.evaluate("""() => document.querySelector('shreddit-composer div[role="textbox"]')?.innerText||''""")
    if typed.strip()[:20] != text.strip()[:20]:
        raise RuntimeError(f"text did not land in the editor: {typed[:60]!r}")
    page.locator('shreddit-composer button[type="submit"]:visible').first.click()
    page.wait_for_timeout(5000)
    probe = text.strip()[:24]
    got = page.evaluate("""(probe) => {
        const out=[];
        document.querySelectorAll('shreddit-comment').forEach(c=>{
            const t=c.innerText||'';
            if(t.includes(probe)) out.push({id:c.getAttribute('thingid'), permalink:c.getAttribute('permalink'), author:c.getAttribute('author')});
        });
        return out.slice(0,3);
    }""", probe)
    return got

def daily(page, d, dry_run=False):
    qpath = os.path.join(BASE, "data", "reddit_queue.json")
    q = json.load(open(qpath, encoding="utf-8"))
    seen_threads = {c.get("thread", "").rstrip("/") for c in d["comments"]}
    recent = [c for c in d["comments"] if c.get("posted_at", "") >= time.strftime("%Y-%m-%d", time.gmtime(time.time() - 7 * 86400))]
    used_today = sum(1 for c in d["comments"] if c.get("posted_at", "").startswith(time.strftime("%Y-%m-%d")))
    budget = max(0, q.get("max_comments_per_day", 1) - used_today)
    print(f"budget today: {budget} (already {used_today})")
    if budget <= 0:
        print("daily budget reached — nothing to do")
        return
    now = time.time()
    cands = []
    for sub in q["subs"]:
        for it in newest(page, sub, 30):
            if not it["permalink"]:
                continue
            thread = "https://www.reddit.com" + it["permalink"]
            if thread.rstrip("/") in seen_threads:
                continue
            try:
                age_h = (now - datetime.fromisoformat(it["created"]).timestamp()) / 3600
            except Exception:
                continue
            if not (q["min_hours_old"] <= age_h <= q["max_hours_old"]):
                continue
            title = it["title"] or ""
            for e in q["entries"]:
                if e["id"] in {c.get("entry_id") for c in recent}:
                    continue
                if any(k in title for k in e["match_any"]) and any(k in title for k in e["match_context"]):
                    cands.append((int(it["comments"] or 0), sub, thread, e, it))
                    break
    if not cands:
        print("no on-topic thread matched the queue — posting nothing rather than forcing it")
        return
    cands.sort(key=lambda x: -x[0])
    n, sub, thread, e, it = cands[0]
    print(f"picked r/{sub} ({n} comments): {it['title'][:70]}\n  {thread}\n  entry: {e['id']}")
    if dry_run:
        print("DRY RUN — not posting")
        return
    got = comment(page, thread, e["text"])
    if not got:
        print("FAILED: comment not found in DOM")
        return
    for g in got:
        entry = {"platform": "reddit", "kind": "comment", "entry_id": e["id"], "thread": thread,
                 "permalink": "https://www.reddit.com" + g["permalink"], "id": g["id"],
                 "author": g["author"], "text": e["text"],
                 "posted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        d["comments"].append(entry); save(d)
        print("POSTED", entry["permalink"])

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    d = load()
    if cmd == "daily":
        p, b, page = browser()
        daily(page, d, dry_run="--dry-run" in sys.argv)
        p.stop(); return
    if cmd == "status":
        p, b, page = browser()
        print("CDP:", cdp_up(), "| page:", page.url)
        print("me:", me(page))
        print(json.dumps({"posts": len(d["posts"]), "comments": len(d["comments"])}, ensure_ascii=False))
        p.stop(); return
    if cmd == "rules":
        p, b, page = browser(); print(json.dumps(rules(page, sys.argv[2]), ensure_ascii=False, indent=1)); p.stop(); return
    if cmd == "watch":
        sub = sys.argv[2]; limit = 10
        if "--limit" in sys.argv: limit = int(sys.argv[sys.argv.index("--limit") + 1])
        p, b, page = browser()
        for it in newest(page, sub, limit):
            print(f"[{it['score']:>4} pts {it['comments']:>3}c] {it['title'][:88]}\n    {it['permalink']}")
        p.stop(); return
    if cmd == "comment":
        url, path = sys.argv[2], sys.argv[3]
        text = open(path, encoding="utf-8").read().strip()
        p, b, page = browser()
        got = comment(page, url, text)
        p.stop()
        if not got:
            sys.exit("comment NOT found in DOM after submit — treat as failed")
        for g in got:
            entry = {"platform": "reddit", "kind": "comment", "thread": url,
                     "permalink": "https://www.reddit.com" + g["permalink"], "id": g["id"],
                     "author": g["author"], "text": text,
                     "posted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            d["comments"].append(entry); save(d)
            print("POSTED", entry["permalink"])
        return
    if cmd == "log":
        print(json.dumps(d, ensure_ascii=False, indent=1)); return
    sys.exit(__doc__)

if __name__ == "__main__":
    main()
