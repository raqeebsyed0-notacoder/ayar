#!/usr/bin/env python3
"""Turn one published X post into a LinkedIn-native draft.

Why this exists: the 3-day audit of 2026-12-04 read LinkedIn at 1 post against a
target of 7 while X published 8 in the same window. The cause is not copy, it is
cadence ownership: X is fed by a pre-built scheduled queue, and every LinkedIn
post waits on the single approval-gated daily job. The tactic applied here is the
operator one Kevin Indig describes for his own newsletter (one asset, several
platform-native posts, distribution as a repeatable step, not an afterthought):

    https://www.linkedin.com/posts/kevinindig_going-broad-with-your-content-strategy-does-activity-7490447716708155392-d2w_
    https://vibevo.io/blog/repurpozing-i-unikalizatsiya-en/content-repurposing-how-kevin-indig-turns-one-newsletter-into-a-week-of-posts/

What this script does NOT do: publish. It writes a draft, prints the exact
approve and publish commands, and stops. Approval is per exact copy (Founder
ruling 2026-12-03) and no script gets to skip it.

Shape of the LinkedIn variant, per the platform:
  - first line is the hook on its own, because LinkedIn truncates the feed view;
  - the rest is split into short paragraphs, two sentences at most;
  - the URL sits on its own line at the end (LinkedIn keeps the link in the body);
  - the channel hashtag set is appended through ops/scripts/hashtags.py.

No claim is added, no number is invented: the transform only restructures text
the X post already carried.

Usage:
  python3 ops/scripts/linkedin_repurpose.py --list
  python3 ops/scripts/linkedin_repurpose.py --pick latest --topic dialect
  python3 ops/scripts/linkedin_repurpose.py --pick 3 --topic voice --dry-run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ops" / "scripts"))
sys.path.insert(0, str(ROOT / "ops"))

LEDGER = ROOT / "data" / "linkedin_repurposed.json"
STATE = ROOT / "ops" / "state"
SITE = "https://ayar-orpin.vercel.app"

# A post carrying the retired brand name must not be carried forward: the site
# has been Ayar since the rename, and a recycled post would republish the dead
# name on a second platform as if it were current.
RETIRED = ("marqab",)

# The seat's own identity line, used only to fill a thin body. No numbers, no
# dates, nothing that can go stale or unsupported: it is the same sentence the
# bench is described by everywhere else.
BOILERPLATE = (
    "Ayar is an independent test bench: AI tools tested on the Arabic Saudis and Gulf "
    "customers actually speak, Najdi, Hijazi, Khaliji, Arabizi and code-switching, "
    "with a date and a source on every figure."
)
MIN_WORDS = 80

URL_RE = re.compile(r"https?://\S+")
SENT_RE = re.compile(r"(?<=[.!?])\s+")


def norm(s: str) -> str:
    return " ".join(s.split()).strip()


def key_of(s: str) -> str:
    """Stable dedupe key: normalised, percent runs collapsed (the local log has
    written `60%%` where the post said `60%`), first 60 chars."""
    return re.sub(r"%+", "%", norm(s)).lower()[:60]


def load_ledger() -> dict:
    if LEDGER.exists():
        return json.loads(LEDGER.read_text())
    return {"done": []}


def save_ledger(d: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def candidates() -> list[dict]:
    """Published X posts from the live Postiz queue plus the local log.

    Postiz is the live publication surface and the local data/x.json is the
    log of record; either can lag the other, so both are read and deduped on a
    normalised prefix.
    """
    rows: list[dict] = []
    try:
        from postiz_publish import all_posts  # noqa: PLC0415

        for r in all_posts():
            ident = (r.get("integration") or {}).get("providerIdentifier")
            if ident != "x" or r.get("state") != "PUBLISHED":
                continue
            text = (r.get("content") or "").strip()
            if text:
                rows.append({"at": str(r.get("publishDate") or ""), "text": text, "src": "postiz"})
    except Exception as exc:  # live read is best effort; the local log still works
        print(f"NOTE: postiz read failed ({exc}); using data/x.json only", file=sys.stderr)

    local = ROOT / "data" / "x.json"
    if local.exists():
        for p in json.loads(local.read_text()).get("posts", []):
            if p.get("text"):
                rows.append({"at": p.get("at", ""), "text": p["text"], "src": "x.json"})

    seen, out = set(), []
    for r in sorted(rows, key=lambda x: x["at"], reverse=True):
        k = key_of(r["text"])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


def slug(text: str) -> str:
    return hashlib.sha256(key_of(text).encode()).hexdigest()[:16]


def repurpose(text: str) -> str:
    """Restructure one X post into the LinkedIn shape. Text only, no new claims."""
    body = norm(text)
    urls = URL_RE.findall(body)
    body = URL_RE.sub("", body).strip()
    low = body.lower()
    for dead in RETIRED:
        if dead in low:
            raise SystemExit(
                "REFUSED: source post carries the retired brand name "
                f"'{dead}'. The site is Ayar; rewording it is a copy decision, not a transform."
            )

    sentences = [s.strip() for s in SENT_RE.split(body) if s.strip()]
    if not sentences:
        raise SystemExit("REFUSED: source post has no text to repurpose")

    hook = sentences[0]
    if len(hook) > 200:  # LinkedIn truncates the feed view near 200 chars
        cut = hook.rfind(",", 0, 200)
        hook = hook[: cut + 1].rstrip() if cut > 80 else hook[:200].rsplit(" ", 1)[0] + "."

    rest = sentences[1:]
    paras: list[str] = []
    for i in range(0, len(rest), 2):
        paras.append(" ".join(rest[i : i + 2]))

    parts = [hook, ""]
    for p in paras:
        parts += [p, ""]
    if len(body.split()) < MIN_WORDS:
        parts += [BOILERPLATE, ""]
    parts.append(urls[-1] if urls else SITE)
    return "\n".join(parts).strip()


def with_tags(text: str, topic: str) -> tuple[str, str]:
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = STATE / ".li_tags_in.txt"
    tmp.write_text(text + "\n")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "ops" / "scripts" / "hashtags.py"),
         "--text-file", str(tmp), "--platform", "linkedin", "--topic", topic, "--print"],
        capture_output=True, text=True, timeout=60,
    )
    tmp.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise SystemExit(f"REFUSED: hashtag step failed: {proc.stdout.strip()} {proc.stderr.strip()}")
    return proc.stdout.strip(), proc.stderr.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--pick", default="latest", help="'latest' or a 1-based index from --list")
    ap.add_argument("--topic", default="dialect")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cands = candidates()
    done = {r.get("x") for r in load_ledger().get("done", [])}

    if a.list:
        print(f"{len(cands)} published X posts readable; {len(done)} already repurposed\n")
        for i, c in enumerate(cands, 1):
            mark = "done" if slug(c["text"]) in done else "    "
            print(f"{i:2d} {mark} {c['at'][:16]} [{c['src']}] {norm(c['text'])[:88]}")
        return 0

    pool = [c for c in cands if slug(c["text"]) not in done]
    if not pool:
        print("NOTHING TO REPURPOSE: every published X post already has a LinkedIn draft")
        return 0

    if a.pick == "latest":
        src = pool[0]
    else:
        try:
            src = cands[int(a.pick) - 1]
        except (ValueError, IndexError):
            raise SystemExit(f"--pick must be 'latest' or 1..{len(cands)}")

    text = repurpose(src["text"])
    tagged, warn = with_tags(text, a.topic)
    key = slug(src["text"])
    day = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    out = STATE / f"linkedin_draft_{day}.txt"

    print(tagged)
    print(f"\n--- {len(tagged)} chars, {len(tagged.split())} words, topic {a.topic}, "
          f"source {src['at'][:16]} ({src['src']})")
    if warn.strip():
        print(f"note: {warn.strip()}")

    if a.dry_run:
        print("\nDRY RUN: nothing written")
        return 0

    out.write_text(tagged + "\n")
    led = load_ledger()
    led.setdefault("done", []).append(
        {"x": key, "source_at": src["at"], "draft": str(out.relative_to(ROOT)),
         "chars": len(tagged), "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    )
    save_ledger(led)

    print(f"\nDRAFT {out}")
    print("APPROVE (after the Founder says yes to this exact text):")
    print(f"  python3 ops/approve_post.py --text-file {out.relative_to(ROOT)} --note \"Founder: '...' {day}\"")
    print("PUBLISH:")
    print(f"  python3 ops/scripts/postiz_publish.py --text-file {out.relative_to(ROOT)} "
          f"--platforms linkedin --type schedule --when <ISO 8601 Z>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
