#!/usr/bin/env python3
"""Publish the current labelled set to Kaggle and, when it is trainable, fire the training kernel.

Runs inside the daily Laya microtask. Prints one line per action taken and stays quiet otherwise.

  python3 ops/laya_push.py            # dataset version if the row count moved
  python3 ops/laya_push.py --force    # push even if the count is unchanged
  python3 ops/laya_push.py --train    # also push the training kernel
"""
from __future__ import annotations
import argparse, json, os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGE = ROOT / "data" / "laya" / "kaggle_marqab"
BUILD = ROOT / "data" / "laya" / "build"
STATE = ROOT / "data" / "laya" / "push_state.json"
KAGGLE = pathlib.Path.home() / "marqab" / ".venv-kaggle" / "bin" / "kaggle"
DATASET = "raqeebsyed/marqab-laya-decisions"
KERNEL_DIR = ROOT / "data" / "laya" / "kernel_marqab"


def env() -> dict:
    e = dict(os.environ)
    token = pathlib.Path.home() / ".kaggle" / "access_token"
    if token.exists():
        e["KAGGLE_API_TOKEN"] = token.read_text().strip()
    return e


def rows(p: pathlib.Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--train", action="store_true")
    a = ap.parse_args()

    # merge the hand-built split with everything confirmed by feedback
    train = rows(BUILD / "train.jsonl") + rows(BUILD / "feedback_train.jsonl")
    val = rows(BUILD / "val.jsonl")
    if not train:
        print("nothing to publish — build/train.jsonl is empty")
        return 0

    STAGE.mkdir(parents=True, exist_ok=True)
    (STAGE / "train.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in train) + "\n")
    (STAGE / "val.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in val) + "\n")
    meta = {"title": "Marqab Laya Decisions", "id": DATASET, "licenses": [{"name": "CC0-1.0"}],
            "description": "Labelled decision rows for Marqab's own Laya head: voice, reply intent, "
                           "click targets. Grown by ops/laya_feedback.py from confirmed outcomes."}
    (STAGE / "dataset-metadata.json").write_text(json.dumps(meta, indent=2))

    prev = json.loads(STATE.read_text()) if STATE.exists() else {}
    if not a.force and prev.get("train_rows") == len(train):
        print(f"dataset unchanged ({len(train)} train / {len(val)} val) — no new version")
        return 0

    note = f"{len(train)} train / {len(val)} val rows"
    r = subprocess.run([str(KAGGLE), "datasets", "version", "-p", str(STAGE), "-m", note, "--dir-mode", "skip"],
                       env=env(), capture_output=True, text=True, timeout=600)
    ok = r.returncode == 0
    print(("dataset versioned: " if ok else "dataset push FAILED: ") + note +
          ("" if ok else f" — {(r.stderr or r.stdout).strip()[:140]}"))
    if ok:
        STATE.write_text(json.dumps({"train_rows": len(train), "val_rows": len(val),
                                     "at": __import__("datetime").datetime.now().isoformat(timespec="seconds")}))

    if a.train and ok:
        k = subprocess.run([str(KAGGLE), "kernels", "push", "-p", str(KERNEL_DIR)],
                           env=env(), capture_output=True, text=True, timeout=600)
        print(("kernel pushed for a fresh run" if k.returncode == 0 else
               f"kernel push FAILED — {(k.stderr or k.stdout).strip()[:140]}"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
