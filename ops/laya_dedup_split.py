"""Build a leak-free, stratified train/heldout split for the Laya taste corpus.

Inputs (read-only): data/laya/taste/{train_sub367,train,heldout80,eval}.jsonl
Outputs (new):      data/laya/split_v2/{train,heldout}.jsonl + split_report.json

The last Kaggle run leaked because 81 of 192 heldout rows already sat in the
train pool (42.2 percent). This rebuilds the pool, removes exact duplicate
states, then splits deterministically and stratified by the expected pick.
It writes no Kaggle dataset and spends nothing.
"""
import json
import pathlib
import random
import hashlib
from collections import Counter

BASE = pathlib.Path("/home/euphoria/ayar/data/laya/taste")
OUT = pathlib.Path("/home/euphoria/ayar/data/laya/split_v2")
INPUTS = ["train_sub367.jsonl", "train.jsonl", "heldout80.jsonl", "eval.jsonl"]
SEED = 20261203
HELDOUT_FRACTION = 0.20


def state_of(row):
    value = row.get("state") or row.get("input") or ""
    if not isinstance(value, str):
        value = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return " ".join(value.split()).strip().lower()


def label_of(row):
    expected = row.get("expected")
    if isinstance(expected, dict):
        pick = expected.get("pick")
        if isinstance(pick, dict):
            return str(pick.get("answer") or pick.get("value") or "unknown")
        if pick is not None:
            return str(pick)
    answer = row.get("answer")
    return str(answer) if answer is not None else "unknown"


rows, per_file, dup_in_pool = [], {}, 0
seen = set()
for name in INPUTS:
    path = BASE / name
    if not path.exists():
        per_file[name] = 0
        continue
    batch = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    per_file[name] = len(batch)
    for row in batch:
        key = state_of(row) + "\x1f" + label_of(row)
        if key in seen:
            dup_in_pool += 1
            continue
        seen.add(key)
        rows.append(row)

rng = random.Random(SEED)
by_label = {}
for row in rows:
    by_label.setdefault(label_of(row), []).append(row)

train, heldout = [], []
for label, group in sorted(by_label.items()):
    group = list(group)
    rng.shuffle(group)
    take = max(1, round(len(group) * HELDOUT_FRACTION)) if len(group) > 1 else 0
    heldout.extend(group[:take])
    train.extend(group[take:])

rng.shuffle(train)
rng.shuffle(heldout)

train_keys = {state_of(r) for r in train}
leak = sum(1 for r in heldout if state_of(r) in train_keys)

OUT.mkdir(parents=True, exist_ok=True)
for name, data in (("train.jsonl", train), ("heldout.jsonl", heldout)):
    with (OUT / name).open("w") as handle:
        for row in data:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

report = {
    "built_on": "2026-12-03",
    "seed": SEED,
    "inputs": per_file,
    "duplicates_removed_in_pool": dup_in_pool,
    "pool_rows": len(rows),
    "train_rows": len(train),
    "heldout_rows": len(heldout),
    "state_overlap_heldout_in_train": leak,
    "train_label_distribution": dict(sorted(Counter(label_of(r) for r in train).items())),
    "heldout_label_distribution": dict(sorted(Counter(label_of(r) for r in heldout).items())),
    "note": "Local artifact only. No Kaggle dataset was pushed and no training was started.",
}
(OUT / "split_report.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
print("sha256 train", hashlib.sha256((OUT / "train.jsonl").read_bytes()).hexdigest()[:16])
print("sha256 heldout", hashlib.sha256((OUT / "heldout.jsonl").read_bytes()).hexdigest()[:16])
if leak:
    raise SystemExit("LEAK DETECTED: " + str(leak))
