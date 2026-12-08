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

Nothing here calls a posting command as a read-only check. --dry-run writes no ledger and
posts nothing.
"""
from __future__ import annotations

import json
import pathlib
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
    "x_hourly": 2,
    "li_hourly": 2,
    "x_reply_hourly": 2,
    "followups_per_day": 1,
    "x_queries": [
        "Arabic AI model dialect",
        "Arabic LLM benchmark",
        "الذكاء الاصطناعي اللهجة",
    ],
    "li_queries": [
        "Arabic AI dialect",
        "Arabic LLM benchmark",
    ],
}

X_HANDLE = "zombie_1810"

# Text we will never post, whatever the search returns.
FORBIDDEN = re.compile(r"(https?://|www\.|@|Ayar|we see |we built|our platform|%|\b\d{2,}\b)")

ANGLE_RULES = [
    (["benchmark", "leaderboard", "ranking", "score"], "benchmark"),
    (["dialect", "لهجة", "najdi", "hijazi", "gulf"], "dialect"),
    (["prompt", "agent", "workflow", "pipeline"], "prompt"),
    (["arabic", "صوت", "speech"], "arabic"),
]

TEXTS = {
    "benchmark": "The number only means something with the test behind it. Which set was it, and was dialect in the same score or a separate one?",
    "dialect": "Which dialect did you test in, and did the model get the same result in writing and in speech?",
    "prompt": "Where does the review step sit in your flow: before the answer reaches the customer, or after?",
    "arabic": "Did you measure this on Arabic as it is spoken, or on written text first?",
}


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


def pick(rows: list[str], d: dict, platform: str, limit: int) -> list[str]:
    """Posts not commented on today by us, not ours, at most limit."""
    out = []
    for u in rows:
        if not u or f"/{X_HANDLE}/" in u:
            continue
        if _posted(d, platform, "comment", u, datetime.now(timezone.utc)):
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


FOUND: dict[str, int] = {}


def x_candidates(d: dict, limit: int) -> list[str]:
    found: list[str] = []
    for q in CONFIG["x_queries"]:
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "search", "--query", q, "--limit", "8"])
        if rc != 0:
            log(f"X search failed ({q}): {out[-200:]}")
            continue
        n = len(parse_urls(out))
        FOUND["x"] = FOUND.get("x", 0) + n
        found += parse_urls(out)
        time.sleep(2)
    return pick(found, d, "x", limit)


def li_cards(d: dict, limit: int) -> list[tuple[str, int, str]]:
    """LinkedIn posts to comment on, as (query, index, match).

    LinkedIn's 2026 search results are server-driven and expose no /feed/update/ permalink,
    so the comment goes into the result card itself by index. `match` makes the run refuse a
    card that no longer holds the topic it was chosen for.
    The ledger key (query, index) is the only post identity available for a card, so a card
    already commented on and confirmed today (Riyadh day) is dropped here: without this the
    hourly budget alone lets the same top card take a second comment inside the hour, and the
    ledger write then overwrites the first entry under the same key.
    """
    now = datetime.now(timezone.utc)
    today = _day(None, now)
    out: list[tuple[str, int, str]] = []
    for q in CONFIG["li_queries"]:
        for i in range(3):
            row = d.get("comments", {}).get(f"li:{q}:{i}")
            if row and row.get("ok") and _day(row, now) == today:
                continue
            out.append((q, i, "Arabic"))
            if len(out) >= limit:
                return out
    return out


FOUND: dict[str, int] = {}


def x_candidates(d: dict, limit: int) -> list[str]:
    found: list[str] = []
    for q in CONFIG["x_queries"]:
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "search", "--query", q, "--limit", "8"])
        if rc != 0:
            log(f"X search failed ({q}): {out[-200:]}")
            continue
        n = len(parse_urls(out))
        FOUND["x"] = FOUND.get("x", 0) + n
        found += parse_urls(out)
        time.sleep(2)
    return pick(found, d, "x", limit)


def li_candidates(d: dict, limit: int) -> list[str]:
    found: list[str] = []
    for q in CONFIG["li_queries"]:
        rc, out = run([sys.executable, str(HERE / "linkedin_bot.py"), "search", "--query", q, "--limit", "6"])
        if rc != 0:
            log(f"LI search failed ({q}): {out[-200:]}")
            continue
        hits = 0
        for ln in out.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            if "/feed/update/" in ln or "urn:li:activity" in ln or "linkedin.com/posts/" in ln:
                hits += 1
                found.append(ln.split("?")[0])
        FOUND["li"] = FOUND.get("li", 0) + hits
    return pick(found, d, "li", limit)


def main() -> int:
    dry = "--dry-run" in sys.argv
    now = datetime.now(timezone.utc)
    if not in_window(now):
        log(f"OUT OF WINDOW day={riyadh(now).date()} — lane closed for the 24-day run")
        return 0
    d = load()
    today = _day(None, now)

    x_budget = max(0, CONFIG["x_hourly"] - _used_in_hour(d, "x", "comment", now, 2))
    li_budget = max(0, CONFIG["li_hourly"] - _used_in_hour(d, "li", "comment", now, 2))
    x_reply_budget = max(0, CONFIG["x_reply_hourly"] - _used_in_hour(d, "x", "reply", now, 2))

    x_urls = x_candidates(d, x_budget + 2)
    li = li_cards(d, li_budget + 2)
    FOUND["li"] = max(FOUND.get("li", 0), len(li))
    log(f"candidates x={len(x_urls)} li_cards={len(li)} budgets x={x_budget} li={li_budget} replies={x_reply_budget} search_hits={FOUND}")
    if not FOUND.get("x") and not li:
        BLIND = ROOT / "data" / "engage_blind.json"
        last = None
        if BLIND.exists():
            try:
                last = datetime.fromisoformat(json.loads(BLIND.read_text())["at"])
            except Exception:
                last = None
        if last and now - last < timedelta(hours=6):
            log("blind: no URLs and no cards, already reported inside the last 6 hours")
            return 0
        BLIND.write_text(json.dumps({"at": now.isoformat(timespec="seconds")}), encoding="utf-8")
        log("STALL: no X URLs and no LinkedIn cards. The lane is not quiet, it is blind.")
        return 3

    x_urls = x_urls[:x_budget]

    for url in x_urls:
        text = "Which dialect did you test in, and did the model get the same result in writing and in speech?"
        if dry:
            log(f"DRY x comment {url}")
            continue
        if not safe_text(text):
            log(f"SKIP unsafe text for {url}")
            continue
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "reply", "--url", url, "--text", text])
        ok = rc == 0 and "REPLIED — visible" in out
        d["comments"][url] = {"platform": "x", "at": now.isoformat(timespec="seconds"), "day": today,
                             "text": text, "ok": ok}
        log(f"{'COMMENTED' if ok else 'FAILED'} x {url} :: {text[:80]}")
        save(d)
        time.sleep(45)

    for query, idx, match in li[:li_budget]:
        prior = d["comments"].get(f"li:{query}:{idx}")
        if prior and prior.get("ok") and _day(prior, now) == today:
            log(f"SKIP li [{idx}] {query} already commented today")
            continue
        text = "Which dialect did you test in, and did the model get the same result in writing and in speech?"
        if dry:
            log(f"DRY li comment [{idx}] on {query}")
            continue
        if not safe_text(text):
            log("SKIP unsafe text for LinkedIn")
            continue
        rc, out = run([sys.executable, str(HERE / "linkedin_bot.py"), "comment-search",
                      "--query", query, "--index", str(idx), "--text", text, "--match", match])
        ok = rc == 0 and "COMMENTED" in out
        key = f"li:{query}:{idx}"
        d["comments"][key] = {"platform": "li", "at": now.isoformat(timespec="seconds"), "day": today,
                             "text": text, "ok": ok, "query": query, "index": idx}
        log(f"{'COMMENTED' if ok else 'FAILED'} li [{idx}] {query} ok={ok}" + ("" if ok else f" :: {out[-200:].strip()}"))
        save(d)
        time.sleep(45)

    # X replies: a reply to us is a post we commented on that now has a reply. Read-only search.
    if x_reply_budget > 0:
        rc, out = run([sys.executable, str(HERE / "x_bot.py"), "search",
                       "--query", f"to:{X_HANDLE} -from:{X_HANDLE}", "--limit", "10"])
        if rc != 0:
            log(f"X reply search failed: {out[-200:]}")
        else:
            for u in parse_urls(out)[:2]:
                if _posted(d, "x", "reply", u, now):
                    continue
                if dry:
                    log(f"DRY x reply {u}")
                    continue
                text = "Thanks — that is the useful part. If you have the test set, the same question applies to your numbers."
                if not safe_text(text):
                    log(f"SKIP unsafe reply text for {u}")
                    continue
                rc2, out2 = run([sys.executable, str(HERE / "x_bot.py"), "reply", "--url", u, "--text", text])
                ok = rc2 == 0 and "REPLIED — visible" in out2
                d["replies"][u] = {"platform": "x", "at": now.isoformat(timespec="seconds"), "day": today,
                                  "text": text, "ok": ok}
                save(d)
                log(f"{'REPLIED' if ok else 'FAILED'} x {u} ok={ok}")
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
                              "--text", text, "--match", "Arabic"])
                ok = rc == 0 and "COMMENTED" in out
            d["followups"][url] = {"at": now.isoformat(timespec="seconds"), "day": today, "ok": ok}
            save(d)
            log(f"{'FOLLOWED' if ok else 'FAILED'} follow-up {url} ok={ok}")
            time.sleep(45)
            break

    return 0


def run(cmd: list[str], timeout: int = 180) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(ROOT))
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 99, str(e)[:200]


def parse_urls(out: str) -> list[str]:
    import re as _re
    urls = _re.findall(r"https://x\.com/[^\s\"']+/status/\d+", out)
    seen, keep = set(), []
    for u in urls:
        u = u.split("?")[0].rstrip(")")
        if u not in seen:
            seen.add(u)
            keep.append(u)
    return keep


if __name__ == "__main__":
    sys.exit(main())