#!/usr/bin/env python3
"""Cadence ramp for Marqab's social channels.

One source of truth for "how many posts per day am I allowed today".
Limit = min(cap, base + floor(days_since_start / step_days)).

Usage: python3 ops/scripts/cadence.py [reddit|x|all]
"""
import json, os, sys
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONF = os.path.join(BASE, "data", "cadence.json")

def config():
    return json.load(open(CONF, encoding="utf-8"))

def limit(channel, on=None):
    c = config()
    ch = c[channel]
    d0 = date.fromisoformat(c["start"])
    day = on or date.today()
    days = max(0, (day - d0).days)
    return min(ch["cap"], ch["base"] + days // ch["step_days"])

def describe():
    c = config()
    d0 = date.fromisoformat(c["start"])
    today = date.today()
    rows = []
    for ch in ("reddit", "x"):
        rows.append((ch, c[ch], limit(ch)))
    return d0, today, rows

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    d0, today, rows = describe()
    print(f"ramp start {d0} · today {today} · day {(today-d0).days}")
    for ch, conf, lim in rows:
        if which not in ("all", ch):
            continue
        nxt = today.toordinal() + (conf["step_days"] - (today - d0).days % conf["step_days"])
        print(f"{ch:<7} today={lim}  base={conf['base']} +1 every {conf['step_days']}d  cap={conf['cap']}")
