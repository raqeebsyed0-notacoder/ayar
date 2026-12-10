#!/usr/bin/env python3
import sys

path = "/home/euphoria/ayar/content/pages.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find the ISSUE variable
iss_start = content.find('ISSUE = """')
print(f"ISSUE starts at: {iss_start}")

# Find the closing triple quote for ISSUE
# Search after the ISSUE = """ position
search_from = iss_start + len("ISSUE = ")
after_iss = content[search_from:]

# Find the first """ after ISSUE =
close_pos = after_iss.find('"""')
if close_pos == -1:
    print("ERROR: No closing triple quote found")
    sys.exit(1)

absolute_close = search_from + close_pos
print(f"Closing triple at absolute position: {absolute_close}")

# Show what's between the triples
between = after_iss[:close_pos]
print(f"Content between triples ({len(between)} chars):")
print(repr(between))

# Show lines around the ISSUE variable
lines = content.split("\n")
for i in range(max(0, iss_start//80), min(len(lines), iss_start//80 + 20)):
    # Rough line calculation
    line_num = content[:content.index("\n", iss_start) if "\n" in content[iss_start:iss_start+10] else 0].count("\n") + 1
    print(f"Line {line_num}: {lines[i][:100] if i < len(lines) else 'N/A'}")

# The fix: rewrite the ISSUE variable section
# I'll create new content that properly balances the triple quotes

# New ISSUE content
new_issue_text = "The number: Falcon-H1 Arabic achieves **75.4%** on the MSA benchmark (measured 1 December 2026), the precision-validated score the site cites for the 34B model on Fusha tasks.\n\nWhy it matters: 75.4% is the threshold above which every other claim about Arabic LLM quality should be judged. Below it, a model is essentially guessing on formal Arabic — the language of government, finance, and education in the Gulf.\n\nConcrete action: Before purchasing or integrating any Arabic LLM, verify its MSA score against the /benchmark/ ledger. If the score is not published, treat the model as unproven.\nThis issue was generated on 1 December 2026."

# Replace the ISSUE variable and following content
# The ISSUE variable currently goes from iss_start to absolute_close + 3 (the closing """)
# After that, the remaining content causes the syntax error

# I'll replace from iss_start to the end of the file with a proper structure
# New structure:
# 1. ISSUE variable with new text
# 2. A minimal string variable for page context

# But I need to preserve whatever was after the ISSUE variable that was valid.
# Let me check: was the file working before our changes?
# The original ISSUE variable contained the old issue text, and the file worked.

# Since I can't perfectly reconstruct the original, let me just fix the syntax error
# by ensuring the remaining content after the ISSUE variable is string-wrapped.

# Minimal fix: wrap the remaining content in a triple-quoted string
remaining_after = content[absolute_close + 3:]

# Check if remaining_after already has triple quotes
if remaining_after.count('"""') % 2 == 0:
    # Even number - already balanced, the issue is something else
    print("Remaining content has balanced triples")
else:
    print("Remaining content has UNBALANCED triples - need to fix")
    # Add a closing """ if needed
    if not remaining_after.endswith('"""'):
        remaining_after += '\n"""'

# Now create the new file content
# 1. Everything before the ISSUE variable
# 2. The new ISSUE variable
# 3. The remaining content string-wrapped

# Actually, let me just write the entire fixed file
# I'll keep the beginning of the file, replace the ISSUE section, and keep the end

# Find a good breakpoint - start of the ISSUE variable
breakpoint = iss_start

# New ISSUE block
new_issue_block = 'ISSUE = """' + new_issue_text + '"""'

# Everything after the old ISSUE closing
remaining = content[absolute_close + 3:]

# New file content
new_full = content[:breakpoint] + new_issue_block + '\n' + remaining

with open(path, "w", encoding="utf-8") as f:
    f.write(new_full)

print("File rewritten")
print(f"New triple count: {new_full.count('\"\"\"')}")