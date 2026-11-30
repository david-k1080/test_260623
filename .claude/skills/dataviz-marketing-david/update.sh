#!/usr/bin/env bash
# dataviz-marketing-david 업데이트 — 저장소의 최신 버전을 받아 스킬 폴더를 교체한다 (macOS / Linux / Windows Git Bash).
#
#   ./update.sh            # 전역 스킬(~/.claude/skills/dataviz-marketing-david)을 최신으로 교체
#   ./update.sh --check    # 버전만 비교하고 바꾸지 않음
#   ./update.sh --target /내/프로젝트/.claude/skills/dataviz-marketing-david   # 다른 위치의 스킬을 갱신
#   ./update.sh --ref 브랜치명 | --repo URL또는경로                       # 다른 브랜치·저장소에서 받기
#
# 기존 폴더는 삭제하지 않고 ~/.claude/skill-backups/ 로 옮긴다 (스킬 폴더 안에 두면 같은 스킬이 두 번 로드되므로 밖에 둔다).
# 내 스펙(JSON)·결과물은 스킬 폴더 밖에 두세요. 폴더가 통째로 교체됩니다.
set -euo pipefail

REPO_URL="${DVM_REPO:-https://github.com/david-k1080/test_260623.git}"
REF="main"; TARGET="${HOME}/.claude/skills/dataviz-marketing-david"; CHECK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK=1 ;;
    --ref) REF="${2:?--ref에 브랜치 이름이 필요합니다}"; shift ;;
    --target) TARGET="${2:?--target에 경로가 필요합니다}"; shift ;;
    --repo) REPO_URL="${2:?--repo에 URL 또는 경로가 필요합니다}"; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "알 수 없는 옵션: $1 (--help 참고)"; exit 2 ;;
  esac
  shift
done

command -v git >/dev/null 2>&1 || { echo "git이 필요합니다. 설치 후 다시 실행하세요."; exit 1; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

echo "받는 중: $REPO_URL ($REF)"
git clone --quiet --depth 1 --branch "$REF" "$REPO_URL" "$TMP/repo" || { echo "저장소를 받지 못했습니다. 주소·브랜치·네트워크(또는 GitHub 로그인)를 확인하세요."; exit 1; }
SRC="$TMP/repo/.claude/skills/dataviz-marketing-david"
[ -f "$SRC/SKILL.md" ] || { echo "저장소에서 스킬 폴더(.claude/skills/dataviz-marketing-david)를 찾지 못했습니다."; exit 1; }

NEW="unknown"; [ -f "$SRC/VERSION" ] && NEW="$(tr -d '[:space:]' < "$SRC/VERSION")"
OLD="없음";     [ -f "$TARGET/VERSION" ] && OLD="$(tr -d '[:space:]' < "$TARGET/VERSION")"
REV="$(git -C "$TMP/repo" rev-parse --short HEAD)"
echo "설치된 버전: $OLD  →  최신 버전: $NEW (커밋 $REV)"

# 옛 이름(dataviz-marketing) 폴더가 남아 있으면 같은 스킬이 두 번 로드되므로 백업으로 옮긴다
LEGACY="$(dirname "$TARGET")/dataviz-marketing"
if [ "$(basename "$TARGET")" = "dataviz-marketing-david" ] && [ -f "$LEGACY/SKILL.md" ]; then
  if [ "$CHECK" = 1 ]; then echo "⚠️  옛 이름 폴더가 있습니다: $LEGACY — 적용하면 백업으로 옮겨 같은 스킬이 두 번 로드되지 않게 합니다."
  else BK="$HOME/.claude/skill-backups"; mkdir -p "$BK"; LDEST="$BK/dataviz-marketing-legacy-$(date +%Y%m%d-%H%M%S)"; mv "$LEGACY" "$LDEST"; echo "옛 이름 폴더를 백업했습니다: $LDEST"; fi
fi

if [ "$OLD" = "$NEW" ] && [ "$NEW" != "unknown" ]; then echo "이미 최신입니다."; exit 0; fi
if [ "$CHECK" = 1 ]; then echo "업데이트가 있습니다. --check 없이 다시 실행하면 적용됩니다."; exit 0; fi

if [ -d "$TARGET" ]; then
  BK="$HOME/.claude/skill-backups"; mkdir -p "$BK"
  SAFE="$(printf '%s' "$OLD" | tr -c '0-9A-Za-z.' '_')"; DEST="$BK/dataviz-marketing-david-$SAFE-$(date +%Y%m%d-%H%M%S)"
  mv "$TARGET" "$DEST"; echo "기존 폴더를 백업했습니다: $DEST"
fi
mkdir -p "$(dirname "$TARGET")"; cp -R "$SRC" "$TARGET"; chmod +x "$TARGET/update.sh" 2>/dev/null || true
echo "✅ 업데이트 완료: $NEW → $TARGET"
echo "Claude Code 창을 새로 시작해야 반영됩니다 (스킬은 세션 시작 때 읽힙니다)."
