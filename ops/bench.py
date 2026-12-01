#!/usr/bin/env python3
"""Run the Marqab dialect pack against configured models and archive raw outputs.

Keys are read from the environment; nothing is written to disk except outputs and metadata.
  OPENAI_API_KEY      -> gpt-4o / gpt-5 family
  ANTHROPIC_API_KEY   -> claude
  GOOGLE_API_KEY      -> gemini
  TOGETHER_API_KEY    -> open-weight models (Jais, Fanar, SILMA, Falcon, ALLaM)
  NVIDIA_API_KEY      -> NVIDIA NIM (mistral-large, kimi, glm, gemma, nemotron...)

Usage:
  python3 ops/bench.py --models openai:gpt-5.6 anthropic:claude-opus-5 google:gemini-2.5-pro
  python3 ops/bench.py --models together:inceptionai/Jais-2-70B-Chat --probe najdi-register

Output: ops/bench/runs/<date>/<model-safe>/<probe>.md  (+ results.json)
Scoring is deliberately NOT automated beyond a heuristic flag — a native reviewer scores
from the archived outputs with the rubric in data/probes.json. Publish only reviewed scores.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBES = json.loads((ROOT / "data" / "probes.json").read_text(encoding="utf-8"))["probes"]
RUNS = ROOT / "ops" / "bench" / "runs"


def _load_env() -> None:
    """Load profile .env into os.environ for keys not already set (cron has no shell exports)."""
    for cand in (Path.home() / "euphoria-v2/.hermes/profiles/dialectai/.env",
                 ROOT / ".env"):
        if not cand.exists():
            continue
        for line in cand.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and not os.environ.get(k):
                os.environ[k] = v


_load_env()


def post(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def call(provider: str, model: str, prompt: str) -> str:
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY not set")
        d = post("https://api.openai.com/v1/chat/completions",
                 {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        return d["choices"][0]["message"]["content"]
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")
        d = post("https://api.anthropic.com/v1/messages",
                 {"model": model, "max_tokens": 1024, "temperature": 0,
                  "messages": [{"role": "user", "content": prompt}]},
                 {"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"})
        return "".join(b.get("text", "") for b in d.get("content", []))
    if provider == "google":
        key = os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("GOOGLE_API_KEY not set")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        d = post(url, {"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"temperature": 0}},
                 {"Content-Type": "application/json"})
        return d["candidates"][0]["content"]["parts"][0]["text"]
    if provider == "nvidia":
        key = os.environ.get("NVIDIA_API_KEY")
        if not key:
            raise RuntimeError("NVIDIA_API_KEY not set")
        d = post("https://integrate.api.nvidia.com/v1/chat/completions",
                 {"model": model, "messages": [{"role": "user", "content": prompt}],
                  "temperature": 0, "max_tokens": 900},
                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        return d["choices"][0]["message"]["content"]
    if provider == "together":
        key = os.environ.get("TOGETHER_API_KEY")
        if not key:
            raise RuntimeError("TOGETHER_API_KEY not set")
        d = post("https://api.together.xyz/v1/chat/completions",
                 {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        return d["choices"][0]["message"]["content"]
    raise RuntimeError(f"unknown provider {provider}")


def heuristic_flags(text: str) -> list[str]:
    """Cheap red flags. Not a score — a reviewer aid."""
    flags = []
    if re.search(r"خالص|علشان|دلوقتي|كتير|هلق", text):
        flags.append("egyptian/levantine marker")
    if re.search(r"نود إفادتكم|بناءً على|عليه\s", text):
        flags.append("forbidden MSA connector")
    if re.search(r"المادة\s*\d+|Article\s*\d+", text):
        flags.append("cites a statute (verify or delete)")
    if re.search(r"\d+\s*%", text) and "pricing" in text.lower():
        flags.append("invented percentage risk")
    return flags


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True, help="provider:model")
    ap.add_argument("--probe", default="all")
    args = ap.parse_args()

    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    probes = PROBES if args.probe == "all" else [p for p in PROBES if p["id"] == args.probe]
    results = []
    for spec in args.models:
        provider, model = spec.split(":", 1)
        safe = re.sub(r"[^a-zA-Z0-9._-]", "_", model)
        outdir = RUNS / day / safe
        outdir.mkdir(parents=True, exist_ok=True)
        for p in probes:
            try:
                text = call(provider, model, p["prompt"])
                flags = heuristic_flags(text)
            except Exception as e:  # noqa: BLE001
                text, flags = f"ERROR: {type(e).__name__}: {e}", ["call failed"]
            (outdir / f"{p['id']}.md").write_text(
                f"# {model} — {p['id']}\n\n**Dimension:** {p['dimension']}\n\n"
                f"## Prompt\n\n{p['prompt']}\n\n## Output\n\n{text}\n\n"
                f"## Reviewer checklist\n\n- PASS IF: {p['pass_if']}\n- FAIL IF: {p['fail_if']}\n"
                f"- heuristic flags: {flags or 'none'}\n- score (wrong/off/acceptable/native): ____\n",
                encoding="utf-8")
            results.append({"model": spec, "probe": p["id"], "flags": flags})
            print(f"{model:32} {p['id']:20} {'FLAG: ' + ','.join(flags) if flags else 'clean'}")
    (RUNS / day / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(results)} outputs -> {RUNS / day}")
    print("A native reviewer scores these with the rubric, then the score goes into data/tools.json as status=verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
