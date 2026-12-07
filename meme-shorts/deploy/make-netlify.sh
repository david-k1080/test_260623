#!/usr/bin/env bash
# Netlify 수동(zip) 배포용 묶음 생성. 결과: dist/netlify-site_YYYYMMDD.zip (index.html 이 zip 맨 위)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="dist/netlify"; STAMP=$(date +%Y%m%d)
rm -rf "$OUT" && mkdir -p "$OUT"
cp -R index.html assets "$OUT/"
cat > "$OUT/_headers" <<'H'
/*
  Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Robots-Tag: noindex, nofollow
/assets/data.js
  Cache-Control: no-cache
H
rm -f "dist/netlify-site_${STAMP}.zip"
(cd "$OUT" && zip -rq "../netlify-site_${STAMP}.zip" . -x '.*' '*/.*')
unzip -l "dist/netlify-site_${STAMP}.zip" | tail -4
