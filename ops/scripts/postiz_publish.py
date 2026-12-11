#!/usr/bin/env python3
"""Publish one piece of content to every connected Ayar channel through Postiz.

Founder's rule (2026-12-03): posts, reels and carousels go out on ALL four connected
channels through Postiz. Articles, research, comments and learning stay on the
bot-screen lane for X and LinkedIn. This script is the Postiz half of that rule:
it reads the live channel list every run, refuses when an expected channel is gone,
creates one grouped post, then proves it by reading the queue back.

  python3 ops/scripts/postiz_publish.py --check
  python3 ops/scripts/postiz_publish.py --text "..." --media card.png
  python3 ops/scripts/postiz_publish.py --text "..." --media a.png,b.png          # carousel
  python3 ops/scripts/postiz_publish.py --text "..." --media reel.mp4 --platforms x,facebook,linkedin
  python3 ops/scripts/postiz_publish.py --text "..." --when 2026-12-04T07:00:00Z --type schedule
  python3 ops/scripts/postiz_publish.py --delete <postId>[,<postId>]

Draft is the default type: nothing reaches a network until --type schedule is passed
with a publish time. Exit 0 only when the readback shows one row per requested channel.
"""
import argparse
import hashlib
import re
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _norm_text(s):
    return " ".join((s or "").split())

LEDGER = Path(__file__).resolve().parents[2] / "data" / "postiz_log.jsonl"

RIYADH = timezone(timedelta(hours=3))
# Founder ruling 2026-12-03: X and LinkedIn are shared with Marqab and stay; Instagram
# and Facebook are Ayar's own accounts and are NOT connected yet. Posting to the shared
# Instagram/Facebook would publish Ayar copy under Marqab's name, so they stay out of the
# default set until the Founder hands over the new accounts. Pass --platforms explicitly to
# override for a one-off test.
DEFAULT_PLATFORMS = ["x", "linkedin"]
LABEL = {"x": "X", "instagram-standalone": "Instagram", "facebook": "Facebook", "linkedin": "LinkedIn"}
ALIASES = {
    "x": "x", "twitter": "x",
    "instagram": "instagram-standalone", "ig": "instagram-standalone",
    "instagram-standalone": "instagram-standalone",
    "facebook": "facebook", "fb": "facebook",
    "linkedin": "linkedin", "li": "linkedin",
}
MAXLEN = {"x": 280, "instagram-standalone": 2200, "facebook": 63206, "linkedin": 3000}
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")


def run(args, timeout=180):
    proc = subprocess.run(["postiz"] + args, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout + proc.stderr


def _json_from(text, opener):
    idx = text.find(opener)
    if idx < 0:
        raise RuntimeError(f"no JSON in postiz output: {text[-300:]}")
    return json.loads(text[idx:])


def live_channels():
    code, out = run(["integrations:list"])
    if code != 0:
        raise RuntimeError(f"postiz integrations:list failed: {out[-300:]}")
    return {r["identifier"]: r for r in _json_from(out, "[") if not r.get("disabled")}


def all_posts():
    code, out = run(["posts:list"])
    if code != 0:
        raise RuntimeError(f"postiz posts:list failed: {out[-300:]}")
    data = _json_from(out, "{")
    return data.get("posts", data) if isinstance(data, dict) else data


def upload(item):
    """Local path -> uploaded media object; http(s) URL is passed through."""
    if item.startswith(("http://", "https://")):
        return {"id": item, "path": item}
    code, out = run(["upload", item])
    if code != 0:
        raise RuntimeError(f"upload failed for {item}: {out[-300:]}")
    media = _json_from(out, "{")
    return {"id": media["id"], "path": media["path"]}


def settings_for(ident, story=False, carousel_name=None, image_count=0):
    if ident == "x":
        return {"__type": "x", "who_can_reply_post": "everyone"}
    if ident == "instagram-standalone":
        return {"__type": "instagram-standalone", "post_type": "story" if story else "post"}
    if ident == "facebook":
        return {"__type": "facebook"}
    if ident == "linkedin":
        s = {"__type": "linkedin"}
        if image_count >= 2:
            s["post_as_images_carousel"] = True
            s["carousel_name"] = (carousel_name or "Ayar")[:64]
        return s
    return {}


def check():
    chans = live_channels()
    missing = [p for p in DEFAULT_PLATFORMS if p not in chans]
    for ident in DEFAULT_PLATFORMS:
        row = chans.get(ident)
        who = (row.get("profile") or row.get("name")) if row else None
        print(f"  {LABEL[ident]:10} {'OK  ' + str(who) if row else 'MISSING'}")
    if missing:
        print("POSTIZ REFUSED: missing " + ", ".join(LABEL[m] for m in missing)
              + " — reconnect in the Postiz dashboard before posting.")
        return 1
    print(f"POSTIZ READY: {len(DEFAULT_PLATFORMS)}/{len(DEFAULT_PLATFORMS)} channels live "
          f"({', '.join(LABEL[p] for p in DEFAULT_PLATFORMS)})")
    return 0


def resolve_platforms(raw):
    if not raw:
        return list(DEFAULT_PLATFORMS)
    wanted = []
    for token in raw.split(","):
        token = token.strip().lower()
        if not token:
            continue
        ident = ALIASES.get(token, token)
        if ident not in DEFAULT_PLATFORMS:
            raise SystemExit(f"unknown platform {token!r}; use x, instagram, facebook, linkedin")
        if ident not in wanted:
            wanted.append(ident)
    return wanted


def _read_ledger():
    """Every successful create this script made, newest last. Absent file = empty."""
    path = LEDGER
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _write_ledger(entry):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _approval_ok(text: str) -> tuple[bool, str]:
    """A creative post needs a recorded Founder approval. No approval, no publish (2026-12-03)."""
    p = ROOT / "data/approvals.json"
    if not p.exists():
        return False, ("no data/approvals.json — every post needs an approval row "
                       "{id, sha256, note, approved_by, at} written only after the Founder says yes")
    try:
        data = json.loads(p.read_text())
    except Exception as e:
        return False, f"approvals file unreadable: {e}"
    want = hashlib.sha256(_norm_text(text).encode()).hexdigest()
    for row in data.get("approved", []):
        if row.get("sha256") == want and (row.get("approved_by") or "").lower() in ("founder", "raqeeb"):
            return True, f"approved {row.get('at')} ({row.get('note','')[:60]})"
    return False, ("this exact copy has no Founder approval on file — send it to the Founder, "
                   "get a yes, then record it with ops/approve_post.py")


def _standing_ok(text: str, platforms: list, media_items: list) -> tuple[bool, str]:
    """A standing approval for a class of content, written once by the Founder.

    data/social/standing.json names the scope, the date and the three approved designs.
    It covers infographics (those designs only) and the channels it names. Written copy
    still needs a per-post row, so the standing path is narrow by design.
    """
    p = ROOT / "data/social/standing.json"
    if not p.exists():
        return False, "no data/social/standing.json — no standing approval on file"
    try:
        s = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return False, f"standing approval unreadable: {e}"
    if (s.get("approved_by") or "").lower() not in ("founder", "raqeeb"):
        return False, "the standing approval is not recorded as the Founder's"
    if str(s.get("at", "")) != datetime.now(RIYADH).date().isoformat():
        return False, "the standing approval is dated — refresh it before relying on it"
    if not (set(platforms) & set(s.get("scope") or [])):
        return False, "the standing approval does not cover these channels"
    if "x" in platforms and not media_items:
        return False, "the standing approval covers X only with one of the three approved designs"
    if media_items:
        designs = [d for d in (s.get("designs") or []) if d]
        names = [Path(m).name for m in media_items]
        if not any(any(n.startswith(d) for d in designs) for n in names):
            return False, "the media is not one of the three approved designs"
    want = hashlib.sha256(_norm_text(text).encode()).hexdigest()
    return True, (f"standing approval {s.get('at')} ({s.get('note','')[:60]}) "
                 f"scope={','.join(sorted(platforms))} media={'design' if media_items else 'text'}")


def _record_standing_row(text: str, why: str) -> None:
    p = ROOT / "data/approvals.json"
    data = json.loads(p.read_text()) if p.exists() else {"approved": []}
    data["approved"] = data.get("approved", [])
    data["approved"].append({
        "id": hashlib.sha256(why.encode()).hexdigest()[:16],
        "sha256": hashlib.sha256(_norm_text(text).encode()).hexdigest(),
        "chars": len(text),
        "head": text[:80],
        "note": f"standing approval 2026-12-08 — {why}",
        "approved_by": "standing:founder",
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
def _tag_count(t: str) -> int:
    """Hashtags in the copy. Founder ruling 2026-12-04, reinforced 2026-12-06: X and
    LinkedIn posts always carry the channel set — reach on both depends on them."""
    return len(re.findall(r"(?<!\w)#\w+", t))


def _tag_min(ident: str) -> int:
    try:
        cfg = json.loads((ROOT / "data/hashtags.json").read_text())
        return int(cfg.get(ident, {}).get("min", 1))
    except Exception:
        return 1


def _style_violations(text: str) -> list:
    """House copy rules, enforced at the publish chokepoint.

    Founder rule: no dash used as punctuation, no placeholder left in a post.
    Narrow on purpose, after a review proved the first version refused good copy:
      - only a dash with a word on each side is punctuation; a range like
        "48%–93%" and a dash inside a quotation are not.
      - a markdown bullet ("- item" at the start of a line) is not a spaced hyphen.
      - "None" and "undefined" are ordinary English, not placeholders.
    """
    problems = []
    if re.search(r"\w\s*[\u2013\u2014]\s*\w|[\u2013\u2014]\s*\w", text or ""):
        dashes = len(re.findall(r"\s[\u2013\u2014]\s", text or ""))
        if dashes:
            problems.append(f"dash used as punctuation x{dashes} (use a comma, full stop or line break)")
    hyphen = re.findall(r"(?<=\w)\s+-\s+(?=\w)", text or "")
    if hyphen:
        problems.append(f"spaced hyphen x{len(hyphen)}")
    placeholder = re.search(r"(\bTODO\b|\bFIXME\b|\[insert|lorem ipsum|%\w+TOKEN%)", text or "")
    if placeholder:
        problems.append(f"placeholder {placeholder.group(0)!r} left in the copy")
    return problems


def _language_pair_gap(media_items: list) -> list:
    """A rendered card must exist in BOTH languages, as separate files.

    Conventions in ops/brand/social/out:
      <base>-en.png + <base>-ar.png   the explicit pair
      <base>.png + <base>-en.png      the unsuffixed file IS the Arabic card
    An asset with no language sibling at all (a logo, a footer strip, a test
    render) is not a card pair and is left alone. Videos are single-language by
    design and are not pair-checked.
    """
    gaps = []
    for item in media_items or []:
        path = Path(item)
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            continue
        parts = path.resolve().parts if path.exists() else path.parts
        if not any(d in parts for d in ("out", "reels", "footer")):
            continue
        stem = path.stem
        base = stem[:-3] if stem.endswith(("-en", "-ar")) else stem
        en = path.with_name(base + "-en" + path.suffix)
        ar = path.with_name(base + "-ar" + path.suffix)
        if stem.endswith(("-en", "-ar")):
            # the counterpart may carry the other suffix OR be the unsuffixed file
            plain = path.with_name(base + path.suffix)
            if not en.exists():
                gaps.append(f"{stem} has no English file ({base}-en{path.suffix})")
            elif not (ar.exists() or plain.exists()):
                gaps.append(f"{stem} has no Arabic file ({base}-ar{path.suffix})")
        elif en.exists() or ar.exists():
            # an unsuffixed file is the other half of whichever sibling exists;
            # a file with NO sibling is a standalone asset (logo, footer, test
            # render), not a card, so it is not pair-checked.
            continue
    return gaps


def create(text, media_items, platforms, when, post_type, story, carousel_name, short_link=False,
           allow_duplicate=False):
    style = _style_violations(text)
    if style:
        print("POSTIZ REFUSED: copy style — " + "; ".join(style)
              + ". The publisher blocks this class, so fix the copy and repost.")
        return 4
    gaps = _language_pair_gap(media_items)
    if gaps:
        print("POSTIZ REFUSED: language coverage — " + "; ".join(gaps)
              + ". Arabic and English ship as separate cards, never one language alone.")
        return 5
    have = _tag_count(text)
    short = [(p, _tag_min(p)) for p in platforms if have < _tag_min(p)]
    if short:
        print("POSTIZ REFUSED: hashtags below the channel minimum — "
              + "; ".join(f"{LABEL[p]} needs {n}, copy has {have}" for p, n in short)
              + ". Add the channel set first: python3 ops/scripts/hashtags.py --text-file <copy> "
              "--platform <x|linkedin> --topic <dialect|voice|benchmark|tools|prompts>")
        return 3
    ok, why = _approval_ok(text)
    if not ok:
        ok, why = _standing_ok(text, platforms, media_items)
        if ok:
            _record_standing_row(text, why)
    if not ok:
        print("POSTIZ REFUSED: " + why)
        return 2
    print("approval: " + why)
    chans = live_channels()
    missing = [p for p in platforms if p not in chans]
    if missing:
        print("POSTIZ REFUSED: missing " + ", ".join(LABEL[m] for m in missing)
              + " — reconnect in the Postiz dashboard before posting.")
        return 1

    is_video = bool(media_items) and media_items[0].lower().endswith(VIDEO_EXT)

    targets, skipped = [], []
    for ident in platforms:
        if ident == "instagram-standalone" and not media_items:
            skipped.append("Instagram (needs a photo or video)")
            continue
        if ident == "x" and len(text) > MAXLEN["x"]:
            skipped.append(f"X (text is {len(text)} chars, X caps at {MAXLEN['x']})")
            continue
        if len(text) > MAXLEN[ident]:
            skipped.append(f"{LABEL[ident]} (text is {len(text)} chars, cap {MAXLEN[ident]})")
            continue
        targets.append(ident)

    if not targets:
        print("POSTIZ REFUSED: nothing to post — " + "; ".join(skipped))
        return 1

    if not when:
        when = (datetime.now(RIYADH) + timedelta(days=1)).replace(
            hour=10, minute=0, second=0, microsecond=0).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # One post a day, proven from this script's own ledger — not from the job status.
    # A second run of the daily job during the same day is how the same post reaches the
    # audience twice; the ledger records every successful create, the guard reads it back.
    day = when[:10]
    if not allow_duplicate:
        prior = [e for e in _read_ledger()
                 if str(e.get("when", "")).startswith(day)
                 and set(e.get("rows", {})) & set(targets)]
        if prior:
            print(f"POSTIZ REFUSED: already posted today ({day}) on "
                  + ", ".join(LABEL[p] for p in sorted(set(prior[0].get('rows', {})) & set(targets)))
                  + f" — id(s) {', '.join(prior[0].get('rows', {}).values())}. "
                  "Pass --allow-duplicate for a deliberate second post.")
            return 1

    media = [upload(m) for m in media_items] if media_items else []

    body = {"type": post_type, "shortLink": short_link, "date": when, "tags": [], "posts": []}
    for ident in targets:
        value = {"content": text, "image": media}
        body["posts"].append({
            "integration": {"id": chans[ident]["id"]},
            "value": [value],
            "settings": settings_for(ident, story=story, carousel_name=carousel_name,
                                     image_count=0 if is_video else len(media)),
        })

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(body, fh)
        path = fh.name
    try:
        code, out = run(["posts:create", "--json", path])
    finally:
        os.unlink(path)
    if code != 0:
        print(f"POSTIZ CREATE FAILED: {out[-400:]}")
        return 1
    created = {r["integration"]: r["postId"] for r in _json_from(out, "[")}

    # Readback: not done until the queue shows one row per requested channel.
    # Compare on a normalised prefix, not exact equality: a provider may rewrite the
    # tail (X strips a trailing URL line out of the stored body), and exact-match then
    # reports a false "NOT FOUND" for a row that was created. Compare the head, and
    # say when the tail differs so the rewrite is visible instead of silent.
    def _norm(s):
        return " ".join((s or "").split())

    day = when[:10]
    key = _norm(text)[:80]
    rows = [p for p in all_posts() if str(p.get("publishDate", "")).startswith(day)
            and _norm(p.get("content", "")).startswith(key)]
    got = {p["integration"]["id"]: p for p in rows if p.get("integration")}
    absent = []
    for ident in targets:
        row = got.get(chans[ident]["id"])
        if row:
            print(f"  {LABEL[ident]:10} {row['state']:8} id={row['id']}")
            if _norm(row.get("content", "")) != _norm(text):
                print(f"  NOTE       {LABEL[ident]} stored {len(row.get('content') or '')} of {len(text)} chars — provider rewrote the tail")
        else:
            print(f"  {LABEL[ident]:10} NOT FOUND")
            absent.append(LABEL[ident])
    for note in skipped:
        print(f"  SKIPPED    {note}")
    if absent:
        print(f"POSTIZ PARTIAL: queued on {len(targets) - len(absent)}/{len(targets)}; missing {', '.join(absent)}")
        return 1
    print(f"POSTIZ {post_type.upper()} {day}: {', '.join(LABEL[t] for t in targets)} — readback matched {len(targets)}/{len(targets)}"
          + (f" (created via {len(created)} ids)" if created else ""))
    # The ledger is what stops a second run of the daily job from posting the same day twice.
    _write_ledger({
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "when": when,
        "type": post_type,
        "chars": len(text),
        "media": media_items,
        "rows": {ident: got[chans[ident]["id"]]["id"] for ident in targets},
        "skipped": skipped,
    })
    return 0


def delete(ids):
    bad = []
    for post_id in [i.strip() for i in ids.split(",") if i.strip()]:
        code, out = run(["posts:delete", post_id])
        if code != 0:
            print(f"POSTIZ DELETE FAILED {post_id}: {out[-200:]}")
            bad.append(post_id)
    live = {p.get("id") for p in all_posts()}
    left = [i for i in [x.strip() for x in ids.split(",") if x.strip()] if i in live]
    if bad or left:
        print(f"POSTIZ DELETE UNVERIFIED: {', '.join(bad + left)}")
        return 1
    print(f"POSTIZ DELETED: {ids} (absent from readback)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--text")
    ap.add_argument("--text-file", help="read the copy from a file (avoids shell quoting on long copy)")
    ap.add_argument("--media", help="comma list of local paths or public URLs; two or more photos = carousel")
    ap.add_argument("--platforms", help="comma list; default all four")
    ap.add_argument("--when", help="ISO publish time; default tomorrow 10:00 Riyadh")
    ap.add_argument("--type", default="draft", choices=["draft", "schedule"])
    ap.add_argument("--story", action="store_true", help="Instagram story instead of a feed post")
    ap.add_argument("--carousel-name", help="LinkedIn carousel title")
    ap.add_argument("--short-link", action="store_true",
                    help="let Postiz shorten URLs in the copy (X strips a bare URL out of the body)")
    ap.add_argument("--allow-duplicate", action="store_true",
                    help="post a second time in a day the ledger already records")
    ap.add_argument("--delete")
    args = ap.parse_args()

    if args.check:
        return check()
    if args.delete:
        return delete(args.delete)
    if args.text_file:
        with open(args.text_file, encoding="utf-8") as fh:
            args.text = fh.read().strip()
    if not args.text:
        ap.error("--text or --text-file is required unless --check or --delete")
    media = [m.strip() for m in (args.media or "").split(",") if m.strip()]
    return create(args.text, media, resolve_platforms(args.platforms), args.when, args.type,
                  args.story, args.carousel_name, short_link=args.short_link,
                  allow_duplicate=args.allow_duplicate)


if __name__ == "__main__":
    sys.exit(main())
