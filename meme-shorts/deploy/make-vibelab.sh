#!/usr/bin/env bash
# 바이브랩(사내 웹 호스팅) 규칙에 맞는 업로드용 폴더·zip 생성.
# 규칙: 정적 파일만 / site/index.html / 상대경로 / 파일명은 영문 소문자·숫자·- / 숨김 파일·CLAUDE.md 제외
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="dist/vibelab"; STAMP=$(date +%Y%m%d)
rm -rf "$OUT" && mkdir -p "$OUT/site/assets/vendor"
cp assets/data.js assets/app.js assets/export.js assets/style.css "$OUT/site/assets/"
cp assets/vendor/pptxgen.bundle.js "$OUT/site/assets/vendor/pptxgen-bundle.js"
cp assets/vendor/exceljs.min.js     "$OUT/site/assets/vendor/exceljs-min.js"
sed -e 's#assets/vendor/pptxgen.bundle.js#assets/vendor/pptxgen-bundle.js#' \
    -e 's#assets/vendor/exceljs.min.js#assets/vendor/exceljs-min.js#' \
    -e '/name="robots"/d' index.html > "$OUT/site/index.html"
# 오픈소스 라이선스 고지(txt 대신 html)
{
  echo '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>오픈소스 라이선스</title>'
  echo '<style>body{font:15px/1.6 sans-serif;max-width:760px;margin:24px auto;padding:0 16px}pre{white-space:pre-wrap;background:#f3f1ea;padding:12px;border-radius:8px}</style></head><body><h1>오픈소스 라이선스</h1><p><a href="./">← 리포트로 돌아가기</a></p>'
  echo '<h2>pptxgenjs 3.12.0 (MIT)</h2><pre>'; sed -e 's/&/\&amp;/g;s/</\&lt;/g' assets/vendor/pptxgenjs.LICENSE
  echo '</pre><h2>exceljs 4.4.0 (MIT)</h2><pre>'; sed -e 's/&/\&amp;/g;s/</\&lt;/g' assets/vendor/exceljs.LICENSE
  echo '</pre></body></html>'
} > "$OUT/site/licenses.html"
sed -i 's#<p>이 대시보드는 검색 결과#<p><a href="licenses.html">오픈소스 라이선스</a></p>\n  <p>이 대시보드는 검색 결과#' "$OUT/site/index.html"
# 규칙 점검: 파일명
BAD=$(cd "$OUT/site" && find . -type f | grep -E '[^a-z0-9./-]' || true)
[ -z "$BAD" ] || { echo "규칙 위반 파일명:"; echo "$BAD"; exit 1; }
rm -f "dist/vibelab-site_${STAMP}.zip"
(cd "$OUT/site" && zip -rq "../../vibelab-site_${STAMP}.zip" . -x '.*' '*/.*' '*CLAUDE.md' '*AGENTS.md' '*node_modules/*' '*.key' '*Thumbs.db')
echo "생성됨: $OUT/site/ 와 dist/vibelab-site_${STAMP}.zip"; unzip -l "dist/vibelab-site_${STAMP}.zip" | tail -12
