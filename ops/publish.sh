#!/usr/bin/env bash
# Ayar one-command release: build -> QA gate -> commit -> deploy -> prove the live build.
# Usage: ./ops/publish.sh [--no-deploy]
#
# Two deploy paths, in order: the Vercel CLI (needs a live token) and, when that token is
# expired, a git push that lets the project's own git integration build from source.
# Either way the release is only "done" when the live page reports a build id at or after
# the local one — the host's "deployed" line is not evidence.
set -euo pipefail
cd "$(dirname "$0")/.."

URL="${AYAR_URL:-https://ayar-orpin.vercel.app}"
GH_HOSTS="$HOME/.config/gh/hosts.yml"

echo "== build =="
python3 site/build.py
BUILD_ID=$(grep -o 'name="ayar-build" content="[^"]*"' dist/index.html | head -1 | sed 's/.*content="//;s/"$//')
[[ -n "$BUILD_ID" ]] || { echo "no build marker in dist/index.html" >&2; exit 1; }
echo "build id: $BUILD_ID"

echo "== qa gate =="
python3 ops/verify.py
python3 ops/audit_consistency.py

if [[ "${1:-}" == "--no-deploy" ]]; then
  echo "skipping deploy"; exit 0
fi

echo "== commit =="
git add -A && git -c user.email=agent@euphoriaexperiences.com -c user.name=Ayar \
  commit -qm "publish $(date -u +%Y-%m-%dT%H:%MZ)" || echo "nothing to commit"

echo "== deploy =="
deploy_vercel() {
  local token
  token="${VERCEL_TOKEN:-$(python3 -c "import json;print(json.load(open('$HOME/.local/share/com.vercel.cli/auth.json'))['token'])" 2>/dev/null || true)}"
  [[ -n "$token" ]] || return 1
  cp vercel.json dist/
  out=$(timeout 240 vercel deploy --prod --yes --token "$token" 2>&1) || { printf '%s\n' "$out" | tail -3; echo "vercel deploy failed or exceeded 240s" >&2; return 1; }
  printf '%s\n' "$out" | grep -E 'Production URL|readyState|deployed to production' || true
}

deploy_git() {
  local tok
  tok=$(python3 -c "import re;print(re.search(r'oauth_token:\s*(\S+)', open('$GH_HOSTS').read()).group(1))" 2>/dev/null || true)
  [[ -n "$tok" ]] || return 1
  export TOK="$tok"
  timeout 120 git -c credential.helper='!f() { echo username=x-access-token; echo "password=$TOK"; }; f' \
    push -q origin HEAD:main || return 1
  echo "pushed $(git rev-parse --short HEAD) to origin/main; the project's git integration builds it"
}

if deploy_vercel; then
  echo "deployed via vercel CLI"
elif deploy_git; then
  echo "deployed via git push (Vercel token unavailable)"
else
  echo "DEPLOY FAILED on both paths: no working Vercel token and no push credentials." >&2
  exit 1
fi

echo "== prove the live build =="
live=""
for i in $(seq 1 10); do
  live=$(curl -s --max-time 10 "$URL/" | grep -o 'name="ayar-build" content="[^"]*"' | head -1 | sed 's/.*content="//;s/"$//' || true)
  if [[ -n "$live" && ! "$live" < "$BUILD_ID" ]]; then
    echo "live build $live (local $BUILD_ID) after $((i*8))s"; break
  fi
  sleep 8
done
if [[ -z "$live" || "$live" < "$BUILD_ID" ]]; then
  echo "LIVE BUILD STALE: live=${live:-none} local=$BUILD_ID" >&2
  exit 1
fi

echo "== live check =="
for p in / /benchmark/ /tools/ /llms.txt /sitemap.xml /ar/ /api/tools.json; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$URL$p")
  printf '%-16s %s\n' "$p" "$code"
  [[ "$p" == "/ar/" && "$code" == "308" ]] && continue
  [[ "$code" == "200" ]] || { echo "LIVE CHECK FAILED on $p"; exit 1; }
done

echo "done."
