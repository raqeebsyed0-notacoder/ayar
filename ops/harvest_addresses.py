#!/usr/bin/env python3
"""Harvest published role addresses for sponsor rows that have none.

An address is only written when it was found on the company's own site (homepage,
contact/about pages, or a contact page listed in its sitemap). Nothing is guessed:
a pattern like info@domain is not written unless the site itself publishes it.

  python3 ops/harvest_addresses.py [--limit N] [--dry-run] [--only domain,domain]

Writes contact_email, email_source (the page the address was read from) and
status="address-harvested" into ops/reports/sponsors.csv. Never overwrites an
existing contact_email, never touches do-not-solicit or contacted rows.
"""
from __future__ import annotations

import argparse
import csv
import pathlib
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "ops/reports/sponsors.csv"
UA = {"User-Agent": "Mozilla/5.0 (compatible; AyarBot/1.0; +https://ayar-orpin.vercel.app/methodology/)"}

PATHS = ["", "/contact", "/contact-us", "/en/contact", "/ar/contact", "/about", "/about-us",
         "/en/contact-us", "/ar/contact-us", "/company/contact", "/support", "/pages/contact",
         "/contact.html", "/en", "/ar"]

JUNK = ("example.com", "example.org", "company.com", "sentry.io", "wixpress.com", "domain.com",
        "email.com", "yourdomain", "sentry-next", "w3.org", "schema.org")
ROLE_ORDER = ["contact", "contact.us", "hello", "info", "sales", "main", "support", "partners",
              "bd", "enquiries", "office", "team", "press", "careers", "customer.support", "help"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def fetch(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read(600_000)
        return raw.decode("utf-8", "ignore")
    except Exception:
        return ""


def site_emails(domain: str) -> list[tuple[str, str]]:
    base = domain.replace("https://", "").replace("http://", "").strip("/")
    pages: list[str] = []
    for p in PATHS:
        pages.append(f"https://{base}{p}")
    sm = fetch(f"https://{base}/sitemap.xml")
    for loc in re.findall(r"<loc>([^<]+)</loc>", sm)[:400]:
        if re.search(r"contact|about|تواصل|اتصل", loc, re.I) and "blog" not in loc.lower():
            pages.append(loc.strip())
    seen, found = set(), {}
    for url in pages[:40]:
        if url in seen:
            continue
        seen.add(url)
        html = fetch(url)
        if not html:
            continue
        for addr in EMAIL_RE.findall(html):
            a = addr.strip().strip(".")
            low = a.lower()
            if any(j in low for j in JUNK) or low.endswith((".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif")):
                continue
            # only addresses that belong to this company's own domain
            if base.split("/")[0].replace("www.", "") not in low.split("@")[-1]:
                continue
            found.setdefault(low, url)
    def rank(item):
        local = item[0].split("@")[0]
        return ROLE_ORDER.index(local) if local in ROLE_ORDER else 99
    return sorted(found.items(), key=rank)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()

    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0].keys())
    if "email_source" not in fields:
        fields.append("email_source")
        for r in rows:
            r.setdefault("email_source", "")

    todo = [r for r in rows
            if "@" not in (r.get("contact_email") or "")
            and (r.get("status") or "").lower() not in ("do-not-solicit", "contacted")
            and not (r.get("send_status") or "").lower().startswith("sent")]
    if a.only:
        want = {d.strip().lower() for d in a.only.split(",")}
        todo = [r for r in todo if r["domain"].lower() in want]
    if a.limit:
        todo = todo[: a.limit]

    print(f"probing {len(todo)} domains with no address")
    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(lambda r: (r, site_emails(r["domain"])), todo))

    hits = 0
    for r, found in results:
        if not found:
            print(f"  {r['company']:<28} none published")
            continue
        best, page = found[0]
        print(f"  {r['company']:<28} {best}  <- {page}")
        if not a.dry_run:
            r["contact_email"] = best
            r["email_source"] = page
            if (r.get("status") or "").lower() in ("", "new"):
                r["status"] = "address-harvested"
        hits += 1

    if hits and not a.dry_run:
        with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    print(f"harvested {hits} of {len(todo)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
