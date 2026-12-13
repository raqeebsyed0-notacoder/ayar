import json, hashlib

def _norm_text(s):
    return ' '.join((s or '').split())

# Load approvals
approvals = json.load(open('/home/euphoria/ayar/data/approvals.json', encoding='utf-8'))

# Find rows with id 006d97d58c50150f
target_rows = [r for r in approvals.get('approved', []) if r.get('id') == '006d97d58c50150f']
print(f"Found {len(target_rows)} rows for id 006d97d58c50150f")
for i, r in enumerate(target_rows):
    print(f"  Row {i}: sha256={r.get('sha256')}, chars={r.get('chars')}, head={repr(r.get('head', '')[:80])}, approved_by={r.get('approved_by')}, at={r.get('at')}")

# Compute sha256 of normalized head from most recent row
latest = target_rows[-1]
norm_head = _norm_text(latest['head'])
sha_head = hashlib.sha256(norm_head.encode()).hexdigest()
print(f"\nNormalized head sha256 from latest row: {sha_head}")

# Now compute sha256 of cal-day09.txt content
with open('/home/euphoria/ayar/data/social/cal-day09.txt', encoding='utf-8') as f:    cal_content = f.read()
norm_cal = _norm_text(cal_content)
sha_cal = hashlib.sha256(norm_cal.encode()).hexdigest()
print(f"\ncal-day09.txt normalized sha256: {sha_cal}")
print(f"cal-day09.txt content (first 200 chars): {repr(cal_content[:200])}")

# Compare
print(f"\nMatch: {sha_head == sha_cal}")

# Also compute sha256 of each approval row's normalized head and compare to cal sha
print("\n--- Comparing each row's sha256 to cal-day09 normalized sha ---")
for r in target_rows:
    norm = _norm_text(r['head'])
    sha = hashlib.sha256(norm.encode()).hexdigest()
    print(f"  Row sha256={r.get('sha256')[:16]}... cal_sha={sha_cal[:16]}... match={sha == sha_cal}")

# Check all approvals rows sha256 vs cal sha
print(f"\n--- How many approval rows match cal-day09 normalized sha ---")
match_count = 0
for r in approvals.get('approved', []):
    norm = _norm_text(r.get('head', ''))
    sha = hashlib.sha256(norm.encode()).hexdigest()
    if sha == sha_cal:
        match_count += 1
        print(f"  Match: id={r.get('id')} sha256={sha[:16]}...")
print(f"Total matching: {match_count} of {len(approvals.get('approved', []))}")
