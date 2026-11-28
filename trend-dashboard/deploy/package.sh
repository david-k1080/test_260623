#!/usr/bin/env bash
# 배포용 압축 파일(tar.gz, zip)을 dist/ 에 만든다. 서버에 직접 접속하지 않는다.
set -euo pipefail
cd "$(dirname "$0")/.."
STAMP=$(date +%Y%m%d)
NAME="trend-dashboard_${STAMP}"
mkdir -p dist && rm -rf "dist/${NAME}" && mkdir -p "dist/${NAME}"
cp -R index.html assets nginx.conf Dockerfile docker-compose.yml .dockerignore README.md deploy "dist/${NAME}/"
(cd dist && tar -czf "${NAME}.tar.gz" "${NAME}")
if command -v zip >/dev/null 2>&1; then (cd dist && rm -f "${NAME}.zip" && zip -qr "${NAME}.zip" "${NAME}"); fi
rm -rf "dist/${NAME}"
echo "생성됨:"; ls -lh dist/${NAME}.*
