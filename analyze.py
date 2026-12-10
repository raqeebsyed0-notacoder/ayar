#!/usr/bin/env python3
import sys

path = "/home/euphoria/ayar/content/pages.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find ISSUE variable
iss_start = content.find('ISSUE = """')
print(f"ISSUE starts at: {iss_start}")

# Count all triple quotes
qt count = content.count('"""')
print(f"Total '\"\"\" occurrences: {triple_count}")

# Show positions of all triple quotes
positions = []
start = 0
while True:
    pos = content.find('"""', start)
    if pos == -1:
        break
    positions.append(pos)
    start = pos + 1
    
print(f"Triple quote positions: {positions}")

# Check if the number is even or odd
if len(positions) % 2 != 0:
    print("PROBLEM: Odd number of triple quotes - strings are not balanced")
    # The issue is likely that one triple quote is unmatched
    # Find which one is the extra
    for i, p in enumerate(positions):
        # Check if this triple is matched by counting forward/backward
        pass
else:
    print("OK: Even number of triple quotes")

# Show the ISSUE variable content area
# Lines around the ISSUE variable
lines = content.split("\n")
for i in range(max(0, iss_start-10), min(len(lines), iss_start+20)):
    print(f"Line {i+1}: {lines[i][:100]}")