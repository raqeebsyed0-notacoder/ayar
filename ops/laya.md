# Laya — the local decision model

Laya (`convaiinnovations/laya`) runs on this host and answers **choice / score / noul**. It does not
write prose. It speaks the TypeSafe **Jev** `/v1/systemone` wire protocol, so any Jev client or skill
works unchanged — Jev and Laya share the same decision contract, which is why one client covers both.

## Running it

| | |
|---|---|
| Endpoint | `http://127.0.0.1:8010` (`LAYA_PORT`, `LAYA_HOST`) |
| Health | `GET /health` → status, loaded checkpoints, **device** |
| Decide | `POST /v1/systemone` with `{state, questions}` |
| Batch | `POST /v1/systemone/batch` |
| Code | `/home/euphoria/euphoria-v2/.venv-laya/bin/laya-serve` |
| Weights | `~/.cache/huggingface/hub/models--convaiinnovations--laya` (2.5 GB, english + multilingual) |
| Guard | `laya_guard.sh`, every 10 min — silent while healthy, restarts it if `/health` fails |
| Log | `ops/state/laya.log` |

Question shape — the field that trips people up is `questions` being a **dict of questions**, not a list,
and `instructions` being mandatory:

```json
{"state": "...",
 "questions": {"intent": {"type": "choice",
                          "instructions": "What does the sender want next?",
                          "criteria": ["they want more detail", "they asked a question", "not this quarter"]}}}
```

`score` takes `criteria` as a list of level descriptions (max 32 levels), `noul` takes an optional
`{false, true}` criteria dict.

## What it is good at, measured, not assumed

`python3 ops/laya_eval.py` runs a labelled set through two phrasings:

| Task | Accuracy | Mean confidence |
|---|---|---|
| 5-way reply intent, phrasing v1 | **0.62** | 0.36 |
| 5-way reply intent, phrasing v2 | 0.38 | 0.37 |
| 3-way voice check (on-voice / hyped / vague) | 0.50 | 0.49 |
| decomposed noul-then-choice pipeline | 0.12 | — |

So: **above chance, below trustworthy** for an autonomous decision. Confidence lands around 0.4 even
when it is wrong, which is the dangerous part — a 0.4 that reads like a 0.9.

## Where it is used anyway

Only where an error is cheap and a fast sort is valuable:

- **Pre-sorting** the 57 targets before a human or the strong model looks at them.
- **Coarse flags** ("this might be a stop") that send a message to review, never to the bin.
- Anything needing a real judgement, a written reply, or a final answer: **not Laya**.

The rule that keeps this honest: a decision from Laya is a signal with a measured accuracy attached,
never a verdict. If its number is quoted anywhere, the accuracy above comes with it.

## GPU note

It prefers CUDA (`/health` reports the actual device). On a 10 GB card already shared with other
models it silently falls back to CPU and gets ~10-15x slower rather than failing — check
`device` and `cpu_fallbacks` in `/health` before blaming latency on the model.
