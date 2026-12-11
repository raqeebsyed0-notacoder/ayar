#!/usr/bin/env python3
"""Laya client — the local decision model that answers choice / score / noul.

Laya (convaiinnovations/laya) runs on this host at 127.0.0.1:8020 and speaks the TypeSafe Jev
``/v1/systemone`` wire protocol, so anything written for Jev works unchanged. It is not a chat
model: it does not write prose. It decides. That is what makes it cheap enough to call on every
message, every draft and every classification.

  python3 ops/laya.py health
  python3 ops/laya.py reply "A sponsor replied: we only work with established media, sorry."
  python3 ops/laya.py choice --state "..." --instructions "Is this on-voice for Ayar?" \
      --options "yes, on-voice|no, hyped|no, vague"
  python3 ops/laya.py score --state "..." --instructions "How likely is this company to sponsor an Arabic AI bench?" --min 0 --max 10
  python3 ops/laya.py noul --state "..." --instructions "Is this message a hard refusal?"
"""
from __future__ import annotations
import argparse, json, os, pathlib, sys, urllib.error, urllib.request

BASE = os.environ.get("LAYA_URL", "http://127.0.0.1:8020")
KEY = os.environ.get("LAYA_API_KEY", "")


def post(path: str, payload: dict, timeout: int = 60) -> dict:
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    if KEY:
        req.add_header("Authorization", "Bearer " + KEY)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}", "detail": e.read().decode()[:300]}
    except Exception as e:
        return {"error": str(e)[:200]}


def health() -> dict:
    try:
        with urllib.request.urlopen(BASE + "/health", timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"status": "down", "error": str(e)[:120]}


def ask(state: str, questions: dict) -> dict:
    out = post("/v1/systemone", {"state": state, "questions": questions})
    return out


REPLY_INTENTS = ["positive interest", "asks a question", "not now", "stop contacting",
                 "wrong person"]


def plain(text: str, limit: int = 900) -> str:
    """Turn a mail body into the sentence Laya should judge.

    Mail arrives as HTML often enough that 128 of the first 187 logged rows were asking Laya
    what a `<!DOCTYPE html>` document means. Strip tags, scripts, styles and entities before
    the state reaches the model, and never send more than a few paragraphs.
    """
    import re
    t = text or ""
    if "<" in t and ">" in t:
        t = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", t)
        t = re.sub(r"(?is)<!--.*?-->", " ", t)
        t = re.sub(r"(?s)<[^>]{1,400}>", " ", t)
    import html as _html
    t = _html.unescape(t)
    t = re.sub(r"<[^>]*$", " ", t)          # a cut-off tag at the tail
    t = re.sub(r"^<[^>]*>?", " ", t) if t.startswith("<") else t   # a cut-off tag at the head
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t[:limit]


def _log(task: str, state: str, laya_answer: str, source: str = "",
         direction: str = "", meta: dict | None = None, sync: bool = False) -> None:
    """Record the call. The truth arrives later, from an outcome — never guessed here.

    `direction` and `meta` are captured by the caller from the transport (folder, headers)
    at write time. They are never inferred from the text later. `sync` waits for the row to
    land, for a caller that reports straight after (the mailbox ingest does).
    """
    try:
        import subprocess, sys
        argv = [sys.executable, str(pathlib.Path(__file__).with_name("laya_feedback.py")),
                "log", "--task", task, "--state", state[:600],
                "--laya", str(laya_answer), "--source", source or "laya.py"]
        if direction:
            argv += ["--direction", direction]
        for key in ("folder", "message_id", "thread_id", "from_addr", "subject"):
            value = (meta or {}).get(key)
            if value:
                argv += ["--" + key.replace("_", "-"), str(value)[:200]]
        if (meta or {}).get("uid"):
            argv += ["--uid", str(meta["uid"])]
        if sync:
            subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        else:
            subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def classify_reply(text: str, direction: str = "", meta: dict | None = None,
                   sync: bool = False) -> dict:
    """Classify the reply and record the call with its direction and message identifiers."""
    state = plain(text)
    r = ask(state, {"intent": {"type": "choice",
                              "instructions": "What is the intent of this reply from a prospect?",
                              "criteria": REPLY_INTENTS}})
    a = (r.get("answers") or {}).get("intent", {})
    res = {"intent": a.get("choice"), "confidence": a.get("answer_confidence"),
           "probabilities": a.get("probabilities"), "model": r.get("model"),
           "direction": direction or None}
    if res["intent"]:
        _log("reply_intent", state, res["intent"], direction=direction, meta=meta, sync=sync)
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["health", "reply", "choice", "score", "noul", "raw"])
    ap.add_argument("state", nargs="?", default="")
    ap.add_argument("--state", dest="state_opt", default="")
    ap.add_argument("--instructions", default="")
    ap.add_argument("--options", default="")
    ap.add_argument("--min", type=float, default=0.0)
    ap.add_argument("--max", type=float, default=1.0)
    ap.add_argument("--json", action="store_true")
    # Direction and identity are supplied by the caller that read the message, never guessed here.
    ap.add_argument("--direction", default="", choices=["", "inbound", "outbound", "machine"])
    ap.add_argument("--folder", default="")
    ap.add_argument("--message-id", dest="message_id", default="")
    ap.add_argument("--thread-id", dest="thread_id", default="")
    ap.add_argument("--from-addr", dest="from_addr", default="")
    ap.add_argument("--uid", default="")
    a = ap.parse_args()
    state = a.state_opt or a.state

    if a.cmd == "health":
        h = health()
        print(json.dumps(h, indent=2)[:600] if a.json else
              f"laya {h.get('status')} · device {h.get('device')} · loaded {','.join(h.get('loaded') or [])}")
        return 0 if h.get("status") == "ok" else 1

    if a.cmd == "reply":
        meta = {"folder": a.folder, "message_id": a.message_id, "thread_id": a.thread_id,
                "from_addr": a.from_addr, "uid": a.uid}
        r = classify_reply(state, direction=a.direction, meta=meta)
        print(json.dumps(r, indent=2) if a.json else
              f"{r['intent']}  ({r['confidence']:.2f})" if r.get("intent") else json.dumps(r))
        return 0

    if a.cmd == "choice":
        opts = [o.strip() for o in a.options.split("|") if o.strip()]
        r = ask(state, {"q": {"type": "choice", "instructions": a.instructions, "criteria": opts}})
        ans = (r.get("answers") or {}).get("q", {})
        print(json.dumps(ans, indent=2) if a.json else
              f"{ans.get('choice')}  ({ans.get('answer_confidence', 0):.2f})")
        return 0

    if a.cmd == "score":
        r = ask(state, {"q": {"type": "score", "instructions": a.instructions,
                              "min": a.min, "max": a.max}})
        ans = (r.get("answers") or {}).get("q", {})
        print(json.dumps(ans, indent=2) if a.json else str(ans.get("score")))
        return 0

    if a.cmd == "noul":
        r = ask(state, {"q": {"type": "noul", "instructions": a.instructions}})
        ans = (r.get("answers") or {}).get("q", {})
        print(json.dumps(ans, indent=2) if a.json else
              f"{ans.get('noul')}  ({ans.get('answer_confidence', 0):.2f})")
        return 0

    r = post("/v1/systemone", json.loads(state))
    print(json.dumps(r, indent=2)[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
