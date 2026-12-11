#!/usr/bin/env python3
"""Ayar Reddit marketing — draft composer (does NOT post to Reddit).

Reddit has no configured API credentials or account for Ayar, and no scheduler is
wired up. This script only drafts a title/body/HTML for a human to review and post.
It must not be described as an active posting pipeline until real credentials and a
verified post exist.

Usage:
  python3 ops/scripts/ayar_reddit.py schedule   # print cron lines
  python3 ops/scripts/ayar_reddit.py post       # draft one topic, render HTML+comment
  python3 ops/scripts/ayar_reddit.py sync       # print current draft state
  python3 ops/scripts/ayar_reddit.py log        # print draft log
"""
import json, os, sys, html, random
from datetime import date

# Same rule module the Postiz publisher and the LinkedIn bot call, so a dash or
# a placeholder is refused here too instead of shipping on the one path that
# skipped the check.
from copy_rules import language_pair_gap, style_violations

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(BASE, "data")
OUT  = os.path.join(DATA, "reddit.json")
LOG  = os.path.join(BASE, "ops", "logs", "ayar_reddit.log")
SITE = "https://ayar-orpin.vercel.app"

TOPICS = {
    "tools":            {"en":"Ayar's guide to AI tools for Saudi & Gulf Arabic","ar":"دليل عيار لأدوات الذكاء الاصطناعي للعربية السعودية والخليجية","body":"We review AI tools against Saudi/Gulf usage, dialect and context, with no paid placement and no invented scores. The full directory: {site}/tools/"},
    "prompts":          {"en":"Ayar's practical prompt library for Arabic-first AI","ar":"مكتبة أوامر عملية للذكاء الاصطناعي بالعربية من دليل عيار","body":"A growing library of practical prompts for Arabic-first AI: Saudi context, dialect-aware, ready to reuse. {site}/prompts/"},
    "benchmark":        {"en":"LLM dialect benchmark: evidence first, one model, one metric","ar":"اختبار اللهجة: نموذج واحد، مقياس واحد، أدلة أولًا","body":"A small evidence-first LLM dialect benchmark for Arabic/Saudi/Gulf contexts. Scores are sourced or awaiting native review; we never publish an unverified number. {site}/benchmark/"},
    "context":          {"en":"Why Arabic AI is judged by context as much as models","ar":"لماذا يُقَيَّم الذكاء الاصطناعي العربي بالسياق، لا فقط بالنموذج","body":"A model can top a leaderboard and still fail in a Saudi firm or a Gulf call center. We document tools by dialect, context and real usage. {site}/context/"},
    "newsletter":       {"en":"New Ayar newsletter issue: what we changed, why","ar":"مكتبة أوامر عملية للذكاء الاصطناعي بالعربية من دليل عيار","body":"Latest Ayar edition with the week's key changes and new tools. {site}/newsletter/"},
    "llm_review":       {"en":"LLM review: produced by native Arabic review, not a leaderboard shortcut","ar":"مراجعة LLM: من عارف باللهجة، لا من لوحة متصدر","body":"We rate dialect authenticity with native Saudi/Gulf reviewers, then publish prompts and outputs so findings are verifiable. {site}/benchmark/"},
}

def load():
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    return {"posts": [], "recent_drafts": []}

def save(data):
    os.makedirs(DATA, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{date.today().isoformat()} {msg}\n")

def render(en, ar, body):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{html.escape(en)}</title></head>
<body><h1>{html.escape(en)}</h1><p>{html.escape(ar)}</p><p>{html.escape(body)}</p>
<p><em>Ayar</em>: Arabic-first AI tools for Saudi &amp; Gulf contexts.</p>
</body></html>"""

def copy_gate(title, body):
    """Both rule sets the other publishers call, on the text Reddit would show.

    The title publishes with the body, so it is gated too. Reddit drafts carry no
    rendered card, so the media list is empty today; the call stays so the day a
    draft does carry one it is pair-checked like every other path.
    """
    return style_violations(f"{title}\n{body}") + language_pair_gap([])


def pick():
    data = load()
    pool = data["posts"]
    free = [t for t in TOPICS if t not in data["recent_drafts"]]
    if not free:
        free = [t for t in TOPICS]
    topic = random.choice(free)
    text = TOPICS[topic]["en"]
    body = TOPICS[topic]["body"].format(site=SITE)
    problems = copy_gate(text, body)
    if problems:
        return topic, text, body, problems
    pid = f"{topic}:{date.today().isoformat()}-{sum(1 for p in pool if p.get('topic')==topic)}"
    pool.append({"id": pid, "topic": topic, "title": text, "comment": body,
                 "drafted_at": date.today().isoformat(), "posted": False})
    data["recent_drafts"].append(topic)
    save(data)
    log(f"draft {topic} (not posted)")
    return topic, text, body, []

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "post"
    if mode == "schedule":
        print(open(os.path.join(BASE,"ops/cron/ayar_reddit.toml")).read().strip())
    elif mode == "post":
        topic, t, b, problems = pick()
        if problems:
            print("REDDIT REFUSED: " + "; ".join(problems)
                  + ". The house copy rules block this class, so fix the copy and redraft.")
            sys.exit(4)
        print("TITLE:", t)
        print("COMMENT:", b)
        ar = TOPICS[topic]["ar"]
        print("HTML:", render(t, ar, b))
    elif mode == "sync":
        print(json.dumps(load(), ensure_ascii=False, indent=2))
    elif mode == "log":
        print(open(LOG).read() if os.path.exists(LOG) else "(no log yet)")

if __name__ == "__main__":
    main()
