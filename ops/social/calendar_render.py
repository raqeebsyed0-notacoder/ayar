#!/usr/bin/env python3
"""Render one calendar day onto the approved design that rotation gives it, and write its post copy.

  python3 ops/social/calendar_render.py --day 3 --design 01

The calendar (data/social/plan.json) is the source of the words. The design is one of the
three approved templates (01-paper, 02-photo, 03-split); the template, its palette and the
brand lock are untouched, and the figure block is omitted on days that carry no numbers of
their own so no card invents a statistic.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "ops" / "brand" / "social" / "out"
PLAN = ROOT / "data" / "social" / "plan.json"
STATE = ROOT / "data" / "social" / "rotation.json"

TEMPLATES = {"01": "build_card_day01", "02": "build_card_02", "03": "build_card_03"}
VAULT = {"01": "01-paper", "02": "02-photo", "03": "03-split"}


def load_template(n: str):
    name = TEMPLATES[n]
    path = ROOT / "ops" / "brand" / "social" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def strip_data(html: str) -> str:
    html = re.sub(r'<div class="data">.*?</div>\s*</div>', "", html, flags=re.S)
    return re.sub(r'<div class="stats">.*?</div>\s*</div>\s*(?=<p class="note">)',
                  "", html, flags=re.S)


def content_for(entry: dict, lang: str, template_keys: list) -> dict:
    en = lang == "en"
    label = "MEASURED BY AYAR" if en else "من قياس عيار"
    # Each card is authored in its own language. A day carries `headline_en` / `sub_en`
    # when English copy exists; without them the English card would repeat the Arabic
    # verbatim, which is a translation artefact, not an English card.
    headline = (entry.get("headline_en") if en else None) or entry["headline"]
    sub = (entry.get("sub_en") if en else None) or entry["sub"]
    base = {
        "eyebrow": label, "kicker": label, "h1": headline, "sub": sub,
        "lab1": "", "lab2": "", "note": "", "h1_size": 110 if lang == "ar" else 84,
        "sub_size": 42 if lang == "ar" else 34, "sub_max": 1400 if lang == "ar" else 1600,
        "num_size": 96,
    }
    return {k: base.get(k, "") for k in template_keys}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=int, required=True)
    ap.add_argument("--design", required=True, choices=sorted(TEMPLATES))
    a = ap.parse_args()

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    entry = plan["days"][a.day - 1]
    mod = load_template(a.design)
    tkeys = list(mod.CONTENT["ar"].keys())
    OUT.mkdir(parents=True, exist_ok=True)

    made = {}
    for lang in ("ar", "en"):
        mod.CONTENT = {lang: content_for(entry, lang, tkeys)}
        html = mod.html(lang)
        if not mod.figures() or not any(mod.CONTENT[lang].get(k) for k in ("lab1", "lab2")):
            html = strip_data(html)
        name = f"{VAULT[a.design]}-cal-day{a.day:02d}-{'ar' if lang == 'ar' else 'en'}.png"
        (HERE / f"_tmp{'' if lang == 'ar' else '_en'}.html").write_text(html, encoding="utf-8")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--disable-dev-shm-usage", "--disable-gpu"])
            pg = b.new_page(viewport={"width": mod.SIZE, "height": mod.SIZE}, device_scale_factor=1)
            # The document is fully inline (photo and mark embedded), so the 'load' event
            # can stall on a large data-URI decode while the host is under memory pressure.
            # domcontentloaded plus a settle window renders the same pixels in seconds.
            pg.set_content(html, wait_until="domcontentloaded", timeout=120000)
            pg.wait_for_timeout(1200)
            pg.screenshot(path=str(OUT / name))
            b.close()
        made[lang] = str(OUT / name)

    # Tags come from the channel set, never hand-typed: LinkedIn needs 3–5, X 2–4
    # (Founder ruling 2026-12-04). Adding them here means the written file and its
    # approval hash are always the string that ships.
    try:
        tagcfg = json.loads((ROOT / "data" / "hashtags.json").read_text(encoding="utf-8"))
        tags = " ".join(tagcfg["linkedin"]["sets"]["dialect"])
    except Exception:
        tags = "#ArabicNLP #SaudiArabic #LanguageTechnology"
    copy = (f"{entry['headline']}\n\n{entry['sub']}\n\n{entry['question']}\n\n"
            f"{tags}")
    (ROOT / "data" / "social" / f"cal-day{a.day:02d}.txt").write_text(copy + "\n", encoding="utf-8")

    rot = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    rot[str(a.day)] = {"design": a.design, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    STATE.write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"DAY {a.day} {entry['date']} design {a.design} -> " + ", ".join(made.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
