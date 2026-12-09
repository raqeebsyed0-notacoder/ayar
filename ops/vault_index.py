#!/usr/bin/env python3
"""Rebuild the vault root INDEX.md from the live repo tree.

The index is generated, never hand-edited: a hand edit drifts the first time the
tree moves. Run from anywhere; it reads `ekv tree` and writes the file to stdout.
"""
import re
import subprocess
import sys
from collections import OrderedDict
from datetime import datetime, timezone


def tree():
    out = subprocess.run(["ekv", "tree"], capture_output=True, text=True, check=True).stdout
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s{2}(.+?)\s*$", line)
        if m:
            rows.append((int(m.group(1)), m.group(2)))
    return rows


def main():
    rows = tree()
    sections = OrderedDict()
    for size, path in rows:
        top = path.split("/")[0] if "/" in path else "(root)"
        sections.setdefault(top, []).append((size, path))

    head = [
        "# Euphoria Knowledge — INDEX",
        "",
        "> **Knowledge, not Canon.** Working record, not Founder approval.",
        f"> Generated {datetime.now(timezone.utc):%Y-%m-%d} (UTC) from the live repo tree · "
        f"{len(rows)} files.",
        "> Access is GitHub-only: no vault copy exists on the server or a laptop.",
        "",
        "| section | files | bytes |",
        "|---|---|---|",
    ]
    lines = list(head)
    for top in sorted(sections):
        files = sections[top]
        lines.append(f"| `{top}/` | {len(files)} | {sum(s for s, _ in files):,} |")

    lines.append("")
    for top in sorted(sections):
        lines.append(f"## {top}")
        lines.append("")
        lines.append("| path | bytes |")
        lines.append("|---|---|")
        for size, path in sorted(sections[top], key=lambda r: r[1]):
            lines.append(f"| `{path}` | {size:,} |")
        lines.append("")

    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
