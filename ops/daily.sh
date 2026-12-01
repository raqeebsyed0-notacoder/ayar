#!/usr/bin/env bash
# Daily deterministic pulse for the Marqab cron job. Prints a compact brief.
set -uo pipefail
cd /home/euphoria/marqab
echo "### DATE: $(date -u +%F) $(date +%H:%M) Riyadh"
echo
echo "### VENDOR SCAN"
python3 ops/scan.py 2>&1 | tail -20
echo
echo "### SITE QA"
python3 ops/verify.py 2>&1 | tail -12
echo
echo "### QUEUE DEPTH"
python3 - <<'EOF'
import json, pathlib
t = json.loads(pathlib.Path("data/tools.json").read_text())["tools"]
q = [x["name"] for x in t if x["status"] == "queued"]
print(f"tools={len(t)} queued={len(q)} sourced={sum(1 for x in t if x['status']=='sourced')}")
print("queued:", ", ".join(q))
EOF
echo
echo "### LATEST SCAN REPORT"
ls -t ops/reports/scan-*.md 2>/dev/null | head -1 | xargs -r cat | head -30
