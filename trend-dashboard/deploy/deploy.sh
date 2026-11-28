#!/usr/bin/env bash
# 내 PC(또는 CI)에서 실행해 SSH로 서버에 배포한다.
#
#   ./deploy/deploy.sh user@server.example.com                       # Docker 방식 (기본)
#   ./deploy/deploy.sh user@server --mode static --path /var/www/trend-dashboard
#   ./deploy/deploy.sh user@server --port 9000 --dry-run             # 실제 전송 없이 확인
#
# 필요: 내 PC에 ssh, rsync / 서버에 docker compose(docker 모드) 또는 웹서버(static 모드)
# 비밀번호·키는 다루지 않는다. 평소 쓰는 ssh 설정(~/.ssh/config, ssh-agent)을 그대로 사용한다.
set -euo pipefail

TARGET=""; MODE="docker"; REMOTE_PATH="/srv/trend-dashboard"; PORT="8080"; DRY=0; SSH_PORT=""
usage() { sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="$2"; shift 2;;
    --path) REMOTE_PATH="$2"; shift 2;;
    --port) PORT="$2"; shift 2;;
    --ssh-port) SSH_PORT="$2"; shift 2;;
    --dry-run) DRY=1; shift;;
    -h|--help) usage 0;;
    -*) echo "알 수 없는 옵션: $1" >&2; usage 1;;
    *) TARGET="$1"; shift;;
  esac
done
[ -n "$TARGET" ] || { echo "대상(user@host)을 지정하세요." >&2; usage 1; }
[ "$MODE" = docker ] || [ "$MODE" = static ] || { echo "--mode 는 docker 또는 static" >&2; exit 1; }
case "$PORT" in ''|*[!0-9]*) echo "--port 는 숫자" >&2; exit 1;; esac
case "$REMOTE_PATH" in /*) ;; *) echo "--path 는 절대 경로여야 합니다." >&2; exit 1;; esac
case "$REMOTE_PATH" in /|/usr|/etc|/var|/home|/root|/bin|/opt) echo "위험한 경로입니다: $REMOTE_PATH" >&2; exit 1;; esac

cd "$(dirname "$0")/.."
# bash 3.2(macOS 기본)에서도 빈 배열이 오류 나지 않도록 ${arr[@]+...} 형태를 사용
SSH_OPTS=(); [ -n "$SSH_PORT" ] && SSH_OPTS=(-p "$SSH_PORT")
SSH=(ssh ${SSH_OPTS[@]+"${SSH_OPTS[@]}"})
RSYNC=(rsync -az --delete --human-readable --itemize-changes -e "ssh ${SSH_OPTS[*]-}")
if [ "$DRY" = 1 ]; then RSYNC+=(--dry-run); fi
command -v rsync >/dev/null || { echo "rsync 가 필요합니다. (macOS/Linux 기본 제공, Windows 는 WSL 사용)" >&2; exit 1; }

echo "▶ 대상: $TARGET:$REMOTE_PATH  모드: $MODE  포트: $PORT  dry-run: $DRY"
"${SSH[@]}" "$TARGET" "mkdir -p '$REMOTE_PATH'"

if [ "$MODE" = docker ]; then
  "${RSYNC[@]}" --exclude 'dist' --exclude '.git' --exclude 'deploy' --exclude 'README.md' --exclude '.env' ./ "$TARGET:$REMOTE_PATH/"
  [ "$DRY" = 1 ] && { echo "dry-run 이라 컨테이너는 건드리지 않았습니다."; exit 0; }
  # 호스트 포트는 .env 의 HOST_PORT 로 지정(docker-compose.yml 이 읽음)
  "${SSH[@]}" "$TARGET" "cd '$REMOTE_PATH' && echo 'HOST_PORT=$PORT' > .env && docker compose up -d --build && docker compose ps"
  echo "✔ 완료: http://<서버주소>:$PORT  (상태 확인: curl http://<서버주소>:$PORT/healthz)"
else
  "${RSYNC[@]}" --exclude 'dist' --exclude '.git' --exclude 'deploy' --exclude 'README.md' --exclude 'Dockerfile' --exclude 'docker-compose.yml' --exclude '.dockerignore' --exclude 'nginx.conf' ./ "$TARGET:$REMOTE_PATH/"
  echo "✔ 파일 전송 완료. 웹서버의 root 를 $REMOTE_PATH 로 지정하세요. (deploy/nginx-site.conf.example 참고)"
fi
