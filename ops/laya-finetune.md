# Laya fine-tune: what stands between today and a better model

> **Ownership, 2026-12-04 (Founder ruling, recorded after both group chats):** the fine-tune run is
> the **default seat's**. This seat's daily microtask (`fc91f6fad319`) is paused for that reason; the
> 10-minute health guard (`59b0f0567b15`) stays, because the server is what both seats consume. This
> file stays as the shared evidence and acceptance gate, not as this seat's plan of record.

Laya answers **choice / score / noul**. It does not write prose. Improving it is a supervised
decision task, not an instruction-tuning task, and that changes the whole plan.

## What is true right now (measured)

| Fact | Value | Where |
|---|---|---|
| Laya serving | up, `device: cuda` | `python3 ops/laya.py health` |
| Base accuracy, 5-way reply intent | 0.62 | `python3 ops/laya_eval.py` |
| Base accuracy, 3-way voice | 0.50 | same |
| Labelled decisions in our possession | **68** | `python3 ops/laya_dataset.py --stats` |
| Training code in the installed package | **none** | `.venv-laya/lib/python3.12/site-packages/laya/` has no `train`, `sft`, `finetune` module and no `laya-train` entry point |
| Kaggle CLI | **installed, not on PATH** | `/home/euphoria/.venv-ops/bin/kaggle` (2.2.4) |
| Kaggle credential | **present since 2026-12-02** | `/home/euphoria/.kaggle/access_token` (mode 600) |
| Kaggle kernel | **live, private, GPU** | `raqeebsyed/laya-finetune-euphoria-ops`, T4, datasets `euphoria-laya-rung1` + `euphoria-ops-taste-pairs` |
| Last run | **ran, result invalid** | `data/laya/out/rung2b`, before 0.675, after 1.0, ECE 0.045, but 42.2% train/held-out overlap |

## The three real blockers

1. **The installed package is inference-only.** Fine-tuning needs the upstream training code
   (`convaiinnovations/laya` repo, or the typed-decisions head configuration if the task is
   head-only). Without it there is nothing on this host that can produce a new checkpoint.
2. **68 rows is not a dataset.** At 0.62 accuracy on 8 samples, the honest read is that the model
   is guessing well rather than reasoning. A fine-tune needs ~200+ rows per task with ≥30 per class,
   or the result will be a model that memorises 68 answers and generalises worse than the base.
3. **The lane is wired and already ran; the result was contaminated.** The kernel, the credential and
   the artifact pull all exist (see the table above). What failed was the data: 42.2% of the held-out
   rows were also in training, so the reported 1.0 is memorisation. The blocker is label quality and
   leakage, not access.

## The order that actually works

1. **Grow the labelled set first, in the product, not in a notebook.** Every real reply, every post,
   every sponsor qualification becomes a labelled row. At 5 replies/day and 2 posts/day, 200 rows
   per task is roughly 6–8 weeks of ordinary operation — or days if we label the benchmark runs we
   already hold (they are hundreds of model answers to the same Saudi dialect prompts).
2. **Label the bench runs.** `ops/bench/runs/` already contains model answers across Najdi, Hijazi,
   Khaliji and Saudi-context prompts. Labelling those gives thousands of rows for a
   *dialect-quality* head — the task where a decision model is most valuable to Ayar.
3. **Fetch the upstream training code** and pin it to the same revision as the checkpoint
   (`44240c3b14f06c5559c20adeb61eb6aa89fa2007`, reported by `/health`).
4. **Fine-tune on Kaggle** once 1–3 exist: dataset pushed, LoRA or head-only, small learning rate,
   held-out validation that is the SAME `laya_eval.py` set so the comparison is apples to apples.
5. **Ship only on a measured win.** A checkpoint replaces the base only if accuracy on the held-out
   set beats 0.62 by a margin bigger than run-to-run noise, and the calibration warning disappears.
6. **Record the number.** Any new model version gets its accuracy written into `ops/laya.md`, because
   a decision model quoting a number it did not measure is the exact failure this project exists to
   avoid.

## What I need from the founder

- **Nothing on credentials.** The Kaggle token has been held since 2026-12-02 at
  `/home/euphoria/.kaggle/access_token`, and the CLI is installed. Any future session that reports
  Kaggle as unavailable has checked PATH instead of the disk.
- A ruling on whether we may label and use the bench runs as training data. They are model outputs we
  already publish, and labelling them is the difference between 68 rows and thousands, but it is a
  data decision, not mine.

## Not doing

- **Gemma 4.** Not used, not planned, not in any lane. It appears in Ayar only as a benchmark
  subject in `data/tools.json` and in old run folders — i.e. as a thing we test, never as a model
  we run.

## Three Laya surfaces on this host — keep them separate

| Surface | Port | Checkpoints | Owner |
|---|---|---|---|
| **The one Laya server** | **8020** | `typed-decisions` + `english` + `multilingual` — one process, serves both `/decide` (LeadJin) and `/v1/systemone` (Ayar) | `laya-decide.service` → `laya_unified.py`; restarted by `laya_guard.sh`, never launched twice |
| CashFlowEngine approval screen | 8011 | not a model server | unrelated |

Ayar's head is trained on its **own** dataset and never on LeadJin's:

| Artifact | Ref |
|---|---|
| Training data | `raqeebsyed/ayar-laya-decisions` (built by `ops/laya_dataset.py`) |
| Kernel | `raqeebsyed/ayar-laya-head` (GPU, private) |
| Training code | `laya-train` from the `NandhaKishorM/laya` fork — the published wheel is inference-only |
| Gate | held-out accuracy must rise **and** calibration temperature must land inside (0.5, 5) |

The gate is not decoration: the base checkpoint ships invalid temperatures, which is exactly why the
confidence gauge reads 0.4 whether the answer is right or wrong. A head that improves accuracy while
leaving the gauge broken is not shippable.

## Adopting a head into the live server

1. Publish the checkpoint as a Kaggle dataset (never as a kernel output only — kernel outputs vanish).
2. Pull it to `~/ayar/models/<name>/`.
3. Point the 8020 server at it (`LAYA_CHECKPOINT` / the serve flag for a local path) and restart.
4. Re-run `ops/laya_eval.py` **locally**; adopt only if accuracy beats the base's 0.62 by more than
   run noise, and write the new number into `ops/laya.md`.

## The gate that was missing: leakage

Before any accuracy number is believed, run `python3 ops/laya_overlap_check.py`. It compares the
held-out rows against the training rows by content and prints the majority-class baseline.

Measured on the earlier Euphoria set (`euphoria-ops-taste-pairs`):

| Check | Value | Meaning |
|---|---|---|
| held-out rows also present in train | **42.2%** | contamination |
| majority-class baseline on held-out | **81.25%** (always answer "new") | trivial floor |
| reported "before" accuracy | 0.675 | **below the trivial floor** |
| reported "after" accuracy | 1.0 | impossible without leakage |

So the earlier run's `after = 1.0` is not a fine-tune result; it is the model recognising rows it was
trained on. Any head whose evaluation set overlaps its training set is unmeasured, however good the
number looks.

**Rule:** a checkpoint is accepted only when (1) zero content overlap between train and held-out,
(2) accuracy beats the majority baseline by a real margin, and (3) the calibration temperature lands
inside (0.5, 5). Two out of three is a rejection.

## Leak-free split artifact (built 2026-12-03)

`python3 ops/laya_dedup_split.py` pools the four taste files (367 + 447 + 80 + 112 = 1,006 rows),
drops exact duplicate states (448 removed), then splits the remaining 558 at a fixed seed,
stratified by the expected pick.

| Output | Value |
|---|---|
| `data/laya/split_v2/train.jsonl` | 446 rows, new 372 / old 74 |
| `data/laya/split_v2/heldout.jsonl` | 112 rows, new 93 / old 19 |
| held-out states also in train | **0** |
| report | `data/laya/split_v2/split_report.json` |

This is a local artifact. No Kaggle dataset was pushed and no training was started: the dataset push
and the labelling of bench runs still need the Founder's data ruling. Producing a calibration on the
held-out set is offline and zero spend; adopting a head is not, and stays behind the gate above.


## Run 2026-12-08 — splitv2 (leak-free), Kaggle T4

Kernel `raqeebsyed/laya-splitv2-train` v4, dataset `euphoria-laya-splitv2`
(train 446 / heldout 112, exact-state overlap 0). Base rung-1.

| run | before | after | majority baseline | temperature | gate |
|---|---|---|---|---|---|
| B1 (8 epochs) | 0.7143 | 0.9911 | 0.8304 | 0.5 (floor) | REJECT — temperature not strictly inside (0.5, 5) |
| B2 (4 epochs) | 0.7143 | 0.9018 | 0.8304 | 0.5 (floor) | REJECT — same boundary |

Accuracy beats the trivial floor by a real margin on both; both calibration
temperatures floor at exactly 0.5. Per the written gate that is a rejection
(two of three is a rejection). Nothing deployed; the 8020 server untouched.
Evidence: `data/laya/out/splitv2/RESULT.md`, checkpoints in
`data/laya/out/splitv2-pull/splitv2-b{1,2}/`. Awaiting Founder ruling: accept
0.5 as inside the gate, or retrain aimed at the temperature.

**Correction 2026-12-08 (Founder):** the (0.5, 5) temperature boundary was never
set by the Founder. It was written by an agent seat into the kernel's gauge check
and repeated here. The splitv2 runs above therefore do NOT fail a Founder gate on
temperature: measured state is accuracy 0.9911 / 0.9018 vs majority baseline
0.8304 with zero exact-state overlap, and calibration temperature floored at the
optimizer's 0.5 on both runs. Whether a floored temperature is acceptable is an
open Founder ruling; deployment remains blocked by the standing
nothing-effects-the-server order until he rules.
