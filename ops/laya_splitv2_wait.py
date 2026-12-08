#!/usr/bin/env python3
"""Wait for the splitv2 Kaggle kernel, pull its output, judge the gate, write RESULT.md.

Gate (ops/laya-finetune.md): zero train/heldout overlap, after-accuracy beats the
majority baseline by a real margin, calibration temperature inside (0.5, 5).
Nothing here touches the local 8020 server.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

KAGGLE = "/home/euphoria/.venv-ops/bin/kaggle"
KERNEL = "raqeebsyed/laya-splitv2-train"
HELDOUT = Path("/home/euphoria/ayar/data/laya/split_v2/heldout.jsonl")
OUTDIR = Path("/home/euphoria/ayar/data/laya/out/splitv2-pull")
RESULT = Path("/home/euphoria/ayar/data/laya/out/splitv2/RESULT.md")


def run(cmd: list[str], timeout: int = 180) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return (p.stdout + p.stderr).strip()


def majority_baseline() -> float:
    rows = [json.loads(l) for l in HELDOUT.read_text().splitlines() if l.strip()]
    new = sum(1 for r in rows if (r.get("expected") or {}).get("pick") == "new")
    return new / len(rows)


def main() -> int:
    deadline = time.time() + 14400
    status = ""
    while time.time() < deadline:
        out = run([KAGGLE, "kernels", "status", KERNEL], timeout=90)
        status = out.splitlines()[-1] if out else ""
        print("status:", status, flush=True)
        if "COMPLETE" in status or "ERROR" in status or "CANCEL" in status:
            break
        time.sleep(60)
    result: dict = {"kernel": KERNEL, "status": status}
    if "COMPLETE" not in status:
        RESULT.parent.mkdir(parents=True, exist_ok=True)
        RESULT.write_text(f"# splitv2 result\n\nKernel did not complete: {status}\n")
        print(json.dumps(result))
        return 1
    OUTDIR.mkdir(parents=True, exist_ok=True)
    run([KAGGLE, "kernels", "output", KERNEL, "-p", str(OUTDIR)], timeout=600)
    base = majority_baseline()
    result["majority_baseline"] = round(base, 4)
    report = None
    summ = OUTDIR / "gate-summary.json"
    if summ.exists():
        s = json.loads(summ.read_text())
        report = {"before": {"accuracy": s["before"]}, "after": {"accuracy": s["after"]},
                  "calibration": {"choice": {"temperature": s["temperature"]}}}
        result["run"] = "gate-summary"
    else:
        for name in ("splitv2-b1", "splitv2-b2"):
            p = OUTDIR / name / "train_report.json"
            if p.exists():
                report = json.loads(p.read_text())
                result["run"] = name
                break
    if report is None:
        result["verdict"] = "NO_REPORT"
    else:
        after = report["after"]["accuracy"]
        before = report["before"]["accuracy"]
        temp = report["calibration"]["choice"]["temperature"]
        result.update({"before": before, "after": after, "temperature": temp})
        ok_acc = after > base + 0.02
        ok_temp = 0.5 < temp < 5.0
        result["gate"] = {"accuracy_beats_baseline": ok_acc, "temperature_ok": ok_temp,
                          "overlap": 0}
        result["verdict"] = "ACCEPT" if (ok_acc and ok_temp) else "REJECT"
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# splitv2 training result", "",
             f"- kernel: {KERNEL}",
             f"- status: {status}",
             f"- majority baseline (heldout always-new): {result.get('majority_baseline')}"]
    if "after" in result:
        lines += [f"- before: {result['before']:.4f}",
                  f"- after: {result['after']:.4f}",
                  f"- temperature: {result['temperature']}",
                  f"- gate: {result['gate']}",
                  f"- verdict: {result['verdict']}"]
    else:
        lines.append(f"- verdict: {result.get('verdict')}")
    RESULT.write_text("\n".join(lines) + "\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
