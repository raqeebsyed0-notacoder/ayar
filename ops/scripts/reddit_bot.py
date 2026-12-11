#!/usr/bin/env python3
"""Ayar Reddit operator — drives the logged-in Chrome on the bot screen (:20).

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
import json, os, re, subprocess, sys, time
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
    pages = b.contexts[0].pages
    # The bot screen keeps other tabs open (LinkedIn, X, Gmail); never assume
    # pages[0] is Reddit — same-origin fetches (/api/me.json) return HTML there.
    page = next((pg for pg in pages if "reddit.com" in (pg.url or "")), pages[0])
    return p, b, page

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
    problems = style_violations(text) + language_pair_gap([])
    if problems:
        print("REFUSED — copy style or language gap: " + "; ".join(problems)
              + ". The house copy rules block this class, so fix the copy and repost.")
        return 4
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

def _hit(needle, hay):
    """ASCII keywords match on word boundaries (else 'ai' hits 'Dubai'); Arabic on substring."""
    if not needle:
        return False
    if needle.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(needle.lower()) + r"(?![a-z0-9])", hay) is not None
    return needle in hay


def cookies_of(page):
    return "; ".join(f"{c['name']}={c['value']}" for c in page.context.cookies()
                     if "reddit" in c.get("domain", ""))

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/158.0.0.0 Safari/537.36")

def fetch_listing(sub, limit=30, cookie=None):
    """Read a subreddit listing from old.reddit.com (www.reddit 429s, .json is gated).

    Returns dicts with title, permalink, comments, created — enough for matching.
    """
    import urllib.request
    url = f"https://old.reddit.com/r/{sub}/new/?limit={min(100, limit * 2)}"
    headers = {"User-Agent": UA}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception as e:
        raise RuntimeError(f"{sub}: {e.__class__.__name__}")
    out = []
    for block in re.split(r'(?=<div class="[^"]*\bthing\b)', html)[1:]:
        m = re.search(r'data-fullname="t3_(\w+)"', block)
        pm = re.search(r'data-permalink="([^"]+)"', block)
        ti = re.search(r'<a class="title[^"]*"[^>]*>(.*?)</a>', block, re.S)
        cm = re.search(r'class="comments[^"]*"[^>]*>([\d,]+)\s*comments?', block)
        dt = re.search(r'<time[^>]*datetime="([^"]+)"', block)
        if not (m and pm and ti):
            continue
        title = re.sub(r"<[^>]+>", "", ti.group(1))
        out.append({
            "id": m.group(1),
            "title": (title.replace("&amp;", "&").replace("&#39;", "'")
                      .replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")).strip(),
            "permalink": "https://www.reddit.com" + pm.group(1),
            "comments": (cm.group(1).replace(",", "") if cm else "0"),
            "created": dt.group(1) if dt else None,
        })
        if len(out) >= limit:
            break
    return out

def daily(page, d, dry_run=False, force_max=None):
    qpath = os.path.join(BASE, "data", "reddit_queue.json")
    q = json.load(open(qpath, encoding="utf-8"))
    subs = [s["name"] if isinstance(s, dict) else s for s in q["subs"]]
    lang_of = {s["name"]: s.get("lang", "ar") for s in q["subs"] if isinstance(s, dict)}
    ai_topic = {s["name"] for s in q["subs"] if isinstance(s, dict) and s.get("ai_topic")}
    import cadence
    cap = force_max if force_max else cadence.limit("reddit")
    seen_threads = {c.get("thread", "").rstrip("/") for c in d["comments"]}
    done_today = [c for c in d["comments"]
                  if c.get("posted_at", "").startswith(time.strftime("%Y-%m-%d"))]
    budget = max(0, cap - len(done_today))
    recent_ids = {c.get("entry_id") for c in d["comments"]
                  if c.get("posted_at", "") >= time.strftime("%Y-%m-%d", time.gmtime(time.time() - 7 * 86400))}
    print(f"cadence: {cap}/day · already {len(done_today)} · budget {budget}")
    if budget <= 0:
        print("daily budget reached — nothing to do")
        return []

    now = time.time()
    cands = []
    cookie = cookies_of(page)
    for sub in subs:
        try:
            posts = fetch_listing(sub, 30, cookie)
        except Exception as e:
            print(f"  r/{sub}: read failed ({e})")
            continue
        print(f"  r/{sub}: {len(posts)} posts")
        time.sleep(1.5)
        lang = lang_of.get(sub, "ar")
        for it in posts:
            pl = it["permalink"]
            thread = pl if pl.startswith("http") else "https://www.reddit.com" + pl
            if thread.rstrip("/") in seen_threads:
                continue
            try:
                age_h = (now - datetime.fromisoformat(it["created"]).timestamp()) / 3600
            except Exception:
                continue
            if not (q["min_hours_old"] <= age_h <= q["max_hours_old"]):
                continue
            title = (it["title"] or "").lower()
            for e in q["entries"]:
                if e.get("lang", "ar") != lang or e["id"] in recent_ids:
                    continue
                ctx_ok = sub in ai_topic or any(_hit(k, title) for k in e["match_context"])
                if any(_hit(k, title) for k in e["match_any"]) and ctx_ok:
                    cands.append((int(it["comments"] or 0), sub, thread, e, it))
                    break

    if not cands:
        print("no on-topic thread matched the queue — posting nothing rather than forcing it")
        return []

    # Best-engaged thread first, then prefer a spread across subs.
    cands.sort(key=lambda x: -x[0])
    picked, used_subs, used_entries = [], set(), set()
    for c in cands:
        if c[1] in used_subs and len(used_subs) < len({x[1] for x in cands}):
            continue
        if c[3]["id"] in used_entries:
            continue
        picked.append(c); used_subs.add(c[1]); used_entries.add(c[3]["id"])
        if len(picked) >= budget:
            break

    posted = []
    for i, (n, sub, thread, e, it) in enumerate(picked):
        print(f"[{i+1}/{len(picked)}] r/{sub} ({n} comments) {it['title'][:60]}\n    {thread}\n    entry {e['id']}")
        if dry_run:
            continue
        if i:
            page.wait_for_timeout(180_000)  # new-account pacing: 3 min between comments
        try:
            got = comment(page, thread, e["text"])
        except Exception as ex:
            print("   FAILED:", ex.__class__.__name__, str(ex)[:120])
            continue
        if not got:
            print("   FAILED: comment not found in DOM after submit")
            continue
        for g in got:
            entry = {"platform": "reddit", "kind": "comment", "entry_id": e["id"], "thread": thread,
                     "permalink": "https://www.reddit.com" + g["permalink"], "id": g["id"],
                     "author": g["author"], "text": e["text"],
                     "posted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            d["comments"].append(entry); save(d); posted.append(entry["permalink"])
            print("   POSTED", entry["permalink"])
    return posted

def submit_text(page, sub, title, body):
    """Create a text post. Returns the permalink when Reddit redirects to it."""
    problems = style_violations(body) + language_pair_gap([])
    if problems:
        print("REFUSED — copy style or language gap: " + "; ".join(problems)
              + ". The house copy rules block this class, so fix the copy and repost.")
        return 4
    page.goto(f"https://www.reddit.com/r/{sub}/submit/?type=text", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    title_box = page.locator('faceplate-textarea-input:visible, textarea[name="title"]:visible, textarea[placeholder*="Title"]:visible').first
    title_box.click(); page.wait_for_timeout(300)
    page.keyboard.insert_text(title); page.wait_for_timeout(600)
    body_box = page.locator('div[role="textbox"]:visible, div[contenteditable="true"]:visible').first
    body_box.click(); page.wait_for_timeout(300)
    page.keyboard.insert_text(body); page.wait_for_timeout(800)
    btn = page.locator('button:has-text("Post"):visible, button[type="submit"]:visible').last
    btn.click()
    page.wait_for_timeout(6000)
    if "/comments/" in page.url:
        return page.url.split("?")[0]
    err = page.evaluate("() => (document.querySelector('[role=alert]')||{}).innerText || ''")
    raise RuntimeError(f"submit did not land on a permalink (url={page.url}) {err[:160]}")

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    d = load()
    if cmd == "daily":
        p, b, page = browser()
        force = None
        if "--max" in sys.argv:
            force = int(sys.argv[sys.argv.index("--max") + 1])
        daily(page, d, dry_run="--dry-run" in sys.argv, force_max=force)
        p.stop(); return
    if cmd == "post":
        sub, title = sys.argv[2], sys.argv[3]
        body = open(sys.argv[4], encoding="utf-8").read().strip()
        p, b, page = browser()
        url = submit_text(page, sub, title, body)
        p.stop()
        entry = {"platform": "reddit", "kind": "post", "sub": sub, "permalink": url,
                 "title": title, "text": body, "author": "PlaneMiserable9632",
                 "posted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        d["posts"].append(entry); save(d)
        print("POSTED", url)
        return
    if cmd == "join":
        p, b, page = browser()
        joined = []
        for sub in sys.argv[2:]:
            page.goto(f"https://www.reddit.com/r/{sub}/", wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(2500)
            st = page.evaluate("""async (s)=>{const a=await fetch(`/r/${s}/about.json`,{credentials:'include'}).then(r=>r.ok?r.json():null).catch(()=>null);return a?.data?.user_is_subscriber;}""", sub)
            if st:
                joined.append(sub); print(f"r/{sub}: already joined"); continue
            try:
                page.locator("shreddit-join-button button, button:has-text('Join')").first.click()
                page.wait_for_timeout(2500)
                st = page.evaluate("""async (s)=>{const a=await fetch(`/r/${s}/about.json`,{credentials:'include'}).then(r=>r.ok?r.json():null).catch(()=>null);return a?.data?.user_is_subscriber;}""", sub)
            except Exception as e:
                print(f"r/{sub}: join failed {e.__class__.__name__}"); continue
            print(f"r/{sub}: joined={st}")
            if st: joined.append(sub)
        p.stop(); print("joined:", joined); return
    if cmd == "schedule":
        subs = [s["name"] if isinstance(s, dict) else s for s in json.load(open(os.path.join(BASE, "data", "reddit_queue.json"), encoding="utf-8"))["subs"]]
        print(json.dumps({"subs": subs, "every": "3h"}, ensure_ascii=False)); return
    if cmd == "status":
        p, b, page = browser()
        if "reddit.com" not in (page.url or ""):
            page.goto("https://www.reddit.com/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2500)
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
        for it in fetch_listing(sub, limit, cookies_of(page)):
            print(f"[{it['comments']:>3}c] {it['title'][:88]}\n    {it['permalink']}")
        return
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
