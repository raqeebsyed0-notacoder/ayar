#!/usr/bin/env python3
"""Prospect Arabic probe: capture one verbatim Arabic sentence from a prospect's own
public site, with its URL and fetch date, before anyone writes a mail to them.

Why: the cold-mail observation today is an authored paraphrase in OBS[company]. The
audit-first rule (Greg Isenberg, 5 Dec: note something specific and true before you
pitch) needs the opener to be quotable. This tool fetches the homepage (then /ar,
/ar-sa), pulls the longest Arabic run verbatim, and records it. It never sends,
never edits the CSV, and costs nothing.

Usage:
  python3 ops/scripts/pitch_probe.py                     # status=new rows
  python3 ops/scripts/pitch_probe.py --status apollo-enriched
  python3 ops/scripts/pitch_probe.py --company Mozn
  python3 ops/scripts/pitch_probe.py --limit 10

Exit codes: 0 probed at least one row; 1 nothing probed (fail loudly).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html as htmllib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "ops/reports/sponsors.csv"
OUT_PATH = ROOT / "data/pitch_probes.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AyarProbe/1.0 (+https://ayar-orpin.vercel.app)"
TIMEOUT = 8
MAX_BYTES = 900_000
PATHS = ("", "/ar", "/ar-sa")

AR = "\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF"
RUN = re.compile(f"[{AR}][{AR}\\s،؛؟٫٬0-9A-Za-z.:%()\\-]{{24,400}}")
TAG = re.compile(r"<[^>]+>")
DROP = re.compile(r"<(script|style|head|noscript)\b.*?</\1>", re.S | re.I)
COMMENT = re.compile(r"<!--.*?-->", re.S)


def fetch(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        raw = r.read(MAX_BYTES)
        charset = r.headers.get_content_charset() or "utf-8"
        return r.status, raw.decode(charset, "ignore")


def plain(page: str) -> str:
    page = COMMENT.sub(" ", page)
    page = DROP.sub(" ", page)
    page = TAG.sub(" ", page)
    page = htmllib.unescape(page)
    return re.sub(r"\s+", " ", page).strip()


def title_of(page: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return htmllib.unescape(re.sub(r"\s+", " ", m.group(1))).strip()[:120] if m else ""


def best_sentence(text: str) -> str:
    runs = [r.strip(" .،") for r in RUN.findall(text)]
    runs = [r for r in runs if len(re.findall(f"[{AR}]", r)) >= 30]
    segments: list[str] = []
    for run in runs:
        for seg in re.split(r"[.؟!؟•|\u2022؛،]+|\s{2,}", run):
            seg = seg.strip(" .،:؛")
            if len(re.findall(f"[{AR}]", seg)) >= 30 and 6 <= len(seg.split()) <= 28:
                segments.append(seg)
    return max(segments, key=len).strip() if segments else ""


def probe(company: str, domain: str) -> dict:
    row = {"company": company, "domain": domain, "fetched_at": dt.date.today().isoformat(),
           "has_arabic": False, "arabic_chars": 0, "sentence": "", "title": "",
           "url_checked": f"https://{domain}", "http": None, "error": ""}
    domain = domain.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
    if not domain:
        row["error"] = "no domain"
        return row
    last_err = ""
    for path in PATHS:
        url = f"https://{domain}{path}"
        try:
            status, page = fetch(url)
        except Exception as exc:  # DNS, TLS, timeout, 4xx/5xx
            last_err = f"{type(exc).__name__}: {exc}"[:120]
            continue
        text = plain(page)
        ar_chars = len(re.findall(f"[{AR}]", text))
        sent = best_sentence(text)
        if sent:
            sent = " ".join(sent.split()[:28])
        row.update(http=status, url_checked=url, title=title_of(page), arabic_chars=ar_chars,
                   has_arabic=ar_chars >= 40, sentence=sent)
        if sent:
            break
    row["error"] = "" if row["http"] else last_err
    return row


def load_rows(status: str, company: str | None) -> list[dict]:
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    out, seen = [], set()
    for r in rows:
        d = (r.get("domain") or "").strip().lower()
        if not d or d in seen:
            continue
        if company and r["company"].strip().lower() != company.strip().lower():
            continue
        if not company:
            st = (r.get("status") or "").strip().lower()
            if st != status:
                continue
        seen.add(d)
        out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", default="new")
    ap.add_argument("--company")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    rows = load_rows(a.status.strip().lower(), a.company)
    if a.limit:
        rows = rows[: a.limit]
    if not rows:
        print(f"NOTHING PROBED: no rows with a domain at status={a.status!r}. Nothing written.")
        return 1

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda r: probe(r["company"], r["domain"]), rows))

    data = {"updated": dt.date.today().isoformat(), "probes": {}}
    if OUT_PATH.exists():
        try:
            older = json.loads(OUT_PATH.read_text())
            data["probes"] = older.get("probes", {})
        except Exception:
            pass
    for res in results:
        prev = data["probes"].get(res["company"])
        if res["http"] or prev is None:
            data["probes"][res["company"]] = res
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    ok = [r for r in results if r["http"]]
    ar = [r for r in ok if r["has_arabic"]]
    no_ar = [r for r in ok if not r["has_arabic"]]
    dead = [r for r in results if not r["http"]]
    print(f"probed {len(results)} domains · reachable {len(ok)} · Arabic present {len(ar)} · "
          f"no Arabic {len(no_ar)} · unreachable {len(dead)}")
    for r in no_ar:
        print(f"  NO ARABIC on the public page: {r['company']} ({r['url_checked']}, {r['http']})")
    for r in dead[:8]:
        print(f"  unreachable: {r['company']} ({r['domain']}) {r['error']}")
    print(f"wrote {OUT_PATH} ({len(data['probes'])} probes on file)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
