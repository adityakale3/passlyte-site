#!/usr/bin/env bash
# Build the marketing site and publish it to cards.passlyte.com.
#
# Touches nothing but its own bucket and its own distribution. The apex
# (passlyte.com), wallet.passlyte.com and core.passlyte.com share the account
# and the certificate but share no resource with this site.
set -euo pipefail

# The bucket and distribution live in .deploy.env, which is not committed.
# They are not credentials, but this repository is public and there is no
# reason to publish a map of someone's AWS estate. Copy .deploy.env.example
# and fill it in.
cd "$(dirname "$0")"
if [ -f .deploy.env ]; then . ./.deploy.env; fi
: "${BUCKET:?set BUCKET in .deploy.env (see .deploy.env.example)}"
: "${DIST:?set DIST in .deploy.env (see .deploy.env.example)}"
PY=${PY:-python3}
echo "==> building"
"$PY" build.py

echo "==> uploading"
# Art is immutable under a given filename, so it gets a year. site.css and
# site.js are NOT content-hashed, so they get a day and rely on the
# invalidation below. HTML is what changes, so it gets five minutes.
aws s3 sync . "s3://$BUCKET" --exclude "*" \
  --include "assets/art/*" --include "assets/brand/*" \
  --cache-control "public,max-age=31536000,immutable" --only-show-errors
aws s3 sync . "s3://$BUCKET" --exclude "*" \
  --include "assets/site.css" --include "assets/site.js" \
  --cache-control "public,max-age=86400" --only-show-errors
aws s3 sync . "s3://$BUCKET" --exclude "*" --include "*.html" --exclude "old/*" \
  --cache-control "public,max-age=300" --content-type "text/html; charset=utf-8" \
  --only-show-errors
# --delete is deliberately absent: a mistyped filter would empty the site.
# Prune stale keys by hand after checking what sync would remove.

echo "==> invalidating html and the unhashed css/js"
ID=$(aws cloudfront create-invalidation --distribution-id "$DIST" \
  --paths '/' '/*.html' '/*/' '/*/*.html' '/assets/site.css' '/assets/site.js' \
  --query 'Invalidation.Id' --output text)
echo "    $ID"
aws cloudfront wait invalidation-completed --distribution-id "$DIST" --id "$ID"

echo "==> live: https://cards.passlyte.com/"
curl -s -o /dev/null -w '    / -> %{http_code}\n' https://cards.passlyte.com/
