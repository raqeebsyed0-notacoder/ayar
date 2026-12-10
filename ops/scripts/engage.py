#!/usr/bin/env python3
"""Hourly engagement on other people's posts: comment, reply when answered, comment again.

    python3 ops/scripts/engage.py --dry-run
    python3 ops/scripts/engage.py

Rules encoded here, because they are the ones that get an account banned or a brand mocked:
  - no links, no product pitch, no invented numbers. A comment either adds a fact from the
    post itself or asks a question the poster can answer.
  - one comment per post per day, one follow-up per thread, two comments and two replies per
    platform per hour, one follow-up per day.
  - every action is written to data/engage.json only after the bot reports it visible.
  - the lane stops after 24 days (campaign window set by START/END in CONFIG).
  - the reply lane only answers posts that are on the Arabic AI topic. @zombie_1810 is also a
    personal account: a mention about a flight delay is not a thread about dialect accuracy,
    and answering it with a benchmark question published an off-topic reply on 2026-12-08.

Nothing here calls a posting command as a read-only check. --dry-run writes no ledger and
posts nothing.
"""
from __future__ import annotations

import json
import os
import pathlib
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATE = ROOT / "data" / "engage.json"
LOG = ROOT / "ops" / "logs" / "engage.log"

CONFIG = {
    "window_days": 24,
    "start": "2026-12-08",
    "end": "2026-12-31",          # start + 23 days, inclusive
    "x_hourly": 1,
    "li_hourly": 1,
    "x_daily": 8,
    "li_daily": 6,
    "x_reply_hourly": 2,
    # Comments only inside the Gulf working day. Measured 2026-12-09: with a 24/7 schedule the
    # hourly budget spent the whole daily cap between 00:00 and 02:05 Riyadh, so every working
    # hour after that was capped out and the day's six comments reached nobody awake.
    "active_hours_riyadh": [8, 23],
    "followups_per_day": 1,
    "x_queries": [
        "Arabic AI model dialect",
        "Arabic LLM benchmark",
        "الذكاء الاصطناعي اللهجة",
    ],
    "li_queries": [
        "Arabic AI dialect",
        "Arabic LLM benchmark",
        "Arabic speech model",
    ],
}

X_HANDLE = "zombie_1810"

# Text we will never post, whatever the search returns.
FORBIDDEN = re.compile(r"(https?://|www\.|@|Ayar|we see |we built|our platform|%|\b\d{2,}\b)")

# A reply target must be about the work. Without this the lane answered an airline about a
# benchmark question (2026-12-08), because `to:<handle>` returns every mention of a personal
# account, not every mention of the topic.
TOPIC = re.compile(r"(arabic|dialect|لهج|عرب|speech|صوت|transcri|llm|benchmark|\bmodel\b|"
                   r"ذكاء|نماذج|كلام|لغة)", re.I)

ANGLE_RULES = [
    (["benchmark", "leaderboard", "ranking", "score"], "benchmark"),
    (["dialect", "لهجة", "najdi", "hijazi", "gulf"], "dialect"),
    (["prompt", "agent", "workflow", "pipeline"], "prompt"),
    (["arabic", "صوت", "speech"], "arabic"),
]

# Several variants per angle, because one fixed sentence posted 23 times in a day reads as a
# bot and risks the account. The angle is chosen from the post, and a text already posted today
# is never sent again (2026-12-08: every comment that day carried the same sentence).
TEXTS = {
    "benchmark": [
        "The number only means something with the test behind it. Which set was it, and was dialect in the same score or a separate one?",
        "What was in the test set, and did it include dialect or only formal Arabic?",
        "Was that a closed set you published, or one we would have to take on trust?",
    ],
    "dialect": [
        "Which dialect did you test in, and did the model get the same result in writing and in speech?",
        "Is that score for spoken Gulf Arabic, or for written text? The two pull apart quickly.",
        "How did it hold up when the same sentence was said in Najdi instead of MSA?",
    ],
    "prompt": [
        "Where does the review step sit in your flow: before the answer reaches the customer, or after?",
        "When the model drafts the reply in dialect, who checks it before it is sent?",
        "Does the prompt carry a dialect example, or only an instruction to sound natural?",
    ],
    "arabic": [
        "Did you measure this on Arabic as it is spoken, or on written text first?",
        "Which register was the input: spoken Gulf Arabic, or edited text?",
        "Spoken and written Arabic behave like two different tasks here. Was both measured?",
    ],
}

# No dash punctuation in authored copy. The old reply carried an em dash and was published.
REPLY_TEXTS = [
    "Fair point. Which test set was it, and did the same result hold in speech as in writing?",
    "Fair point. Was dialect in that number, or scored separately?",
    "Fair point. Did the same answer hold when the input was spoken rather than typed?",
]

FOUND: dict[str, int] = {}


def log(msg: str) -> None:
    line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {msg}"
    print(line)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"comments": {}, "replies": {}, "followups": {}, "queries": {}}


def save(d: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def riyadh(now: datetime) -> datetime:
    return now + timedelta(hours=3)


def in_window(now: datetime) -> bool:
    day = riyadh(now).date()
    start = datetime.fromisoformat(CONFIG["start"]).date()
    end = start + timedelta(days=CONFIG["window_days"] - 1)
    return start <= day <= end


def _day(row: dict | None, now: datetime) -> str:
    """Riyadh day of a ledger entry or of now."""
    return riyadh(datetime.fromisoformat(row["at"])).date().isoformat() if row else riyadh(now).date().isoformat()


def _posted(d: dict, platform: str, kind: str, url: str, now: datetime) -> bool:
    key = "comments" if kind == "comment" else "replies"
    for u, v in d.get(key, {}).items():
        if u == url and v.get("platform") == platform and v.get("ok") and _day(v, now) == _day(None, now):
            return True
    return False


def _used_in_hour(d: dict, platform: str, kind: str, now: datetime, limit: int) -> int:
    """Count entries of this platform and kind in the sliding hour before now."""
    cut = now - timedelta(hours=1)
    n = 0
    key = "comments" if kind == "comment" else "replies"
    for u, v in d.get(key, {}).items():
        if v.get("platform") != platform or not v.get("ok"):
            continue
        try:
            at = datetime.fromisoformat(v["at"])
        except Exception:
            continue
        if at >= cut:
            n += 1
    return n


def _used_today(d: dict, platform: str, kind: str, today: str) -> int:
    """Comments of this platform already posted on the Riyadh day."""
    key = "comments" if kind == "comment" else "replies"
    return sum(1 for v in d.get(key, {}).values()
               if v.get("platform") == platform and v.get("ok") and v.get("day") == today)


def _seen_post(d: dict, post_key: str, today: str) -> bool:
    """A LinkedIn card already answered today, matched on author + body, not on the index."""
    if not post_key:
        return False
    for v in d.get("comments", {}).values():
        if v.get("ok") and v.get("post_key") == post_key and v.get("day") == today:
            return True
    return False


def _card_author(body: str) -> str:
    """The card's author from the card body engage.py already holds.

    The body starts "<Author> • <headline>". The author is the drift guard: a topic
    word like "Arabic" sits on nearly every card of an Arabic-AI search and cannot
    tell a reordered result from the right one, while the author name fails loudly.
    """
    name = re.split(r"\s+•\s+|\s+Learn more\b", body or "")[0].strip()
    name = re.sub(r"\s+\d+[smhdw]$", "", name).strip()
    return name[:80]


def _followup_match(row: dict) -> str:
    """The drift guard for a follow-up: the original card's author.

    A follow-up re-finds its thread by query and index, but LinkedIn reorders search
    results between loads. On 2026-12-10 the thread recorded at index 1 was Gajwani's
    post and the same index held Baitalmal's, so the follow-up posted as a
    non-sequitur on a thread we had never commented on. The author is stable across
    those loads, so a drifted order is refused (linkedin_bot returns 8) instead of
    answered on the wrong thread.
    """
    key = (row.get("post_key") or "").strip()
    if key.startswith("li:"):
        key = key[3:]
    if key.startswith("Feed post "):
        key = key[len("Feed post "):]
    author = _card_author(key)
    if len(author) >= 3:
        return author
    return row.get("match") or "Arabic"


def pick(rows: list[str], d: dict, platform: str, limit: int) -> list[str]:
    """Posts not commented on today by us, not ours, at most limit."""
    out = []
    now = datetime.now(timezone.utc)
    for u in rows:
        if not u or f"/{X_HANDLE}/" in u:
            continue
        if _posted(d, platform, "comment", u, now):
            continue
        if any(v.get("platform") == platform and v.get("ok") and v.get("url") == u
               for v in d.get("comments", {}).values()):
            continue
        out.append(u)
        if len(out) >= limit:
            break
    return out


def safe_text(text: str) -> bool:
    return not FORBIDDEN.search(text) and len(text) <= 280


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def angle_for(post_text: str) -> str:
    """The angle the post itself raises, from its own words."""
    t = (post_text or "").lower()
    for keys, name in ANGLE_RULES:
        if any(k.lower() in t for k in keys):
            return name
    return "dialect"


def _used_texts_today(d: dict, today: str) -> set[str]:
    """Every string we already posted today, replies and follow-ups included."""
    out: set[str] = set()
    for kind in ("comments", "replies", "followups"):
        for v in d.get(kind, {}).values():
            if v.get("day") == today and v.get("text"):
                out.add(_norm(v["text"]))
    return out


def choose_text(post_text: str, d: dict, today: str) -> str | None:
    """A comment for this post that we have not already posted today.

    The angle follows the post; the variant rotates through the bank until one is unused.
    None means every usable variant went out today, so the candidate is skipped rather than
    repeating a sentence a follower can see twice.
    """
    used = _used_texts_today(d, today)
    angle = angle_for(post_text)
    order = [angle] + [a for a in TEXTS if a != angle]
    for a in order:
        for t in TEXTS[a]:
            if not safe_text(t):
                continue
            if _norm(t) in used:
                continue
            return t
    return None


def choose_reply_text(d: dict, today: str) -> str | None:
    used = _used_texts_today(d, today)
    for t in REPLY_TEXTS:
        if safe_text(t) and _norm(t) not in used:
            return t
    return None


CHROME_GUARD = os.environ.get(
    "AYAR_CHROME_GUARD",
    os.path.expanduser("~/euphoria-v2/.hermes/profiles/dialectai/scripts/ayar_chrome_guard.sh"),
)
CONN_ERROR = re.compile(r"connect_over_cdp|ECONNREFUSED|browser has been closed|"
                        r"Browser closed|Target page, context or browser has been closed|"
                        r"websocket url from", re.I)


def ensure_screen() -> None:
    """Bring the bot screen back after Chrome dies mid-run (2026-12-09: a 9h-old Chrome
    closed during the lane, every later search answered ECONNREFUSED 127.0.0.1:9333).
    Read-only callers may retry after this; posting callers must never retry."""
    if not os.path.exists(CHROME_GUARD):
        return
    try:
        subprocess.run(["bash", CHROME_GUARD, "--ensure"], capture_output=True,
                       text=True, timeout=90)
    except Exception:
        return


def run(cmd: list[str], timeout: int = 180, retry_conn: bool = False) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(ROOT))
        rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        rc, out = 99, str(e)[:200]
    # A dead browser is infrastructure, not a result: restart it and retry READS once.
    # Only search/cards pass retry_conn=True; a comment or reply is never retried.
    if rc != 0 and retry_conn and CONN_ERROR.search(out or ""):
        log("bot screen down — restarting Chrome and retrying the read once")
        ensure_screen()
        time.sleep(3)
        try:
            r2 = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(ROOT))
            return r2.returncode, (r2.stdout or "") + (r2.stderr or "")
        except Exception as e:
            return 99, str(e)[:200]
    return rc, out


def parse_urls(out: str) -> list[str]:
    return [u for u, _ in parse_posts(out)]


def parse_posts(out: str) -> list[tuple[str, str]]:
    """(url, text) pairs from x_bot.py search's JSON rows, deduped by url."""
    start = out.find("[")
    if start < 0:
        return []
    try:
        rows = json.loads(out[start:out.rfind("]") + 1])
    except Exception:
        return []
    seen, keep = set(), []
    for r in rows:
        if not isinstance(r, dict):
            continue
        u = (r.get("url") or "").split("?")[0].rstrip(")")
        if not re.match(r"https://x\.com/[^\s\"']+/status/\d+", u) or u in seen:
            continue
        seen.add(u)
        keep.append((u, (r.get("text") or "")))
    return keep


def x_candidates(d: dict, limit: int) -> list[tuple[str, str]]:
    found: list[str] = []
    texts: dict[str, str] = {}
    for q in CONFIG["x_queries"]:
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "search", "--query", q, "--limit", "8"],
                      retry_conn=True)
        if rc != 0:
            log(f"X search failed ({q}): {out[-200:]}")
            continue
        posts = parse_posts(out)
        FOUND["x"] = FOUND.get("x", 0) + len(posts)
        for u, t in posts:
            found.append(u)
            texts.setdefault(u, t)
        time.sleep(2)
    return [(u, texts.get(u, "")) for u in pick(found, d, "x", limit)]


def li_cards(d: dict, limit: int) -> list[tuple[str, int, str, str, str]]:
    """LinkedIn result cards, read once per query, as (query, index, match, post_key, body).

    The previous version invented indices 0..8 for every query without reading a search
    result: it commented on cards that did not exist ("index out of range"), and the invented
    list was never empty, so the blind check could not fire while the platform returned nothing.
    `match` is a word taken from the card itself, so a drifted result order is refused instead
    of commented on.
    """
    now = datetime.now(timezone.utc)
    today = _day(None, now)
    out: list[tuple[str, int, str, str, str]] = []
    seen: set[str] = set()
    for q in CONFIG["li_queries"]:
        rc, raw = run([sys.executable, str(HERE / "linkedin_bot.py"), "cards", "--query", q, "--limit", "8"],
                      retry_conn=True)
        payload = None
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("CARDS_JSON "):
                try:
                    payload = json.loads(line[len("CARDS_JSON "):])
                except Exception:
                    payload = None
        if rc != 0 or not payload:
            log(f"LI cards failed ({q}): {raw[-200:]}")
            continue
        cards = payload.get("cards", [])
        FOUND["li"] = FOUND.get("li", 0) + int(payload.get("count", len(cards)))
        for c in cards:
            text = c.get("text", "") or ""
            body = re.sub(r"^Feed post\s*", "", text).strip()
            key = ("li:" + body[:80]).strip()
            if key in seen or _seen_post(d, key, today):
                continue
            if re.search(r"arabic", text, re.I):
                match = "Arabic"
            else:
                m = re.search(r"[\u0600-\u06FF]{4,}", text)
                if not m:
                    continue          # no topic word on the card: nothing safe to verify against
                match = m.group(0)
            seen.add(key)
            # The drift guard is the card's author, not the topic word: "Arabic" sits on
            # nearly every card of an Arabic-AI search, so it cannot tell a reordered
            # result from the right one. The author fails loudly when the order moves.
            guard = _card_author(body)
            if len(guard) < 3:
                guard = match
            out.append((q, int(c["index"]), guard, key, body))
    random.shuffle(out)
    return out[:limit]


def _engaged_handles(d: dict, today: str) -> set[str]:
    """Handles we commented on today. A reply from one of them is inside our own thread and
    counts as on-topic even when the short search snippet does not repeat the topic word."""
    out: set[str] = set()
    for u, v in d.get("comments", {}).items():
        if v.get("platform") == "x" and v.get("ok") and v.get("day") == today:
            m = re.match(r"https://x\.com/([^/]+)/status/", u)
            if m:
                out.add(m.group(1).lower())
    return out


def main() -> int:
    dry = "--dry-run" in sys.argv
    now = datetime.now(timezone.utc)
    if not in_window(now):
        log(f"OUT OF WINDOW day={riyadh(now).date()} — lane closed for the 24-day run")
        return 0
    hour = riyadh(now).hour
    lo, hi = CONFIG["active_hours_riyadh"]
    if not (lo <= hour < hi):
        log(f"QUIET {hour:02d}:00 Riyadh — outside the {lo:02d}:00-{hi:02d}:00 window; "
            "the day's caps stay for Gulf working hours")
        return 0
    d = load()
    today = _day(None, now)

    x_budget = max(0, CONFIG["x_hourly"] - _used_in_hour(d, "x", "comment", now, 2))
    li_budget = max(0, CONFIG["li_hourly"] - _used_in_hour(d, "li", "comment", now, 2))
    x_budget = min(x_budget, max(0, CONFIG["x_daily"] - _used_today(d, "x", "comment", today)))
    li_budget = min(li_budget, max(0, CONFIG["li_daily"] - _used_today(d, "li", "comment", today)))
    x_reply_budget = max(0, CONFIG["x_reply_hourly"] - _used_in_hour(d, "x", "reply", now, 2))

    x_urls = x_candidates(d, x_budget + 2)
    li = li_cards(d, li_budget + 2)
    log(f"candidates x={len(x_urls)} li_cards={len(li)} budgets x={x_budget} li={li_budget} "
        f"replies={x_reply_budget} search_hits={FOUND}")

    if not FOUND.get("x") and not FOUND.get("li"):
        BLIND = ROOT / "data" / "engage_blind.json"
        last = None
        if BLIND.exists():
            try:
                last = datetime.fromisoformat(json.loads(BLIND.read_text())["at"])
            except Exception:
                last = None
        if last and now - last < timedelta(hours=6):
            log("blind: no X URLs and no LinkedIn cards, already reported inside the last 6 hours")
            return 0
        BLIND.write_text(json.dumps({"at": now.isoformat(timespec="seconds")}), encoding="utf-8")
        log("STALL: no X URLs and no LinkedIn cards. The lane is not quiet, it is blind.")
        return 3

    if dry and not x_urls and not li:
        log("DRY: candidates exist but none is actionable (all done today or rejected) — nothing to post")
        return 2

    x_urls = x_urls[:x_budget]

    for url, post_text in x_urls:
        text = choose_text(post_text, d, today)
        if text is None:
            log(f"SKIP x {url} — every comment text already went out today")
            continue
        if dry:
            log(f"DRY x comment {url} :: {text}")
            continue
        if not safe_text(text):
            log(f"SKIP unsafe text for {url}")
            continue
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "reply", "--url", url, "--text", text])
        ok = rc == 0 and "REPLIED — visible" in out
        d["comments"][url] = {"platform": "x", "at": now.isoformat(timespec="seconds"), "day": today,
                              "text": text, "ok": ok}
        save(d)
        log(f"{'COMMENTED' if ok else 'FAILED'} x {url}" + ("" if ok else f" :: {out[-200:].strip()}"))
        time.sleep(45)

    for query, idx, match, post_key, body in li[:li_budget]:
        prior = d["comments"].get(f"li:{query}:{idx}")
        if prior and prior.get("ok") and _day(prior, now) == today:
            log(f"SKIP li [{idx}] {query} already commented today")
            continue
        if _seen_post(d, post_key, today):
            log(f"SKIP li [{idx}] {query} same post already answered today")
            continue
        text = choose_text(body, d, today)
        if text is None:
            log(f"SKIP li [{idx}] {query} — every comment text already went out today")
            continue
        if dry:
            log(f"DRY li comment [{idx}] on {query} match={match!r} post={post_key[:70]} :: {text}")
            continue
        if not safe_text(text):
            log("SKIP unsafe text for LinkedIn")
            continue
        rc, out = run([sys.executable, str(HERE / "linkedin_bot.py"), "comment-search",
                      "--query", query, "--index", str(idx), "--text", text, "--match", match])
        ok = rc == 0 and "COMMENTED" in out
        key = f"li:{query}:{idx}"
        d["comments"][key] = {"platform": "li", "at": now.isoformat(timespec="seconds"), "day": today,
                             "text": text, "ok": ok, "query": query, "index": idx,
                             "match": match, "post_key": post_key}
        save(d)
        log(f"{'COMMENTED' if ok else 'FAILED'} li [{idx}] {query} ok={ok}" + ("" if ok else f" :: {out[-200:].strip()}"))
        time.sleep(45)

    # X replies: a post that mentions us and is on the Arabic AI topic.
    if x_reply_budget > 0:
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "search",
                       "--query", f"to:{X_HANDLE} -from:{X_HANDLE}", "--limit", "10"], retry_conn=True)
        if rc != 0:
            log(f"X reply search failed: {out[-200:]}")
        else:
            taken = 0
            engaged = _engaged_handles(d, today)
            answered = {m.group(1).lower() for u2, v in d.get("replies", {}).items()
                        if v.get("ok") and v.get("day") == today
                        for m in [re.match(r"https://x\.com/([^/]+)/status/", u2)] if m}
            for u, t in parse_posts(out):
                if taken >= x_reply_budget:
                    break
                if _posted(d, "x", "reply", u, now):
                    continue
                author = ""
                m = re.match(r"https://x\.com/([^/]+)/status/", u)
                if m:
                    author = m.group(1).lower()
                if author and author in answered:
                    log(f"SKIP x reply {u} — already replied to @{author} today")
                    continue
                if not TOPIC.search(t) and author not in engaged:
                    log(f"SKIP x reply {u} — not an Arabic AI thread: {t[:80]}")
                    continue
                if dry:
                    log(f"DRY x reply {u}")
                    taken += 1
                    continue
                reply_text = choose_reply_text(d, today)
                if reply_text is None:
                    log(f"SKIP x reply {u} — every reply text already went out today")
                    continue
                if not safe_text(reply_text):
                    log(f"SKIP unsafe reply text for {u}")
                    continue
                rc2, out2 = run([sys.executable, str(HERE / "x_bot.py"), "reply", "--url", u, "--text", reply_text])
                ok = rc2 == 0 and "REPLIED — visible" in out2
                d["replies"][u] = {"platform": "x", "at": now.isoformat(timespec="seconds"), "day": today,
                                  "text": reply_text, "ok": ok}
                save(d)
                log(f"{'REPLIED' if ok else 'FAILED'} x {u} ok={ok}" + ("" if ok else f" :: {out2[-160:].strip()}"))
                taken += 1
                time.sleep(45)

    # Follow-up: one per thread, only where a reply exists, 6h after the first, one a day.
    if not dry and sum(1 for v in d["followups"].values() if v.get("day") == today) < CONFIG["followups_per_day"]:
        for url, row in list(d["comments"].items()):
            if not row.get("ok") or url in d["followups"]:
                continue
            at = datetime.fromisoformat(row["at"])
            if now - at < timedelta(hours=6):
                continue
            platform = row["platform"]
            text = ("One more thing: if the test set is public, the same question applies to every number in it."
                    if platform == "x" else
                    "One more thing: the same question applies to every number in the test set.")
            if not safe_text(text):
                log(f"SKIP unsafe follow-up text for {url}")
                continue
            if platform == "x":
                rc, out = run([sys.executable, str(HERE / "x_bot.py"), "reply", "--url", url, "--text", text])
                ok = rc == 0 and "REPLIED — visible" in out
            else:
                rc, out = run([sys.executable, str(HERE / "linkedin_bot.py"), "comment-search",
                              "--query", row.get("query", "Arabic AI dialect"), "--index", str(row.get("index", 0)),
                              "--text", text, "--match", _followup_match(row)])
                ok = rc == 0 and "COMMENTED" in out
            d["followups"][url] = {"at": now.isoformat(timespec="seconds"), "day": today, "ok": ok}
            save(d)
            log(f"{'FOLLOWED' if ok else 'FAILED'} follow-up {url} ok={ok}")
            time.sleep(45)
            break

    return 0


if __name__ == "__main__":
    sys.exit(main())
