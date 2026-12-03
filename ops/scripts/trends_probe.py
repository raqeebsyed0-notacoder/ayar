#!/usr/bin/env python3
"""Read Google Trends (geo=SA) through the bot-screen Chrome over CDP 9333.

Why this exists: a fresh browser session is bot-walled on Google. The bot screen is
signed in and serves the Trends API without a captcha.

Output: data/trends_probe.json plus a compact stdout summary.
Values are RELATIVE interest (0-100 within a request). They prove demand and
direction. They are not search volume; volume needs Keyword Planner.

Usage: /usr/bin/python3 ops/scripts/trends_probe.py [--cdp http://127.0.0.1:9333]
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "trends_probe.json"

GROUPS = [
    ["ادوات الذكاء الاصطناعي", "ذكاء اصطناعي عربي", "بديل شات جي بي تي",
     "Arabic AI tools", "ذكاء اصطناعي يدعم اللهجة السعودية"],
    ["ChatGPT", "شات جي بي تي", "ذكاء اصطناعي", "AI", "ادوات الذكاء الاصطناعي"],
]
RELATED_SEEDS = ["ادوات الذكاء الاصطناعي", "ذكاء اصطناعي"]

JS = r"""
async ({groups, seeds, pauseMs}) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const strip = t => JSON.parse(t.replace(/^\)\]\}',?\s*/, ''));
  async function get(url) {
    const r = await fetch(url, {credentials: 'include'});
    const t = await r.text();
    if (!t.startsWith(")]}'")) {
      throw new Error('non-trends response ' + r.status + ' ct=' + r.headers.get('content-type') + ' head=' + t.slice(0, 120));
    }
    return strip(t);
  }
  async function explore(keywords) {
    const req = {
      comparisonItem: keywords.map(k => ({keyword: k, geo: 'SA', time: 'today 12-m'})),
      category: 0, property: ''
    };
    return get('/trends/api/explore?hl=ar&tz=-180&req=' + encodeURIComponent(JSON.stringify(req)));
  }
  async function widget(w) {
    const path = w.id === 'TIMESERIES' ? 'multiline' : 'relatedsearches';
    return get('/trends/api/widgetdata/' + path +
      '?hl=ar&tz=-180&req=' + encodeURIComponent(JSON.stringify(w.request)) +
      '&token=' + w.token);
  }
  const out = {groups: [], related: {}};
  for (const group of groups) {
    const j = await explore(group);
    const tw = j.widgets.find(x => x.id === 'TIMESERIES');
    if (!tw) { out.groups.push({error: 'no timeseries', group}); continue; }
    await sleep(pauseMs);
    const m = await widget(tw);
    const rows = m.default.timelineData;
    out.groups.push(group.map((k, i) => {
      const vals = rows.map(p => p.value[i]);
      const nz = vals.filter(v => v > 0);
      const avg = nz.length ? nz.reduce((a, b) => a + b, 0) / nz.length : 0;
      const q = Math.max(1, Math.floor(vals.length / 4));
      const mean = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;
      return {
        keyword: k,
        weeks: vals.length,
        weeksWithDemand: nz.length,
        avgIndex: +avg.toFixed(1),
        max: Math.max(0, ...vals),
        firstQuarter: +mean(vals.slice(0, q)).toFixed(1),
        lastQuarter: +mean(vals.slice(-q)).toFixed(1),
      };
    }));
    await sleep(pauseMs * 2);
  }
  for (const seed of seeds) {
    try {
      const j = await explore([seed]);
      const rq = j.widgets.find(x => x.id === 'RELATED_QUERIES');
      if (!rq) continue;
      await sleep(pauseMs);
      const r = await widget(rq);
      const top = (r.default.rankedList[0]?.rankedKeyword || []).slice(0, 20)
        .map(x => ({q: x.query, value: x.value, fmt: x.formattedValue}));
      const rising = (r.default.rankedList[1]?.rankedKeyword || []).slice(0, 20)
        .map(x => ({q: x.query, value: x.formattedValue}));
      out.related[seed] = {top, rising};
    } catch (e) {
      out.related[seed] = {error: String(e)};
    }
    await sleep(pauseMs * 2);
  }
  return out;
}
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cdp", default="http://127.0.0.1:9333")
    ap.add_argument("--pause-ms", type=int, default=1800)
    args = ap.parse_args()

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(args.cdp)
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        page = ctx.new_page()
        page.set_default_timeout(60000)
        page.goto("https://trends.google.com/trends/explore?geo=SA&hl=ar",
                  wait_until="domcontentloaded")
        data = page.evaluate(JS, {"groups": GROUPS, "seeds": RELATED_SEEDS,
                                  "pauseMs": args.pause_ms})
        page.close()

    payload = {
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "geo": "SA", "window": "today 12-m", "source": "trends.google.com (bot-screen CDP)",
        "note": "Relative interest 0-100 per request. Not search volume.",
        **data,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    for grp in data["groups"]:
        if isinstance(grp, dict):
            print("GROUP ERROR:", json.dumps(grp, ensure_ascii=False))
            continue
        print("---")
        for row in grp:
            print(f"{row['keyword']:<38} avg {row['avgIndex']:>5}  max {row['max']:>3}  "
                  f"weeks {row['weeksWithDemand']}/{row['weeks']}  "
                  f"Q1 {row['firstQuarter']:>5} -> Q4 {row['lastQuarter']:>5}")
    for seed, r in data["related"].items():
        print(f"=== related: {seed}")
        if r.get("error"):
            print("  ERROR:", r["error"])
            continue
        print("  TOP:", ", ".join(x["fmt"] + " " + x["q"] for x in r["top"][:12]))
        print("  RISING:", ", ".join(x["value"] + " " + x["q"] for x in r["rising"][:12]))
    print("saved:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
