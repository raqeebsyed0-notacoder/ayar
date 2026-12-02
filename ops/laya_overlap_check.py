import json, glob, pathlib

base = pathlib.Path("/home/euphoria/marqab/data/laya/taste")
tr = []
for f in ("train_sub367.jsonl", "train.jsonl"):
    p = base / f
    if p.exists():
        tr += [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
ho = []
for f in ("heldout80.jsonl", "eval.jsonl"):
    p = base / f
    if p.exists():
        ho += [json.loads(l) for l in p.read_text().splitlines() if l.strip()]

print("train rows:", len(tr), "| heldout rows:", len(ho))


def key(r):
    return json.dumps(r.get("input", r), sort_keys=True)[:400]


trk = {key(r) for r in tr}
overlap = sum(1 for r in ho if key(r) in trk)
print("heldout rows also present in train:", overlap, f"({overlap / max(1, len(ho)):.1%})")

ids_tr = {r.get("id") for r in tr if r.get("id")}
ids_ho = {r.get("id") for r in ho if r.get("id")}
print("id overlap:", len(ids_tr & ids_ho), "of", len(ids_ho))

# how many distinct answers in the heldout set (a 2-option task caps at 2)
ans = {}
for r in ho:
    a = r.get("expected", {}).get("pick") if isinstance(r.get("expected"), dict) else r.get("answer")
    ans[a] = ans.get(a, 0) + 1
print("heldout answer distribution:", ans)
print("majority baseline:", max(ans.values()) / len(ho) if ans else "n/a")
