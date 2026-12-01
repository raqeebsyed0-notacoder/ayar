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
# Vercel OAuth tokens expire; read the CLI auth file (or $VERCEL_TOKEN) and deploy
# prebuilt so the project's git build settings cannot try to rebuild dist/.
TOKEN="${VERCEL_TOKEN:-$(python3 -c "import json;print(json.load(open('$HOME/.local/share/com.vercel.cli/auth.json'))['token'])" 2>/dev/null || true)}"
[[ -n "$TOKEN" ]] || { echo "no Vercel token: run 'vercel login' or export VERCEL_TOKEN" >&2; exit 1; }
# Deploy from the repo root: the project builds with `python3 site/build.py` and
# serves `dist` (set on the Vercel project), so no prebuilt upload is needed.
if ! deploy_output=$(vercel deploy --prod --yes --token "$TOKEN" 2>&1); then
  printf '%s\n' "$deploy_output"
  echo "DEPLOY FAILED; refusing to continue to live checks." >&2
  exit 1
fi
printf '%s\n' "$deploy_output" | grep -E 'Production URL|readyState|deployed to production' || printf '%s\n' "$deploy_output"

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
