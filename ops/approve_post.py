#!/usr/bin/env python3
"""Record a Founder approval for a piece of copy, so the publisher will accept it.

  python3 ops/approve_post.py --text-file ops/reports/post.md --note "approved after logo fix"
  python3 ops/approve_post.py --text "..." --note "..."

Approval is by exact copy: the sha256 of the normalised text must match what the publisher is
asked to send. Change a word, and the approval no longer applies — which is the point.
"""
import argparse, datetime, hashlib, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "data/approvals.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--text-file")
    ap.add_argument("--note", default="")
    ap.add_argument("--by", default="founder")
    a = ap.parse_args()

    text = a.text if a.text is not None else pathlib.Path(a.text_file).read_text()
    norm = " ".join(text.split())
    digest = hashlib.sha256(norm.encode()).hexdigest()
    data = json.loads(P.read_text()) if P.exists() else {"approved": []}
    data.setdefault("approved", [])
    if any(r.get("sha256") == digest for r in data["approved"]):
        print("already recorded:", digest[:16])
        return 0
    data["approved"].append({
        "id": digest[:16],
        "sha256": digest,
        "chars": len(norm),
        "head": norm[:80],
        "note": a.note,
        "approved_by": a.by,
        "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    })
    P.parent.mkdir(parents=True, exist_ok=True)
    P.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print("recorded approval", digest[:16], "| rows:", len(data["approved"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
