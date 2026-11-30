# 변경 이력

## v1.0.3 (2026-11-30)
- **스킬 이름 변경**: `dataviz-marketing` → `dataviz-marketing-david` (폴더·`SKILL.md`의 `name`·호출 `/dataviz-marketing-david`·업데이트 스크립트 기본 경로)
- `update.sh`/`update.ps1`: 옛 이름 폴더가 있으면 백업(`~/.claude/skill-backups/dataviz-marketing-legacy-*`)으로 옮겨 같은 스킬이 두 번 로드되지 않게 함
- ⚠️ v1.0.2 이하 설치본의 `update.sh`는 옛 경로를 찾으므로 **1회 수동 재설치**가 필요 (README "이름 변경 안내")

## v1.0.2 (2026-11-30)
- `VERSION` 파일 추가, `selftest.py`가 VERSION과 CHANGELOG의 일치를 점검
- `update.sh`(macOS/Linux/Git Bash)·`update.ps1`(Windows): 설치 버전과 최신 버전을 비교해 스킬 폴더를 교체하고 기존 폴더는 `~/.claude/skill-backups/`로 백업 (`--check`로 비교만 가능)
- ⚠️ `update.ps1`은 PowerShell이 없는 환경에서 작성해 **실행 검증을 하지 못했다**

## v1.0.1 (2026-11-30)
- 스킬 폴더를 `.claude/skills/dataviz-marketing/`의 **실제 폴더**로 이동 (기존: `skills/` + 심볼릭 링크 → Windows에서 깨질 수 있음)
- 팔레트 검증기 경로의 하드코딩 제거: 동적 탐색(`DATAVIZ_VALIDATOR`, 프로젝트·사용자 스킬 폴더, 클라우드 번들)
- `build_all.py`는 기본적으로 저장된 `themes.json`을 사용 (`--themes`로 재생성) → 검증기 없는 PC에서도 빌드 가능
- `selftest.py`: 검증기가 없으면 테마 재생성만 건너뜀

## v1.0 (2026-11-30) — 첫 완성본

**차트 14종**: 시계열(라인), 교차 히트맵, 교차 버블(HTML), 효율 막대, 퍼널, 도넛, 트리맵, KPI 트리, 한국 지도, 워터폴, 나비 막대, 사분면 버블, 불렛, 범프
**세 타깃**: HTML 장표(1280×720) · PPT(네이티브 차트 우선) · 엑셀(네이티브 차트 우선, 불가능한 형태는 대체)
**스펙 공통화**: 스펙 JSON 한 개가 세 타깃을 구동 · 제목 숫자 자동 계산 `{{…}}` · 한국어 조사 자동 · 주장 검증 `checks`(15종) · 제목 폭 경고 · 표(접근성 트윈) 자동 생성
**테마**: 팬톤 영감 7종 + 기본, 라이트·다크 모두 검증(범주색 5슬롯) · 크리스프(기본)/소프트 · 다크는 선택
**HTML 기능**: 호버·키보드 툴팁, 표 보기, PNG(2x)/SVG/CSV 내보내기, 접근성 패턴, 범례 클릭 강조, 드래그 확대, 십자선 동기화, LTTB 다운샘플링, 결측 처리, X축 라벨 솎기, 이동평균·기준선
**도구**: `selftest.py`(자체 점검 35건), `build_all.py`, `selftest`가 쓰는 브라우저 테스트 3종
**문서**: `SKILL.md`(진입점) · `references/` 9종(철학·스펙·쿡북·디테일 체크리스트·팬톤/SS27·BIX5 벤치마크·영감 기록·외부 라이브러리)

### 알려진 한계 (다음 업데이트 후보)
- PowerPoint·Excel 실제 화면은 확인하지 못했다 (LibreOffice 렌더로만 확인)
- 교차 버블은 HTML 전용, 엑셀 사분면·불렛은 대체 형태, PPT·엑셀에는 패턴·확대·동기화 없음
- 빈 상태 화면, 누적 막대 연결선, 분포 차트(박스플롯·히스토그램), 롤리팝, 워드클라우드, 모션, 데이터 에디터, 로고 슬롯, 히어로 KPI·벤토 대시보드 템플릿, 차트 선택기 아이콘은 미구현
- SS27 시즌리스 3색 hex 미확보, Dribbble 레퍼런스 미분석, 철학 선언(`philosophy.md`) 미작성
- 샘플·데모 데이터는 모두 가상
