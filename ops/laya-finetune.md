# Laya fine-tune: what stands between today and a better model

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
| Kaggle CLI / token on this host | **absent** | `command -v kaggle` → nothing, `~/.kaggle/kaggle.json` → nothing |

## The three real blockers

1. **The installed package is inference-only.** Fine-tuning needs the upstream training code
   (`convaiinnovations/laya` repo, or the typed-decisions head configuration if the task is
   head-only). Without it there is nothing on this host that can produce a new checkpoint.
2. **68 rows is not a dataset.** At 0.62 accuracy on 8 samples, the honest read is that the model
   is guessing well rather than reasoning. A fine-tune needs ~200+ rows per task with ≥30 per class,
   or the result will be a model that memorises 68 answers and generalises worse than the base.
3. **Kaggle is not wired.** No CLI, no API token. A Kaggle GPU run also needs the dataset pushed
   there and the trained artifact pulled back.

## The order that actually works

1. **Grow the labelled set first, in the product, not in a notebook.** Every real reply, every post,
   every sponsor qualification becomes a labelled row. At 5 replies/day and 2 posts/day, 200 rows
   per task is roughly 6–8 weeks of ordinary operation — or days if we label the benchmark runs we
   already hold (they are hundreds of model answers to the same Saudi dialect prompts).
2. **Label the bench runs.** `ops/bench/runs/` already contains model answers across Najdi, Hijazi,
   Khaliji and Saudi-context prompts. Labelling those gives thousands of rows for a
   *dialect-quality* head — the task where a decision model is most valuable to Marqab.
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

- A Kaggle API token (`~/.kaggle/kaggle.json`) or permission to create one, and confirmation the
  Kaggle account may host the training data (it contains prospect and reply text).
- A ruling on whether we may label and use the bench runs as training data — they are model outputs
  we already publish, so the answer is probably yes, but it is a data decision, not mine.

## Not doing

- **Gemma 4.** Not used, not planned, not in any lane. It appears in Marqab only as a benchmark
  subject in `data/tools.json` and in old run folders — i.e. as a thing we test, never as a model
  we run.
