#!/usr/bin/env python3
"""One day of the 30-day Ayar series: render the card, ask for approval, publish only if approved.

    python3 ops/social/run_day.py              # today's day: render + send for approval
    python3 ops/social/run_day.py --day 7      # a specific day
    python3 ops/social/run_day.py --publish    # publish today's day if its copy is approved

The Founder's gate stands: nothing is published until the exact copy has an approval row
written by ops/approve_post.py. This script asks; it never assumes.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))

from card import render  # noqa: E402
import alert_founder as af  # noqa: E402
from postiz_publish import _approval_ok, _norm_text  # noqa: E402

PLAN = ROOT / "data/social/plan.json"
STATE = ROOT / "data/social/state.json"
OUT = ROOT / "ops/brand/social/out"
SITE = "https://ayar-orpin.vercel.app/ar/benchmark/"

FIGURES = {
    1: [(75.4, "المتوسط العام", "فالكون H1 العربية · لوحة عربية مفتوحة"),
        (51, "تقريباً · مقياس اللهجة", "الأداء على الكلام السعودي والخليجي")],
}
NOTES = {
    1: "رقمان من اختبارين مختلفين، وليسا ترتيباً. الرقم العام لا يخبرك بما سيحدث في مكالمة من جدة.",
}
KICKERS = {1: "النتيجة التي صنعت عيار"}
AR = "٠١٢٣٤٥٦٧٨٩"


def ar_num(v: float) -> str:
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "".join(AR[int(c)] if c.isdigit() else ("٫" if c == "." else c) for c in s)


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"asked": {}, "published": {}}


def save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def day_for(today: date, start: date) -> int:
    return (today - start).days + 1


def copies(entry: dict, day: int) -> tuple[str, str]:
    q = entry["question"]
    tags_x = "#ArabicNLP #SaudiArabic"
    tags_li = "#ArabicNLP #SaudiArabic #AIEvaluation #DialectAI"
    x = f'{entry["headline"]}\n\n{entry["sub"]}\n\n{q}\n\n{tags_x}'
    li = (f'{entry["headline"]}\n\n{entry["sub"]}\n\n{q}\n\n'
          f"المصدر: معيار عيار v0.1 · ١ ديسمبر ٢٠٢٦\n"
          f"{SITE}?utm_source=linkedin&utm_medium=social&utm_campaign=dec26&utm_content=day{day:02d}\n\n{tags_li}")
    return x, li


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=int)
    ap.add_argument("--tomorrow", action="store_true", help="build and ask for tomorrow's day, a day ahead")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--force-ask", action="store_true", help="re-send even if already asked today")
    ap.add_argument("--when", help="UTC ISO time to schedule at, e.g. 2026-12-05T12:00:00Z")
    a = ap.parse_args()

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    start = date.fromisoformat(plan["start"])
    today_day = day_for(datetime.now().date(), start)
    day = a.day or (today_day + 1 if a.tomorrow else today_day)
    if a.day and a.tomorrow:
        print("use one of --day or --tomorrow, not both")
        return 2
    if day < 1 or day > len(plan["days"]):
        print(f"OUTSIDE WINDOW day={day} of {len(plan['days'])}")
        return 0

    entry = plan["days"][day - 1]
    fig = [(ar_num(v), lab, det) for v, lab, det in FIGURES.get(day, [])]
    card = OUT / f"day-{day:02d}.png"
    render(entry["headline"], entry["sub"], card, kicker=KICKERS.get(day, "من قياس عيار"),
           figures=fig, note=NOTES.get(day, ""), question=entry["question"])

    x_copy, li_copy = copies(entry, day)
    dx = ROOT / f"data/social/day-{day:02d}-x.txt"
    dl = ROOT / f"data/social/day-{day:02d}-linkedin.txt"
    dx.write_text(x_copy + "\n", encoding="utf-8")
    dl.write_text(li_copy + "\n", encoding="utf-8")

    ok_x, why_x = _approval_ok(x_copy)
    ok_l, why_l = _approval_ok(li_copy)
    approved = ok_x and ok_l

    if a.publish:
        if not approved:
            print(f"REFUSED day={day} unapproved · x:{why_x} · li:{why_l}")
            return 1
        when = (a.when or
                ((datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%dT%H:00:00Z")
                 if not a.tomorrow else
                 (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT07:00:00Z")))
        for platform, f in (("x", dx), ("linkedin", dl)):
            r = subprocess.run(
                [sys.executable, str(ROOT / "ops/scripts/postiz_publish.py"),
                 "--text-file", str(f), "--media", str(card),
                 "--platforms", platform, "--type", "schedule", "--when", when],
                capture_output=True, text=True, cwd=str(ROOT))
            print(f"PUBLISH {platform}: exit={r.returncode} {(r.stdout or r.stderr).strip()[-300:]}")
            if r.returncode != 0:
                return 1
        st = load_state()
        st["published"][entry["date"]] = {"day": day, "at": datetime.now(timezone.utc).isoformat()}
        save_state(st)
        print(f"PUBLISHED day={day} for {when}")
        return 0

    st = load_state()
    if st["asked"].get(entry["date"]) and not a.force_ask:
        print(f"ALREADY ASKED day={day} {entry['date']} · approved={approved}")
        return 0

    cap = (f"يوم {day} · {entry['date']}\n\n{x_copy}\n\n"
           f"١ موافق على النشر · ٢ تعديل · ٣ تخطِّ اليوم")
    af.send_photo(card, cap)
    st["asked"][entry["date"]] = datetime.now(timezone.utc).isoformat()
    save_state(st)
    print(f"ASKED day={day} approved={approved} card={card}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
