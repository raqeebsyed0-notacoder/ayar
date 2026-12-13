import json, hashlib

def _norm_text(s):
    return ' '.join((s or '').split())

# Load approvals
approvals = json.load(open('/home/euphoria/ayar/data/approvals.json', encoding='utf-8'))

# Load cal-day09.txt
with open('/home/euphoria/ayar/data/social/cal-day09.txt', encoding='utf-8') as f:
    cal_text = f.read()
cal_norm = _norm_text(cal_text)
print(f"cal-day09 normalized: {repr(cal_norm[:200])}")

# Find rows with id 006d97d58c50150f
target_rows = [r for r in approvals.get('approved', []) if r.get('id') == '006d97d58c50150f']
print(f"\nFound {len(target_rows)} rows for id 006d97d58c50150f")

# Check each row's head text for substring presence in cal-day09
for i, r in enumerate(target_rows):
    head = r.get('head', '')
    # Check if head text (or its norm) appears as substring in cal text
    if head in cal_text:
        print(f"Row {i}: head FOUND as SUBSTRING in cal-day09.txt")
        print(f"  head: {repr(head[:80])}")
        print(f"  sha256: {r.get('sha256')}")
    else:
        # Also check normalized version
        head_norm = _norm_text(head)
        if head_norm in cal_text:
            print(f"Row {i}: head NORMALISED found as SUBSTRING in cal-day09.txt")
            print(f"  head norm: {repr(head_norm[:80])}")
            print(f"  sha256: {r.get('sha256')}")
        else:
            # Check if any part of head is in cal text
            head_lines = head.split('\n')
            found_parts = [l for l in head_lines if l in cal_text]
            if found_parts:
                print(f"Row {i}: PARTS of head found in cal-day09.txt: {found_parts}")
            else:
                print(f"Row {i}: head NOT found in cal-day09.txt (sha256={r.get('sha256')[:16]}...)")

# Also check: does any approval row's head match cal-day09?
print(f"\n--- Checking all 42 rows for cal-day09 substring match ---")
count = 0
for r in approvals.get('approved', []):
    head = r.get('head', '')
    if head in cal_text or _norm_text(head) in cal_text:
        count += 1
        print(f"  Match: id={r.get('id')} approved_by={r.get('approved_by')} head_start={repr(head[:60])}")
print(f"Total rows whose head is substring of cal-day09: {count}")
