# dataviz-marketing

마케팅 제안서용 차트 스킬셋. 같은 샘플 데이터로 **HTML 장표 · PPT · 엑셀** 세 타깃을 동시에 만든다.

```
SKILL.md                       스킬 진입점 (절차, 형태 매핑, 검증 상태)
references/
  spec.md                      차트 스펙(JSON) 문법·자리표시자·주장 검증·새 차트 유형 추가법
  philosophy.md                상위 규칙: 복제 금지·승화, 철학 슬롯, 업그레이드 확장 지점  ← 먼저 읽기
  inspiration-log.md           영감 기록부(BIX5·Pinterest·Dribbble): 원리·결정·구현 위치
  bix5-benchmark.md            BIX5 SDK 기능 목록과 반영 판단
  polish-checklist.md          시각적 완성도 디테일 규칙 (이 스킬의 차별화 핵심)
  pantone-and-soft.md          팬톤 테마(분위기 색 vs 데이터 색)와 소프트 곡선·타원 디자인
  ss27-colors.md              Pantone SS27 10+5색: 코드·hex와 검증 수준(검색 기반)
  cookbook.md                  목적 × 타깃 매트릭스, 한계와 우회
  external-libs.md             Chart.js/ECharts 등 비교 + 초기 조사 코드 정정 (미실행)
code/
  tokens.py                    색·폰트·squarify·use_theme (HTML CSS 변수와 동일 값)
  spec/                        charts.json(직접 쓰는 스펙), resolve.py(해석·검증), example_minimal.json
  data/                        korea_provinces.json, ss27_palette.json, themes.json·charts.resolved.json(생성물)
  design/                      oklch.py(보정), make_themes.py(팬톤 앵커 → 검증 통과 테마)
  build_all.py                 모든 테마 × 타깃 일괄 빌드
  html/                        vizkit.js, showcase.template.html, build_html.py, shoot.js
  pptx/build_pptx.py
  xlsx/build_xlsx.py
showcase/                      showcase.html(14종), pptx/<테마>[-dark|-soft].pptx, xlsx/<테마>.xlsx, demo/(캠페인 성과 리뷰 적용 예시), previews/
.claude/skills/dataviz-marketing  → skills/dataviz-marketing (스킬 등록용 링크)
```

## 빌드

```bash
python3 code/build_all.py [--spec 내스펙.json]   # 테마 검증 → 스펙 해석 → HTML + (테마 × PPTX/XLSX) 일괄
python3 code/html/build_html.py    # → showcase/showcase.html  (단독 실행, 기본 크리스프·라이트, 상단에서 테마·스타일·다크 선택)
python3 code/pptx/build_pptx.py viva [dark] [soft]   # → showcase/pptx/viva[-dark][-soft].pptx  (기본: 라이트·크리스프)
python3 code/xlsx/build_xlsx.py viva   # → showcase/xlsx/viva.xlsx
node code/html/shoot.js showcase/showcase.html showcase/previews light cloud   # 스크린샷 (playwright)
```

## 로드맵 (다음 티키타카 후보)

0. 남은 BIX5 항목: 결측·빈 상태 처리, 확대/축소·대용량(LTTB), 십자선 동기화, 범례 클릭 강조, 롤리팝·BoxPlot·워드클라우드, 고객사 로고 슬롯, 데이터 에디터, 히어로 KPI·벤토 대시보드 템플릿, 차트 선택기 아이콘, 패턴의 PPT 적용
0. SS27 시즌리스 3색 hex 확보(Pantone 공식 접속 허용 시), 5슬롯 이상 범주 팔레트, 엑셀 다크 시트
1. 차트 유형 추가: 덤벨(전→후), 버블/산점도, 100% 누적 막대, 워터폴(예산 증감), 간트(캠페인 일정)
2. 데이터 어댑터: 엑셀/CSV 입력 → 차트 형태 자동 추천 → 스펙 생성 (스펙 공통화는 완료)
3. 브랜드 테마: 이노레드 팔레트를 `tokens.py` + CSS 변수에 주입하고 `validate_palette.js`로 순서 재검증
4. PPT 정밀화: 실제 PowerPoint 렌더 확인, 도형 차트의 데이터 연동(그룹·명명 규칙 유지)
5. 자동 검증: 라벨 겹침·잘림 감지, 호버/키보드 E2E 테스트, 접근성 스캔
6. 폰트 임베드 / 대체 폰트 줄바꿈 점검
