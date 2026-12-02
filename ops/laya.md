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

## The standing rule — Laya everywhere it can help

Founder directive, 2026-12-02: Laya is part of the business, used wherever a decision is cheap and
fast, and trained daily.

Where it is wired today:

| Surface | Role | Honesty note |
|---|---|---|
| Inbox (`ops/mail.py inbox`) | hints the intent of each new message | measured 0.62 — a hint, never a verdict |
| Both posters (LinkedIn, X) | voice gate before publish | measured 0.50 — advisory flag, never a silent block |
| Computer use (`ops/cua_laya.py`) | tie-breaker after the deterministic prefilter | alone it is 0.33; escalates under 0.6 |
| Sponsor list | pre-sort before a human or strong model looks | sorting only |
| Daily microtask (22:30) | log → compact → publish → fine-tune | gate: no leakage, beats majority baseline, temp in (0.5,5) |

## The flywheel

Every call writes a row to `data/laya/feedback.jsonl` with what Laya answered. When the outcome is
known — the click worked, the reply really was a "not now", the strong model disagreed — the truth is
appended to that row. `compact` turns each confirmed pair into a training row, the daily job versions
the dataset on Kaggle, and the kernel runs when a task clears 200 rows and 30 per class.

A wrong answer with a known truth is the most valuable row in the set. That is why the log records the
wrong ones instead of hiding them.

## Fixed 2026-12-03 — the flywheel was judging HTML

Measured before the fix: 187 logged rows, **128 of them asking Laya what a `<!DOCTYPE html>` document
means**, because `ops/mail.py` handed the raw HTML part straight to `classify_reply`. Laya's answer was
in fact being recorded every time (`laya` is non-empty on all 187 rows); what was wrong was the *state*.

Now `ops/laya.py` exposes `plain()`, which strips script/style/head, tags, entities and cut-off markup
and caps the state at 900 characters, and both `classify_reply` and `ops/mail.py` send that instead.
Evidence: `python3 ops/verify_laya_logging.py` → an HTML mail now logs
`state: 'We are not in a position to sponsor anything this quarter...'`, `laya: not now (0.37)`,
`html_state: False`.

Still missing (the next real step): nothing writes the **truth** — `answer` and `verdict` stay empty
until an outcome is appended with `python3 ops/laya_feedback.py verdict --id <row> --answer <label>`.
Until the reply is read and the row labelled, `compact` has nothing to emit and no fine-tune can run.
