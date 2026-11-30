# dataviz-marketing-david

마케팅 제안서·리포트용 차트 스킬. **스펙(JSON) 하나로 HTML 장표 · PPT · 엑셀을 동시에 만든다.**
스킬 이름: `dataviz-marketing-david` — 호출 `/dataviz-marketing-david` 또는 "차트/그래프/장표/ROAS/퍼널/워터폴…" 요청에 자동 적용.

## 설치

**저장소로 쓰는 경우**: `git clone` 후 `main`을 받으면 `.claude/skills/dataviz-marketing-david/`이 **실제 폴더**로 들어 있어, 그 저장소에서 Claude Code를 열면 바로 인식됩니다 (심볼릭 링크 아님 → Windows·macOS·Linux 동일).
**모든 프로젝트에서 쓰려면**: 이 폴더를 통째로 `~/.claude/skills/dataviz-marketing-david`(Windows는 `%USERPROFILE%\\.claude\\skills\\dataviz-marketing-david`)에 복사하고 Claude Code를 새로 시작하세요.
**Claude Code 없이**: 아래 명령줄만 쓰면 됩니다.

필요한 것: Python 3.10+ 와 `pip install python-pptx xlsxwriter openpyxl lxml pillow`. 테마를 **다시 만들 때만** dataviz 스킬의 `validate_palette.js`(Node)가 필요하며, 평소 빌드는 저장된 `code/data/themes.json`을 씁니다. 검증기 위치는 `DATAVIZ_VALIDATOR` 환경변수로 지정할 수 있습니다.

## 이름 변경 안내 (v1.0.3)

스킬 이름이 `dataviz-marketing` → **`dataviz-marketing-david`**로 바뀌었습니다. 호출은 `/dataviz-marketing-david`입니다.
v1.0.2 이하로 설치하신 분은 옛 `update.sh`가 옛 경로를 찾기 때문에 **한 번만 수동 재설치**하세요. 저장소를 받은 상태에서:
```bash
cd test_260623 && git pull origin main
bash .claude/skills/dataviz-marketing-david/update.sh      # 옛 이름 폴더는 ~/.claude/skill-backups/ 로 자동 백업됩니다
```
```powershell
git pull origin main; .\.claude\skills\dataviz-marketing-david\update.ps1
```
이후부터는 새 위치의 `update.sh`/`update.ps1`로 갱신하면 됩니다.

## 버전 확인과 업데이트

```bash
cat VERSION                 # 설치된 버전 (예: 1.0.2)
./update.sh --check         # 최신 버전과 비교만 (macOS/Linux/Git Bash)
./update.sh                 # 최신으로 교체 — 기존 폴더는 ~/.claude/skill-backups/ 로 백업
```
```powershell
.\update.ps1 -Check         # Windows PowerShell (실행 정책 오류 시: powershell -ExecutionPolicy Bypass -File .\update.ps1)
.\update.ps1
```
업데이트 후에는 **Claude Code 창을 새로 시작**하세요(스킬은 세션 시작 때 읽힙니다). 내 스펙(JSON)·결과물은 **스킬 폴더 밖**에 두세요 — 폴더가 통째로 교체됩니다.
저장소를 clone해서 쓰는 경우에는 `git pull origin main`만으로 충분합니다. 다른 위치의 스킬을 갱신하려면 `--target 경로`를 줍니다.

## 3분 사용법

```bash
# 1) 스펙 작성: 예시를 복사해 데이터·제목 템플릿·checks를 바꾼다
cp code/spec/example_campaign_review.json my_deck.json      # (이 폴더 안에서 실행)

# 2) 빌드 (틀리면 한국어로 이유를 알려 주고 멈춘다)
python3 code/build_all.py --spec my_deck.json          # 전체 테마 × 3타깃 (테마 재생성은 --themes)
#   한 벌만:  python3 code/spec/resolve.py my_deck.json /tmp/r.json
#             python3 code/html/build_html.py --spec /tmp/r.json --out my_deck.html
#             python3 code/pptx/build_pptx.py cloud --spec /tmp/r.json --out my_deck.pptx
#             python3 code/xlsx/build_xlsx.py cloud --spec /tmp/r.json --out my_deck.xlsx

# 3) 점검 (수정·업데이트 후 항상)
python3 code/selftest.py            # 전체 약 10초~1분, --quick은 브라우저 테스트 생략
```

HTML(`showcase/showcase.html` 또는 `--out` 파일)을 열어 테마·스타일(크리스프/소프트)·라이트/다크·접근성 패턴을 고르고 PNG/SVG/CSV로 내보낸다.
적용 예시: `showcase/demo/campaign_review.*` (6장 캠페인 성과 리뷰).

## 구성

```
SKILL.md                  스킬 진입점 (절차·형태 매핑·검증 상태)
CHANGELOG.md              변경 이력과 알려진 한계
references/
  spec.md                 스펙 문법·자리표시자·주장 검증·새 차트 유형 추가법
  philosophy.md           상위 규칙: 복제 금지·승화, 철학 슬롯, 업그레이드 확장 지점
  polish-checklist.md     시각적 완성도 디테일 규칙
  cookbook.md             목적 × 타깃 매트릭스, 한계와 우회
  pantone-and-soft.md · ss27-colors.md   팬톤 테마와 소프트 디자인, SS27 색 검증
  inspiration-log.md · bix5-benchmark.md  영감 기록과 벤치마크
  external-libs.md        외부 라이브러리 비교와 초기 조사 정정(미실행)
code/
  spec/                   charts.json(기본 스펙), resolve.py(해석·검증), 예시 스펙 2종
  html/ pptx/ xlsx/       빌더 (vizkit.js: 의존성 0 SVG 차트 키트)
  design/                 팬톤 앵커 → 검증 통과 테마 생성
  data/                   지도·SS27·테마(생성물)·해석된 스펙(생성물)
  selftest.py · build_all.py
showcase/                 산출물(html·pptx·xlsx), demo/, previews/
```

## 업데이트하는 방법 (본인 철학대로 키우기)

| 바꾸고 싶은 것 | 바꾸는 곳 | 확인 |
|---|---|---|
| 데이터·문구·주장 | 스펙 JSON (`{{…}}`, `checks`) | `selftest.py` |
| 색 테마 추가 (브랜드·팬톤) | `code/design/make_themes.py`의 `THEMES`에 앵커 추가 → `build_all.py` | 검증기가 자동 통과 여부 판정 |
| 새 차트 유형 | 4곳: `resolve.py` + `Viz.register` + PPT·XLSX `RENDERERS` (`references/spec.md` §새 차트 유형) | `selftest.py` |
| 톤(소프트/크리스프, 반경, 간격) | `Viz.cfg`와 CSS 변수 → 철학이 확정되면 프리셋으로 | `shoot.js` 렌더 확인 |
| 상위 원칙 | `references/philosophy.md`의 철학 슬롯 | — |

영감을 흡수할 때의 규칙(복제 금지, 원리만 추출, 기록)은 `references/philosophy.md`와 `references/inspiration-log.md`를 따른다.

## 요구 사항

Python 3.10+ (`python-pptx`, `xlsxwriter`, `openpyxl`, `lxml`, `Pillow`) · Node 18+ 와 Playwright(브라우저 테스트·스크린샷용, 없으면 `selftest.py --quick`) · 렌더 확인용 LibreOffice(`soffice`, 선택) · 폰트 Pretendard(없으면 시스템 한글 폰트로 대체)

## 알려진 한계

`CHANGELOG.md`의 "알려진 한계" 참고. 핵심: PowerPoint·Excel 실제 화면 미확인, 일부 형태는 타깃별 대체, 샘플 데이터는 모두 가상.
