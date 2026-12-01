#!/usr/bin/env bash
# Weekly deterministic pulse for the Marqab cron job.
set -uo pipefail
cd /home/euphoria/marqab
echo "### WEEKLY REPORT"
python3 ops/report.py 2>&1 | head -60
echo
echo "### SITE QA"
python3 ops/verify.py 2>&1 | tail -8
echo
echo "### LAST PUBLISH"
git log --oneline -5 2>/dev/null
echo
echo "### SPONSOR PIPELINE"
cat ops/reports/sponsors.md 2>/dev/null || echo "(no sponsor pipeline file yet)"
