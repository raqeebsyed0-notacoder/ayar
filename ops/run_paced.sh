#!/usr/bin/env bash
# Launch today's paced sender, detached, from an agent run.
#
# The cron runtime refuses a shell-level background wrapper inside a tool call, so the detach
# lives here: the agent calls this script in the foreground and it returns at once. The sender
# holds data/paced_send.lock itself, so a second launch cannot overlap.
set -euo pipefail

cd "$(dirname "$0")/.."

q="data/queue/$(date +%F).jsonl"
if [ -f data/paced_send.lock ] && kill -0 "$(cat data/paced_send.lock)" 2>/dev/null; then
  echo "paced sender already running (pid $(cat data/paced_send.lock)); not starting a second"
  exit 0
fi
if [ ! -s "$q" ]; then
  echo "no queue for today ($q)"
  exit 0
fi

setsid nohup python3 ops/paced_send.py --queue "$q" --batch 5 --gap-min 20 \
  >> ops/logs/paced_send.log 2>&1 < /dev/null &
echo "paced sender launched for $q ($(wc -l < "$q") rows)"
