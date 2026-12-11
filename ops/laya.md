# Laya — the local decision model

Laya (`convaiinnovations/laya`) runs on this host and answers **choice / score / noul**. It does not
write prose. It speaks the TypeSafe **Jev** `/v1/systemone` wire protocol, so any Jev client or skill
works unchanged — Jev and Laya share the same decision contract, which is why one client covers both.

## Running it

| | |
|---|---|
| Endpoint | `http://127.0.0.1:8020` (`LAYA_PORT`, `LAYA_HOST`) |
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

## Truth source rule (2026-12-11)

The loop uses **observed outcome** as the truth source — `decided_by: outcome` — recorded when a
prospect's actual reply behaviour is known (response, click, "remove me", etc.). Each verdict
appends a `source` field set to either `"observed_outcome"` or `"strong_model"`, so a future
calibration can read observed and judged rows separately. No verdict is invented: a row without
a real observation or a real model judgement stays unlabelled.

**Before this rule change:** all rows had `answer: ""` and `source: "laya.py"` — the loop recorded
what Laya answered but never what was correct, so the loop could not learn.

**After this rule change:** the `verdict` command records `answer` and `source` on each row.
Running `python3 ops/laya_feedback.py verdict --id <row-id> --answer <label> --source
observed_outcome` labels one row; the labelled count in `stats` and the compacted build file
both increase. The choice of `observed_outcome` as the default truth source is stated in
`work/ops/reports/` and in the loop's own docstring.

## Marketplace plugins that speak this protocol (checked 2026-12-03)

`hermes plugins search jev` returns 45 community plugins; the ones that matter here:

| Plugin | What it is | Fit for Ayar |
|---|---|---|
| **`system-one`** (salismt) | Provider-neutral System One client: one `system_one` tool for noul / choice / score / extraction, per-model limits checked first, total/daily/per-call spend caps from a local ledger, bundled skill on writing questions. Explicitly supports **Laya in Ollama** and "any endpoint that implements the System One contract". | **Best fit.** Our Laya at `127.0.0.1:8020` is exactly that contract, so it becomes a typed tool with caps instead of the hand-rolled client, for every profile. Self-hosted = free. |
| `nerve` (keeltrace) | Supervisory nervous system: Jev/Laya/OpenJev/SystemOne/D1 backends, kanban supervision, context governance. | Laya is a supported local backend, but the default sends every turn's prompt to **hosted** Jev on your key — spends credits per turn. Hold until revenue. |
| `jev-judge` (DoGMaTiiC) | Pre-tool gate on terminal/write_file/patch, shadow by default. | Sends redacted tool args to TypeSafe/OpenRouter → a cloud call per judged tool use. Not under zero-spend. |
| `rails` (grimmjoww) | Local d1-3B guardrail on 127.0.0.1, holds money/email actions until authorized. | Local-only and no third-party calls, but wants its own 3B server on a card already shared. Optional later. |
| `receipt-printer` | Completion receipts from observed tool history (local; Jev off by default). | Interesting for "proof" reporting; not a Laya consumer. |

Rule of record: a plugin that calls a hosted decision model spends money on every turn, and a
plugin that decides silently violates "a signal with its accuracy attached". `system-one` against
our own endpoint is the only one that satisfies both.

## Installed 2026-12-03 — `system-one` v0.4.1, pointed at our own Laya

`hermes -p dialectai plugins install system-one --ref 9a48299c73db92e7cb175b23af24dc4315afd49a`
→ plugin at `.hermes/profiles/dialectai/plugins/system-one`, validated (`plugins validate <dir>`:
security scan safe, no core override, isolation host), enabled in `plugins.enabled`.

Settings (written through `atomic_config_write`, `ops/wire_system_one.py`):

| key | value | why |
|---|---|---|
| `provider` | `local` | a self-hosted System One server, not Ollama's 11434 |
| `base_url` | `http://127.0.0.1:8020` | our Laya |
| `model_name` | `laya` | |
| `usd_per_mtok` | `0` | it runs on this host |
| `total/daily/per_call_cap_usd` | `-1` | the plugin reads **0 as "block every call"**; local calls cost nothing so there is nothing to cap |
| `allow_provider_override` | `false` | a call never silently leaves the host |
| `log_payloads` | `false` | the state may hold client mail |

Live proof (`python3 ops/probe_system_one.py`, the plugin's own client against our endpoint):

```
noul  → {"hard_stop": 0.8}          usd 0.0
choice→ {"intent": {"choice": "not now", "probabilities": {not now 0.371, stop contacting 0.316, ...}}}
ledger → written
```

Note: `system_one` becomes a callable tool in sessions started after the plugin was enabled; a session
already running keeps the tool list it started with.

Still true: the plugin does not train anything. It is a typed client with caps — the fine-tune gate
(200 rows/task, 30 per class) is unchanged and unmet.

## Splitv2-B1 deployed 2026-12-08 (Founder: act freely)

- Checkpoint: Kaggle fine-tune `raqeebsyed/laya-splitv2-train` v4, B1 (8 epochs, rlcd),
  trained on leak-free split-v2 (446 train / 112 heldout, zero exact-state overlap).
- Held-out: before 0.7143 -> after 0.9911 (majority baseline 0.8304). Calibration
  temperature fitted at 0.5 (optimizer floor) on both B1 and the 4-epoch B2 (0.9018).
- Staging check (port 8021): intent + voice identical to the then-live checkpoint.
- Deployed via systemd drop-in `laya-decide.service.d/checkpoint.conf`
  (LAYA_EXTRA_MODELS typed-decisions -> ~/ayar/models/splitv2-b1), service restarted.
- Post-flip live eval (ops/laya_eval.py): voice 0.50 — unchanged. Rollback: remove
  the drop-in, daemon-reload, restart.
