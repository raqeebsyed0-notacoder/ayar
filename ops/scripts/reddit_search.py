#!/usr/bin/env python3
"""Ayar Reddit search pass — the wide net the /new listing scan misses.

`reddit_bot.py daily` reads each queued subreddit's /new listing; threads that
never surface there (or subs not in the queue) are found by search. This script
runs the Founder's full query list through the logged-in session (cookies taken
from the bot-screen Chrome over CDP), then reads each candidate thread so a reply
can answer the actual question.

Usage: /usr/bin/python3 ops/scripts/reddit_search.py [--hours 48] [--max 12]

Read-only. Posting stays with `reddit_bot.py comment <url> <file>`.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(BASE, "data", "reddit.json")
CDP = "http://127.0.0.1:9333"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/158.0.0.0 Safari/537.36")

QUERIES = ["لهجة", "نجدي", "خليجي", "ذكاء اصطناعي", "ترجمة آلية", "صوت",
           "Arabic NLP", "Arabic LLM", "dialect", "speech recognition",
           "transcription", "localization", "prompt"]


def esc(t):
    """Decode the five HTML entities without naming any literal entity."""
    for name, ch in (("amp", "&"), ("#39", "'"), ("quot", chr(34)),
                     ("lt", "<"), ("gt", ">")):
        t = t.replace("&" + name + ";", ch)
    return t


def cookies_of_cdp():
    from playwright.sync_api import sync_playwright
    p = sync_playwright().start()
    try:
        b = p.chromium.connect_over_cdp(CDP)
        pages = b.contexts[0].pages
        page = next((pg for pg in pages if "reddit.com" in (pg.url or "")), pages[0])
        return "; ".join(f"{c['name']}={c['value']}" for c in page.context.cookies()
                         if "reddit" in c.get("domain", ""))
    finally:
        p.stop()


def get(url, cookie):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Cookie": cookie,
        "Accept": "text/html,application/json,*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read().decode("utf-8", "replace")


def parse_results(html):
    """Parse old.reddit search-result HTML. Link results are
    div.search-result.search-result-link blocks — NOT the div.thing markup the
    /new listing parser uses. Subreddit/comment result types are skipped."""
    out = []
    splitter = r'(?=<div class="[^"]*search-result search-result-link)'
    for block in re.split(splitter, html)[1:]:
        m = re.search(r'data-fullname="t3_(\w+)"', block)
        ti = re.search(r'<a href="([^"]+)" class="search-title[^"]*"[^>]*>(.*?)</a>', block, re.S)
        cm = re.search(r'class="search-comments[^"]*"[^>]*>([\d,]+)\s*comments?', block)
        dt = re.search(r'<time[^>]*datetime="([^"]+)"', block)
        if not (m and ti):
            continue
        href = ti.group(1)
        sub = re.search(r'/r/([^/]+)/comments/', href)
        permalink = href.replace("https://old.reddit.com", "https://www.reddit.com")
        out.append({
            "id": m.group(1),
            "title": esc(re.sub(r"<[^>]+>", "", ti.group(2))).strip(),
            "permalink": permalink,
            "sub": sub.group(1) if sub else "?",
            "comments": int((cm.group(1).replace(",", "") if cm else "0")),
            "score": 0,
            "created": dt.group(1) if dt else None,
        })
    return out


def thread_body(pid, sub, cookie):
    """Read a thread's own text plus top comments; .json is gated for a young
    account, so fall back to old.reddit HTML."""
    try:
        status, body = get(f"https://www.reddit.com/comments/{pid}.json?limit=8", cookie)
        if status == 200:
            j = json.loads(body)
            post = j[0]["data"]["children"][0]["data"]
            comments = []

            def walk(cs, depth=0):
                for c in cs[:6]:
                    d = c.get("data", {})
                    if d.get("body"):
                        comments.append(d["body"][:600])
                    if depth < 1 and isinstance(d.get("replies"), dict):
                        walk(d["replies"]["data"]["children"], depth + 1)

            walk(j[1]["data"]["children"])
            return {"selftext": (post.get("selftext") or "")[:1200], "comments": comments[:4]}
    except Exception:
        pass
    try:
        status, html = get(f"https://old.reddit.com/r/{sub}/comments/{pid}/?limit=50", cookie)
        if status == 200:
            md_blocks = re.findall(r'<div class="md">(.*?)</div>', html, re.S)
            selftext = re.sub(r"<[^>]+>", "", md_blocks[0])[:1200] if md_blocks else ""
            ctexts = [re.sub(r"<[^>]+>", "", b)[:600] for b in md_blocks[1:5]]
            return {"selftext": selftext, "comments": ctexts}
    except Exception:
        pass
    return {"selftext": "", "comments": []}


def main():
    max_age_h, hard_cap = 48, 12
    if "--hours" in sys.argv:
        max_age_h = int(sys.argv[sys.argv.index("--hours") + 1])
    if "--max" in sys.argv:
        hard_cap = int(sys.argv[sys.argv.index("--max") + 1])

    seen = set()
    d = json.load(open(STATE, encoding="utf-8"))
    for c in d.get("comments", []):
        seen.add((c.get("thread") or "").rstrip("/"))

    print("chrome CDP:", end=" ")
    try:
        with urllib.request.urlopen(CDP + "/json/version", timeout=3) as r:
            print("up" if r.status == 200 else "down")
    except Exception as e:
        print("DOWN", e.__class__.__name__)
        sys.exit(2)
    cookie = cookies_of_cdp()
    if not cookie:
        print("no reddit cookies in the CDP context — session not held")
        sys.exit(2)

    cands, queries_ran = [], 0
    for q in QUERIES:
        url = f"https://old.reddit.com/search?q={urllib.parse.quote(q)}&restrict_sr=off&sort=new&t=day"
        try:
            _, html = get(url, cookie)
        except Exception as e:
            print(f"  SEARCH FAILED after {queries_ran} queries: {q}: {e.__class__.__name__}")
            break
        queries_ran += 1
        got = parse_results(html)
        new = [t for t in got if t["permalink"].rstrip("/") not in seen]
        print(f"  '{q}': {len(got)} hits, {len(new)} new")
        cands.extend(new)
        time.sleep(1.2)

    if not cands:
        ran = ", ".join(QUERIES[:queries_ran])
        print(f"SEARCH EMPTY after {queries_ran}/{len(QUERIES)} queries: {ran}")
        sys.exit(3)

    now = time.time()
    uniq = {}
    for c in cands:
        if c["id"] not in uniq:
            uniq[c["id"]] = c
    # Title-keyword gate: ASCII keys on word boundaries (else 'ai' hits 'Dubai'),
    # Arabic keys as substrings. Threads whose title carries a query term are read
    # first — a comments-first sort drags unrelated megathreads into the pass.
    title_keys = QUERIES + ["arabic", "عربي", "العربية", "لهجة", "لهجات", "نموذج",
                            "مودل", "ترجم", "نطق", "اسر", "asr", "tts", "nlp", "llm"]
    fresh = []
    for c in uniq.values():
        try:
            age_h = (now - datetime.fromisoformat(c["created"]).timestamp()) / 3600
        except Exception:
            continue
        if 0 <= age_h <= max_age_h:
            c["age_h"] = round(age_h, 1)
            tl = c["title"].lower()
            c["title_hit"] = any(
                (re.search(r"(?<![a-z0-9])" + re.escape(k.lower()) + r"(?![a-z0-9])", tl)
                 if k.isascii() else k in tl)
                for k in title_keys)
            fresh.append(c)
    fresh.sort(key=lambda x: (not x["title_hit"], -x["comments"]))

    print(f"\n{len(fresh)} candidate threads within {max_age_h}h; reading bodies:")
    out = []
    for c in fresh[:hard_cap]:
        body = thread_body(c["id"], c["sub"], cookie)
        blob = " ".join([c["title"], body["selftext"], " ".join(body["comments"])]).lower()
        c["selftext"] = body["selftext"]
        c["top_comments"] = body["comments"]
        c["on_topic"] = any(k in blob for k in
                            ["لهج", "نجد", "خليج", "عرب", "ذكاء", "نموذج", "مودل",
                             "nlp", "llm", "speech", "voice", "tts", "transcri",
                             "translat", "localiz", "prompt", "dialect", "gulf", "fusha", "msa"])
        out.append(c)
        time.sleep(1.0)
        tag = "TITLE" if c["title_hit"] else ("TOPIC" if c["on_topic"] else "skip ")
        print(f"  [{tag}] r/{c['sub']} {c['age_h']}h {c['comments']}c - {c['title'][:80]}")

    os.makedirs(os.path.join(BASE, "ops", "reports"), exist_ok=True)
    with open(os.path.join(BASE, "ops", "reports", "reddit_search_candidates.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nwrote ops/reports/reddit_search_candidates.json ({len(out)} threads)")


if __name__ == "__main__":
    main()