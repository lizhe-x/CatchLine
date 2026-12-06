#!/bin/bash
# Publish catchlineapp.com: build -> audit -> upload -> clear CloudFront -> hand the source to the daily publish
# -> IndexNow -> check every page. Modelled on CouchShip's deploy.sh (2026-11-11).
#
# Usage (from anywhere):  website/deploy.sh
#   AWS profile "catchline" (AWS_PROFILE overrides). Log in first: aws sso login --profile catchline
#   Needs the CatchlineWebsite stack deployed (website/README.md). Bucket and distribution come from its outputs.
#   SKIP_INDEXNOW=1 skips the IndexNow step (e.g. while the domain is not resolving yet).
set -euo pipefail
cd "$(dirname "$0")/.."   # repo root

export AWS_PROFILE="${AWS_PROFILE:-catchline}"
export AWS_REGION=us-east-1
ACCOUNT_WANTED=114318828677   # sso_account_id of profile catchline (~/.aws/config)
STACK=CatchlineWebsite
SITE=https://catchlineapp.com
WORK=$(mktemp -d "${TMPDIR:-/tmp}/catchline-deploy.XXXXXX")
trap 'rm -rf "$WORK"' EXIT

echo "== 1/8 Check AWS login (profile: $AWS_PROFILE)"
if ! ACCOUNT=$(aws sts get-caller-identity --query Account --output text 2>/dev/null); then
  echo "Not logged in. Run: aws sso login --profile $AWS_PROFILE"
  exit 1
fi
if [ "$ACCOUNT" != "$ACCOUNT_WANTED" ]; then
  echo "Wrong AWS account: $ACCOUNT (expected $ACCOUNT_WANTED). Check AWS_PROFILE."
  exit 1
fi
out() {
  aws cloudformation describe-stacks --stack-name "$STACK" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
BUCKET=$(out SiteBucketName)
DIST_ID=$(out DistributionId)
SRC_BUCKET=$(out SourceBucketName)
for v in BUCKET DIST_ID SRC_BUCKET; do
  if [ -z "${!v}" ] || [ "${!v}" = None ]; then echo "Stack $STACK has no output for $v. Deploy it first."; exit 1; fi
done
echo "  site s3://$BUCKET, distribution $DIST_ID, source s3://$SRC_BUCKET"

echo "== 2/8 Build (as of today, US Eastern)"
python3 -I website/tools/build_site.py --out "$WORK/site"

echo "== 3/8 Audit (any finding stops the publish)"
if ! python3 -I website/tools/audit_site.py --site "$WORK/site" --out "$WORK/audit" > /dev/null; then
  cat "$WORK/audit/summary.txt"
  echo "Audit found problems; nothing was uploaded."
  exit 1
fi
echo "  clean"

echo "== 4/8 Upload (files gone from the build are deleted online)"
# Content-Type and Cache-Control per file type. website/publish/daily_publish.py (TYPES, ASSET_CACHE) uses the
# same table; test_daily_publish.py checks the two agree. Each pass only sees its own files, so --delete in one
# pass never touches another pass's files.
ASSET_CACHE='public, max-age=604800'
KNOWN=()
put_kind() {  # pattern content-type cache-control
  aws s3 sync "$WORK/site" "s3://$BUCKET" --delete --only-show-errors \
    --exclude '*' --include "$1" --content-type "$2" --cache-control "$3"
  KNOWN+=(--exclude "$1")
}
put_kind '*.html' 'text/html; charset=utf-8' 'public, max-age=0, s-maxage=86400, must-revalidate'
put_kind '*.md' 'text/markdown; charset=utf-8' 'public, max-age=0, s-maxage=86400, must-revalidate'
put_kind '*.txt' 'text/plain; charset=utf-8' 'public, max-age=0, s-maxage=86400, must-revalidate'
put_kind '*.xml' 'application/xml' 'public, max-age=0, s-maxage=86400, must-revalidate'
put_kind '*.css' 'text/css; charset=utf-8' 'public, max-age=86400'
put_kind '*.js' 'text/javascript; charset=utf-8' 'public, max-age=86400'
put_kind '*.svg' 'image/svg+xml' 'public, max-age=604800'
put_kind '*.jpg' 'image/jpeg' 'public, max-age=604800'
# everything else (images, icons): Content-Type guessed from the extension
aws s3 sync "$WORK/site" "s3://$BUCKET" --delete --only-show-errors "${KNOWN[@]}" --cache-control "$ASSET_CACHE"

echo "== 5/8 Clear CloudFront cache"
INV=$(aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths '/*' --query Invalidation.Id --output text)
aws cloudfront wait invalidation-completed --distribution-id "$DIST_ID" --id "$INV"

echo "== 6/8 Hand the source to the daily publish"
python3 -I website/tools/source_bundle.py --out "$WORK/site-source.tar.gz"
aws s3 cp "$WORK/site-source.tar.gz" "s3://$SRC_BUCKET/source/site-source.tar.gz" --only-show-errors

echo "== 7/8 IndexNow"
if [ "${SKIP_INDEXNOW:-}" = 1 ]; then
  echo "  skipped (SKIP_INDEXNOW=1)"
else
  # Same memory as the daily publish, so a page is announced once whoever publishes it.
  aws s3 cp "s3://$SRC_BUCKET/state/indexnow.json" "$WORK/indexnow.json" --only-show-errors 2>/dev/null || true
  [ -f "$WORK/indexnow.json" ] && cp "$WORK/indexnow.json" "$WORK/indexnow.before.json"
  python3 -I website/tools/indexnow.py --site "$WORK/site" --state "$WORK/indexnow.json"
  if [ -f "$WORK/indexnow.json" ] && ! cmp -s "$WORK/indexnow.json" "$WORK/indexnow.before.json" 2>/dev/null; then
    aws s3 cp "$WORK/indexnow.json" "s3://$SRC_BUCKET/state/indexnow.json" --content-type application/json --only-show-errors
  fi
fi

echo "== 8/8 Check every page"
FAIL=0
while IFS= read -r f; do
  case "$f" in
    404.html) continue ;;
    index.html) p=/ ;;
    */index.html) p="/${f%index.html}" ;;
    *) p="/${f%.html}" ;;
  esac
  code=$(curl -s -o /dev/null -w '%{http_code}' "$SITE$p")
  printf '  %-48s %s\n' "$p" "$code"
  [ "$code" = 200 ] || FAIL=1
done < <(cd "$WORK/site" && find . -name '*.html' | sed 's|^\./||' | sort)
code=$(curl -s -o /dev/null -w '%{http_code}' "$SITE/no-such-page")
printf '  %-48s %s (want 404)\n' /no-such-page "$code"
[ "$code" = 404 ] || FAIL=1
if [ "$FAIL" = 0 ]; then echo "Done: $SITE"; else echo "Some pages did not answer as expected, see above."; exit 1; fi
