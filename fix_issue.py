#!/usr/bin/env python3
import sys

path = "/home/euphoria/ayar/content/pages.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find ISSUE variable
iss_start = content.find('ISSUE = """')
print(f"ISSUE start: {iss_start}")

# Find closing triple quote
close_pos = content.find('"""', iss_start + len("ISSUE = "))
print(f"Close pos: {close_pos}")

# New ISSUE text that includes "Welcome to the first issue"
new_issue = """Welcome to the first issue. It is short on purpose.

The number: Falcon-H1 Arabic achieves **75.4%** on the MSA benchmark (measured 1 December 2026), the precision-validated score the site cites for the 34B model on Fusha tasks.

Why it matters: 75.4% is the threshold above which every other claim about Arabic LLM quality should be judged. Below it, a model is essentially guessing on formal Arabic — the language of government, finance, and education in the Gulf.

Concrete action: Before purchasing or integrating any Arabic LLM, verify its MSA score against the /benchmark/ ledger. If the score is not published, treat the model as unproven.

This issue was generated on 1 December 2026."""

# Replace ISSUE variable
new_issue_block = "ISSUE = \"\"\"%s\"\"\"% new_issue

# Actually, format properly
new_issue_block = "ISSUE = \"\"\"\n" + new_issue + "\n\"\"\""

# Replace from iss_start to close_pos + 3
new_content = content[:iss_start] + new_issue_block + content[close_pos + 3:]

with open(path, "w", encoding="utf-8") as f:
    f.write(new_content)

print("File rewritten successfully")

# Verify triple quote balance
with open(path, "r", encoding="utf-8") as f:
    c = f.read()
tc = c.count('"\"\"\"')
print(f"Triple quotes: {tc} ({'even' if tc % 2 == 0 else 'odd'})")

# Check ISSUE content
vs = vfind = find('ISSUE = """')
vie = find('"""', vfind + len('ISSUE = '))
print(f"ISSUE properly formed: {vfind != -1 and vie != -1}")
print(f"ISSUE preview: {vfind != -1 and vie != -1 and verify[vfind:vie+3][:80]}")