---
name: dataviz-marketing-david
description: 마케팅 제안서·리포트용 차트를 스펙(JSON) 하나로 HTML 장표·PPT(네이티브)·엑셀에 동시에 만드는 스킬. 시계열, 교차분석(히트맵·버블), 효율 비교(랭킹 막대), 퍼널, 구성비(도넛), 트리맵, KPI 트리, 한국 지도, 워터폴, 나비 막대, 사분면, 불렛(KPI 달성도), 범프를 다룬다. 제목의 숫자는 데이터에서 자동 계산하고 제목의 주장은 데이터와 대조해 어긋나면 빌드를 멈춘다. dataviz 스킬의 확장판으로 색·마크 규격을 따르고, 팬톤 영감 테마(라이트·다크 검증)와 한국어 제안서 디테일(액션 타이틀, 억/만 단위, 조사 자동, 맞을 때만 라벨)을 더했다. 차트, 그래프, 도표, 장표용 차트, PPT 차트, 엑셀 차트, 히트맵, 퍼널, 워터폴, ROAS, 전환율, 캠페인 성과 리포트 요청에 사용한다.
---

# dataviz-marketing-david

> **버전**: `VERSION` 파일 (현재 버전과 변경 이력은 `CHANGELOG.md`). 업데이트: `update.sh`(macOS/Linux/Git Bash) 또는 `update.ps1`(Windows) — 설치된 버전과 최신 버전을 비교해 교체하고 기존 폴더는 백업한다. 업데이트 후에는 Claude Code 창을 새로 시작해야 반영된다.

> **상위 규칙 (먼저 읽을 것): `references/philosophy.md`** — 영감은 학습하되 **복제하지 않고**, 사용자의 철학을 거쳐 독자 구현으로 승화한다. 사용자가 원하는 방향으로 언제든 업그레이드할 수 있는 구조를 유지한다. 새 차트·디자인·기능을 만들기 전에 철학 슬롯과 충돌하는지 확인하고, 영감을 흡수했다면 `references/inspiration-log.md`에 원리·결정·구현 위치를 기록한다. 철학이 확정되지 않은 부분은 사용자에게 먼저 묻는다.

`dataviz` 스킬(형태 → 색 역할 → **검증** → 마크 규격 → 호버 → 접근성)을 **먼저** 따른다. 이 스킬은 그 위에 세 가지를 얹는다.

1. **출력 타깃 분기**: 같은 데이터를 HTML 장표 / PPT / 엑셀 중 어디에 넣느냐에 따라 구현이 갈린다 → `references/cookbook.md`
2. **한국어 제안서 디테일**: 같은 차트도 이 체크리스트를 통과해야 "고급져 보인다" → `references/polish-checklist.md`
3. **팬톤 컬러 테마 + 소프트(곡선·타원) 디자인**: 분위기 색(팬톤)과 데이터 색(검증)을 분리해서 쓰는 방식 → `references/pantone-and-soft.md`
4. **차트 스펙(JSON)**: 한 스펙이 HTML·PPT·엑셀을 구동하고, 제목의 숫자는 데이터에서 자동 계산되며, 제목의 주장은 데이터와 대조된다 → `references/spec.md`
5. **검증 루프**: 만들고 → 렌더하고 → 눈으로 보고 → 고친다. (아래 절차 5)

## 절차

1. **형태 고르기** — 데이터의 일이 형태를 정한다. 마케팅 7종 매핑:

   | 일 | 형태 | 코드 |
   |---|---|---|
   | 시간에 따른 변화, 전년 대비 | 라인 (강조형: 올해 = 강조색, 비교 = 회색) + 캠페인 구간 음영 | `Viz.line` / `s_line` / `01_시계열` |
   | 두 범주 변수의 관계 (연령 × 채널) | 교차 히트맵 (셀에 수치, 합계 행·열) 또는 **버블 매트릭스** (원 면적 = 값, 부드러운 버전) | `Viz.heatmap` / `Viz.bubbles` / `s_heat` / `02_교차분석` |
   | 효율 순위 비교 | 랭킹 가로 막대 + 기준선(평균·중앙값·**숫자** — 비율 지표는 합계로 계산한 값), 상위만 강조, 구간 수염 | `Viz.bars` / `s_bar` / `03_효율비교` |
| 증감의 합산 구조 (A→B 변화 요인) | **워터폴**: 시작 합계 → 증감 → 끝 합계, 합계 불일치는 스펙 오류 | `Viz.waterfall` / `s_waterfall` / `x_waterfall` |
| 두 집단의 항목별 비교 | **나비(윙) 막대**: 가운데 라벨, 양쪽 같은 스케일, 최대 격차 행 강조 | `Viz.wing` / `s_wing` / `x_wing` |
| 포트폴리오 우선순위 (효율 × 규모) | **사분면 버블**: 평균·중앙값·숫자 기준선(라벨로 구분), 이야기 사분면만 강조색, 라벨 겹침 회피, 구간 수염·속 빈 원(판정 보류·데이터 부족) | `Viz.quadrant` / `s_quadrant` / `x_quadrant`(대체) |
| KPI 달성도 | **불렛**: 목표=100% 정규화 + 달성/미달 칩(색+글자), 실적 구간 → 달성률 수염, 보류·부족은 회색 칩 | `Viz.bullet` / `s_bullet` / `x_bullet`(대체) |
| 시점별 순위 변화 | **범프**: 강조 1개만 색, 점 안에 순위 | `Viz.bump` / `s_bump` / `x_bump` |
| 단계별 전환·이탈 | **퍼널**: 중앙 정렬 막대(너비 ∝ 값) + 단계 리본 + 전 단계 전환 칩 + 최저 전환(병목) 강조 + 서수 칩 | `Viz.funnel` / `s_funnel` / `03b_퍼널` |
   | 전체 대비 구성 (≤ 5조각, 한눈에) | 도넛 + 값 리스트. 6개 이상·근접값 비교는 랭킹 막대 | `Viz.donut` / `s_donut` / `04_구성비` |
   | 계층 구성 (매체군 › 매체) | 트리맵 (맞을 때만 라벨) | `Viz.treemap` / `s_treemap` / `05_트리맵(대체)` |
   | 지표 분해 (매출 = 방문 × 전환 × 객단가) | KPI 드라이버 트리, 핵심 경로만 강조 | `Viz.tree` / `s_tree` / `06_KPI트리` |
   | 지역 비교 | 단계구분도 + 순위 리스트 (상호 하이라이트) | `Viz.choropleth` / `s_map` / `07_지도` |

   차트가 아닌 경우: 숫자 하나가 메시지면 스탯 타일 / 히어로 숫자 (dataviz 규칙).
2. **색은 마지막, 그리고 계산한다** — `scripts/validate_palette.js` (dataviz 스킬 폴더)로 범주 팔레트 검증. 기본 팔레트는 dataviz 레퍼런스와 같다. **팬톤 테마**(`cloud`·`mocha`·`peach`·`peri`·`viva`·`ss27blue`·`ss27citrus`; SS27 목록과 hex 신뢰도는 `references/ss27-colors.md`)는 앵커 색의 색상을 지키며 명도·채도만 끌어올려 검증을 통과시킨 값이다(`code/design/make_themes.py`). 테마의 `validated_slots` 이내만 쓴다. **기본은 크리스프·라이트**이며, 소프트(곡선·글로우)와 다크는 사용자가 선택해서 바꾼다(OS 다크 설정을 따르지 않음).
3. **스펙 작성** → `code/spec/charts.json`(또는 `--spec 내스펙.json`)에 데이터·제목 템플릿·`checks`를 쓴다 (`references/spec.md`). 제목에 숫자를 손으로 쓰지 말고 `{{…}}`로 쓴다.
   - **판정이 들어가는 장표**(1위·목표 달성·확대 소재)는 구간(`lo`·`hi`)·확률(`p`)·표본(`n`)·정의(`def`)·상태(`status`)를 데이터에 같이 넣고, 제목의 주장은 **통계 checks**(`prob_at_least`·`ci_excludes_ref`·`min_volume`·`robust_top_is`·`same_definition`)로 지킨다. 그림에는 수염과 속 빈 표식이 그려진다 (v1.1, 예시 `code/spec/example_uncertainty.json`).
3b. **타깃 선택** → `references/cookbook.md`의 해당 열 코드를 가져온다. 타깃에서 불가능한 형태는 표의 "대체" 방식을 쓰고, 사용자에게 한계를 한 줄로 알린다.
4. **디테일 체크리스트 통과** → `references/polish-checklist.md` (액션 타이틀, 숫자 포맷, 라벨 측정, 다크 모드, 표 보기 등).
5. **렌더해서 눈으로 확인** — 검증기는 색만 본다. 레이아웃은 직접 본다.
   - HTML: `node code/html/shoot.js <html> <outDir> light|dark [테마id] [슬라이드id]` (Playwright, 슬라이드별 PNG + 콘솔 에러)
   - PPTX / XLSX: `soffice --headless --convert-to pdf <file>` → `pdftoppm -png`
   - Windows에 soffice·Playwright가 없으면: PowerPoint COM `Slide.Export(png, "PNG", 1600, 900)`, Excel COM `ExportAsFixedFormat(0, pdf)` → pymupdf로 PNG, HTML은 브라우저로 열어 콘솔 에러 확인
   - 큰 수에 천 단위 쉼표, 정수 서식 끝의 마침표, 막대 이름 잘림, 음수 막대 색 반전(PPT), 범례 항목 나열(단일 시리즈)도 본다.
   - 라벨 겹침, 잘림, 제목 2줄 충돌, 자동 생성 차트 제목, 커넥터 그림자를 특히 본다.

## 빠른 시작 — 새 덱 만들기

1. `code/spec/example_campaign_review.json`을 복사해 데이터·제목 템플릿을 바꾼다 (제목 숫자는 `{{…}}`, 주장은 `checks`).
2. `python3 code/build_all.py --spec 내스펙.json` — 틀리면 한국어로 이유를 알려 주고 멈춘다. 한 장만 보려면 `spec/resolve.py` → `build_html.py --spec … --out …`.
3. HTML(`showcase/showcase.html`)에서 테마·스타일(크리스프/소프트)·라이트/다크·접근성 패턴을 고르고 PNG/SVG/CSV로 내보낸다. PPT·엑셀은 `showcase/pptx|xlsx/<테마>.*`.
4. 결과를 눈으로 확인한다(`shoot.js`, soffice → pdf). 적용 예시: `showcase/demo/campaign_review.*` (6장짜리 캠페인 성과 리뷰), `showcase/demo/uncertainty.*` (4장, 구간 수염·속 빈 표식·숫자 기준선, 합성 데이터).

## 이 스킬에서 어긴 적 없는 규칙 (요약)

- 이중축 금지, 범주 8색 초과 금지, 색은 개체를 따라간다(순위 따라 바뀌지 않음), 텍스트는 잉크색 (시리즈색 금지)
- 마크 얇게, 막대 ≤ 24px·끝 4px 둥글게, 선 2px+, 끝점 링 2px, 그리드는 실선 헤어라인
- 라벨은 선택적으로, 마크 안 라벨은 **측정해서 맞을 때만**
- 툴팁은 보조일 뿐 — 값은 항상 직접 라벨/표 보기로도 읽힌다. 툴팁 DOM은 `textContent`만
- 단, **교차 히트맵은 셀마다 수치를 싣는다** (표+차트 하이브리드가 목적이므로 dataviz의 "모든 점에 숫자 금지"의 의도적 예외. 스케일 범례와 최고 셀 표시를 반드시 함께)

## 검증 상태 (정직하게)

| 산출물 | 렌더 확인 | 비고 |
|---|---|---|
| `showcase/showcase.html` 8종 × 테마 8 × 크리스프/소프트 × 라이트/다크 | ✅ Chromium: cloud는 전 슬라이드 라이트·다크·소프트 확인, SS27 2종은 시계열 슬라이드 라이트·다크 확인 | 호버/키보드 동작은 코드 경로만 구현, 자동 테스트 없음. 나머지 테마·슬라이드 조합은 눈으로 전수 확인하지 않음 |
| `showcase/pptx/<테마>[-dark][-soft].pptx` 7장 | ✅ cloud(라이트/다크) 등 일부 LibreOffice 렌더 확인, 나머지는 같은 코드로 생성만. v1.0.4: cloud 13장·데모 6장 Windows PowerPoint 렌더 확인 | 다른 테마·다크·소프트는 PowerPoint 미확인. 도넛 구멍 크기(`holeSize` 74%)는 PowerPoint에서 반영 확인 |
| `showcase/xlsx/<테마>.xlsx` 7시트 (라이트만) | ✅ cloud 렌더 확인. v1.0.4: cloud·데모 Windows Excel 렌더(PDF) 확인 | 수식 캐시값을 넣어 미리보기에서도 정상. 다른 테마는 Excel 미확인 |
| `references/external-libs.md` 스니펫 | ⚠️ 미실행 | 버전 고정 후 실행 검증 필요 |
| 새 차트 5종 (워터폴·윙·사분면·불렛·범프) | ✅ HTML·PPT(LibreOffice)·XLSX(LibreOffice) 렌더 확인, 데모 덱으로 3타깃 빌드. v1.0.4: 실제 결산 덱(막대·윙·불렛·선·워터폴 7장)과 데모를 PowerPoint·Excel로 렌더 확인 | 엑셀 사분면·불렛은 대체 형태 (v1.1: 엑셀 불렛 대체 차트 축이 140%에서 잘리던 것 → 최대 달성률·구간에 맞춤) |
| 공통 기능 (내보내기·패턴·추세선·기준선·라벨 솎기) | ✅ 브라우저에서 CSV/SVG/PNG Blob 생성과 패턴 토글 확인, 추세선·기준선은 3타깃 렌더 확인 | 패턴·내보내기·라벨 솎기는 HTML 전용 |
| 스펙 해석기 `code/spec/resolve.py` | ✅ 정상 스펙 14종 빌드, 부정 테스트 3종(주장 불일치·없는 키·퍼널 단조 위반) 통과, 사용자 예시 스펙 2종으로 3타깃 빌드 | `checks`는 점 추정 12종 + 통계 5종, 제목 폭 점검은 어림값 |
| 불확실성 표현 (v1.1: 구간 수염·속 빈 표식·숫자 기준선·통계 checks) | ✅ `selftest.py` 4b(통계 checks 통과·중단 11건, PPT·엑셀 오차 막대·속 빈 표식·기준선 XML 점검), 예시 덱 4장을 Windows PowerPoint·Excel(전체 재계산)·Chromium(라이트·다크)으로 렌더 확인 | 소프트·다른 테마·다크 PPT는 생성만. 통계 checks는 스펙의 구간·확률을 믿는다(계산법은 검증 안 함) |
| `Viz.register` / `Viz.render` | ✅ 등록·렌더·미등록 type 오류를 브라우저에서 확인 (`html/spec_test.js`) | |
| `references/inspiration-log.md` (Pinterest 25핀, BIX5) | ✅ 관찰·원리화 | Pinterest는 54핀 중 25핀만 확인, Dribbble은 봇 확인으로 미분석 |

## 폰트

Pretendard 기준 (OFL 라이선스). PPT/엑셀은 폰트 이름만 지정되므로 **받는 PC에 없으면 맑은 고딕 등으로 대체**되어 줄바꿈이 달라진다. 납품 시 폰트 설치 안내 또는 임베드를 확인한다.
