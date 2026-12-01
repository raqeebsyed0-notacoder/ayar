#!/usr/bin/env bash
# Marqab one-command release: build -> QA gate -> deploy -> verify live.
# Usage: ./ops/publish.sh [--no-deploy]
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== build =="
python3 site/build.py

echo "== qa gate =="
python3 ops/verify.py

if [[ "${1:-}" == "--no-deploy" ]]; then
  echo "skipping deploy"; exit 0
fi

cp vercel.json dist/
echo "== deploy =="
cd dist
if ! deploy_output=$(vercel --prod --yes --name marqab 2>&1); then
  printf '%s\n' "$deploy_output"
  echo "DEPLOY FAILED; refusing to continue to live checks." >&2
  exit 1
fi
printf '%s\n' "$deploy_output" | grep -E 'Production URL|readyState|deployed to production' || printf '%s\n' "$deploy_output"
cd ..

echo "== live check =="
URL="https://marqab-orpin.vercel.app"
for p in / /benchmark/ /tools/ /llms.txt /sitemap.xml /ar/; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$URL$p")
  printf '%-14s %s\n' "$p" "$code"
  [[ "$code" == "200" ]] || { echo "LIVE CHECK FAILED on $p"; exit 1; }
done

git add -A && git -c user.email=agent@marqab.ai -c user.name=Marqab \
  commit -qm "publish $(date -u +%Y-%m-%dT%H:%MZ)" || echo "nothing to commit"
echo "done."
