#!/usr/bin/env python3
"""Laya as the reflex layer for computer use.

The slow part of driving a browser is not the click: it is asking a large model "what do I do next"
for every step. Laya answers a small closed question in tens of milliseconds on the GPU, so the loop
becomes: extract the page's interactive surface -> let Laya pick from a short numbered list ->
escalate to the strong model only when Laya is unsure.

No screenshots, no vision tokens: a compact numbered list of what is actually clickable.

  python3 ops/cua_laya.py plan --goal "open the post composer" --url https://www.linkedin.com/feed/
  python3 ops/cua_laya.py state --url https://x.com/home
"""
from __future__ import annotations
import argparse, json, os, time, urllib.request

LAYA = os.environ.get("LAYA_URL", "http://127.0.0.1:8010")
CDP = os.environ.get("CDP_URL", "http://127.0.0.1:9333")

# Compact, role-first extraction. Text is clipped because Laya's value is short decisions, and a
# 20k-token DOM would defeat the point of a 35 ms model.
STATE_JS = r"""
() => {
  const seen = new Set();
  const out = [];
  const vis = el => {
    const r = el.getBoundingClientRect();
    return r.width > 6 && r.height > 6 && r.top < innerHeight * 2;
  };
  const label = el => (el.getAttribute('aria-label') || el.innerText || el.placeholder ||
                       el.value || '').trim().replace(/\s+/g, ' ').slice(0, 48);
  const nodes = document.querySelectorAll(
    'a,button,input,textarea,select,[role=button],[role=link],[role=textbox],[contenteditable=true],' +
    '[role=menuitem],[role=tab],div[aria-label],span[aria-label],[data-testid]');
  for (const el of nodes) {
    if (out.length >= 40) break;
    if (!vis(el)) continue;
    const t = label(el);
    if (!t) continue;
    // accessibility chrome is noise: skip links, hidden labels, 1px spacers
    if (/^skip to/i.test(t) || /^close jump menu/i.test(t)) continue;
    if (/^(more|less)$/i.test(t) && !el.getAttribute('aria-label')) continue;
    const key = t + '|' + el.tagName;
    if (seen.has(key)) continue;
    seen.add(key);
    const r = el.getBoundingClientRect();
    out.push({text: t, tag: el.tagName.toLowerCase(),
              edit: el.isContentEditable || ['input','textarea'].includes(el.tagName.toLowerCase()),
              x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  return {url: location.href, title: document.title.slice(0, 80), elements: out};
}
"""

FALLBACK_CHOICES = ["none of these, scroll down", "the task is already done", "I am stuck"]


def laya(payload: dict, timeout: int = 30) -> dict:
    req = urllib.request.Request(LAYA + "/v1/systemone", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def grab_state(url: str) -> dict:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(CDP)
        pg = b.contexts[0].pages[0]
        pg.goto(url, wait_until="domcontentloaded")
        time.sleep(3)
        st = pg.evaluate(STATE_JS)
        b.close()
    return st


STOPWORDS = {"the", "a", "an", "to", "of", "in", "on", "for", "and", "or", "my", "this", "that",
             "with", "from", "is", "it", "i", "open", "go", "click"}


def rank(goal: str, elements: list[dict], top: int = 8) -> list[dict]:
    """Cheap lexical prefilter before the model sees anything.

    A 35 ms model is only fast if it is not handed 40 candidates. Scoring goal terms against element
    text costs microseconds in Python and routinely removes two thirds of the page.
    """
    words = {w for w in goal.lower().replace(",", " ").split() if w not in STOPWORDS and len(w) > 2}
    scored = []
    for e in elements:
        t = e["text"].lower()
        score = sum(1 for w in words if w in t)
        if e.get("edit") and any(w in goal.lower() for w in ("write", "type", "post", "search", "comment")):
            score += 1
        scored.append((score, e))
    scored.sort(key=lambda x: -x[0])
    return [e for _, e in scored[:top]]


def decide(goal: str, state: dict, threshold: float = 0.35, top: int = 8) -> dict:
    els = rank(goal, state["elements"], top)
    options = [f"{i}: {e['text']}" for i, e in enumerate(els)] + FALLBACK_CHOICES
    t0 = time.perf_counter()
    out = laya({"state": f"Page: {state['title']}\nGoal: {goal}",
                "questions": {"action": {
                    "type": "choice",
                    "instructions": "Which numbered element moves the goal forward? Answer with the option that matches.",
                    "criteria": options}}})
    ms = (time.perf_counter() - t0) * 1000
    ans = (out.get("answers") or {}).get("action", {})
    pick = ans.get("choice") or ""
    conf = ans.get("answer_confidence") or 0.0
    idx = None
    if ":" in pick:
        try:
            idx = int(pick.split(":")[0])
        except ValueError:
            idx = None
    return {"goal": goal, "pick": pick, "index": idx,
            "element": els[idx] if idx is not None and idx < len(els) else None,
            "confidence": round(conf, 3), "ms": round(ms, 1),
            "escalate": conf < threshold,
            "probabilities": ans.get("probabilities")}



def decide_verify(goal: str, state: dict, threshold: float = 0.6, top: int = 6) -> dict:
    """Deterministic match first, Laya as a cheap verifier — the shape that actually works.

    Choosing among eight page elements was 0.33 accurate; asking Laya a yes/no about one candidate at
    a time turns the task into the form it is good at (noul), and the lexical prefilter supplies the
    candidates for free.
    """
    els = rank(goal, state["elements"], top)
    t0 = time.perf_counter()
    probed = []
    for e in els:
        out = laya({"state": f"Page: {state['title']}\nGoal: {goal}\nElement: {e['text']}",
                    "questions": {"ok": {
                        "type": "noul",
                        "instructions": "Does clicking this element achieve the stated goal?",
                        "criteria": {"false": "this element does something else",
                                     "true": "this element achieves the goal"}}}})
        ans = (out.get("answers") or {}).get("ok", {})
        probs = ans.get("probabilities") or {}
        p_true = probs.get("true", 0.0) if probs else (1.0 if ans.get("noul") else 0.0)
        probed.append((p_true, e))
        if p_true >= threshold:
            break
    ms = (time.perf_counter() - t0) * 1000
    probed.sort(key=lambda x: -x[0])
    best_p, best = probed[0] if probed else (0.0, None)
    try:
        import subprocess, sys as _sys, pathlib as _p
        subprocess.Popen([_sys.executable, str(_p.Path(__file__).with_name("laya_feedback.py")),
                          "log", "--task", "click_target", "--state", f"{goal} :: {state['url']}",
                          "--laya", (best or {}).get("text", "")[:80], "--source", "cua_laya"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    return {"goal": goal, "element": best, "confidence": round(best_p, 3),
            "escalate": best_p < threshold, "ms": round(ms, 1),
            "probed": [{"text": e["text"][:36], "p": round(p, 2)} for p, e in probed]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["state", "plan"])
    ap.add_argument("--url", required=True)
    ap.add_argument("--goal", default="")
    ap.add_argument("--threshold", type=float, default=0.35)
    a = ap.parse_args()
    st = grab_state(a.url)
    if a.cmd == "state":
        print(json.dumps(st, indent=2))
        return 0
    r = decide(a.goal, st, a.threshold)
    print(json.dumps(r, indent=2))
    if r["escalate"]:
        print("\nESCALATE — below the confidence floor; the strong model should decide this step")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
