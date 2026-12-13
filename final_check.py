import json, hashlib
def _norm_text(s):
    return ' '.join((s or '').split())

approvals = json.load(open('/home/euphoria/ayar/data/approvals.json', encoding='utf-8'))
# Count rows
all_rows = approvals.get('approved', [])
print(f"Total rows: {len(all_rows)}")

# For each row, check if its sha256 matches the normalized version of its own head
matched = 0
orphaned = 0
row_details = []
for r in all_rows:
    head_norm = _norm_text(r.get('head', ''))
    sha = hashlib.sha256(head_norm.encode()).hexdigest()
    # Check if this sha appears as any row's sha256
    matches_any = any(row.get('sha256') == sha for row in all_rows)
    if matches_any:
        matched += 1
        row_details.append(f"matched: id={r.get('id')} sha256={sha[:16]}...")
    else:
        orphaned += 1
        row_details.append(f"orphaned: id={r.get('id')} sha256={sha[:16]}... head={repr(r.get('head', '')[:60])}")

print(f"\nMatched: {matched}")
print(f"Orphaned: {orphaned}")
print("\nOrphaned rows:")
for d in row_details:
    if 'orphaned' in d:
        print(f"  {d}")

# Now check cal-day09.txt
with open('/home/euphoria/ayar/data/social/cal-day09.txt', encoding='utf-8') as f:
    cal_text = f.read()
cal_norm = _norm_text(cal_text)
cal_sha = hashlib.sha256(cal_norm.encode()).hexdigest()

# Check if cal-day09 normalized sha matches any approval row
cal_matches = any(row.get('sha256') == cal_sha for row in all_rows)
print(f"\ncal-day09 normalized sha256: {cal_sha}")
print(f"cal-day09 sha matches any approval row: {cal_matches}")

# Check each row's head normalized sha vs cal sha
print(f"\n--- Each row's normalized head sha vs cal-day09 sha ---")
for r in all_rows:
    head_norm = _norm_text(r.get('head', ''))
    sha = hashlib.sha256(head_norm.encode()).hexdigest()
    match = sha == cal_sha
    print(f"  id={r.get('id')} head_norm_sha={sha[:16]}... cal_sha={cal_sha[:16]}... match={match} approved_by={r.get('approved_by')}")

# Also check standing approval
standing = json.load(open('/home/euphoria/ayar/data/social/standing.json', encoding='utf-8'))
print(f"\nStanding approval at: {standing.get('at')} scope={standing.get('scope')}")
print(f"Standing note: {standing.get('note')[:80]}")
