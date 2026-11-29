# BIX5 Chart SDK 벤치마크 — 반영 가능 항목 점검

대상: https://demo.bix5.net/SDK/index.html?product=Chart (BIXsoft, 2017 표기, 상용 라이선스 키 사용) · 확인일 2026-11-29

## 확인 범위 (먼저 읽을 것)

- 읽은 것: 진입 HTML, 좌측 메뉴 데이터(`sample_info.js`) 전체, Overview(차트 39종), **Funnel 1 샘플의 소스**.
- 읽지 않은 것: 나머지 샘플 페이지의 레이아웃·렌더 결과, 엔진(`BIX5.js`) 내부, 라이선스 약관, 실제 렌더 화면(스크린샷 비교).
- **상용 제품이다**(`BIX5License.js` 라이선스 키 필요). 이 스킬은 **기능 아이디어만 참고**하고 코드·이미지·에셋은 가져오지 않는다. 우리 구현은 처음부터 독자적으로 작성한다.
- 접속 경로: WebFetch는 막혀 있어 컨테이너의 curl로 받았다(세션을 `demo.bix5.net`만 허용하는 개인 환경 `test_260623-chart-reference`로 옮김).

## 제품 개요

- 구성: HTML5 Chart / Dashboard / Grid / MapChart (BIX5), jQuery 1.12 기반 데모, PDF 내보내기(jsPDF).
- 구조: **레이아웃(XML 문자열)과 데이터(JSON 배열)를 분리**해 `BIX5.chart.calls(id, {setLayout, setData})`로 주입. 샘플 페이지마다 Source/Layout/Data 탭의 **라이브 수정 적용** 패널이 있다.
- 규모: Types **36그룹 225샘플**, Features **21그룹 195샘플**.

## Types 36그룹 (메뉴 그대로)

Line(12), Column(16), Bar(15), Area(4), Pie(8), Bubble(3), Plot(3), Combination(10), From-To(6: Steps·WaterFall 포함), Radar(5), Target vs Actual(6), History(4), RealTime(3), Scroll(11), Event(6), Equalizer(3), BrokenAxis(10), Lollipop(3), Image(8), ImageMatrix(3), Wing(10), WindRose(3), Candlestick(9), TreeMap(5: Range·Drilldown·Industry·Dynamic), Bump(3), WordCloud(4: 한글 포함), Matrix(5), Pyramid(5: Funnel 1·2, Pyramid&Funnel, OverlayBubble), Histogram(5), Vector(3), ErrorBar(7), BoxPlot(2), Slide(2), Motion(7), RealTime-Premium(3), Gauge(13).

## Features 21그룹 (우리와 관련 큰 것 위주)

데이터 연동(String/URL/XML/JSON/CSV/HTML 표/동적 변경), 축 설정(눈금·Log·DateTime·듀얼·트리플), 선/범위/배경(한계선·상하한선·화살표 선·범위+선·십자선), 축 라벨(천단위·통화·날짜·회전·지그재그·**겹침 방지**·그룹핑·**자동 개행**), 시리즈 수치표시(내/외부·상/중/하·여백·소수점·사용자 정의), 시리즈 디자인(**조건별 색상 함수**), **추세선**(선형·이동평균·다항·지수·로그·거듭제곱), 데이터팁(축 기준/마우스 기준/사용자 정의), 이펙트(Interpolate·Zoom·Slide·Clip·Bounce), 범례(클릭 강조·해제·스크롤·마우스 오버), 제목/메모, **확대/축소**, 이벤트(드릴다운·차트 연동), **데이터 에디터**, **이미지/CSV 저장**, 대용량(3,000점), 여러 차트(**십자선 동기화**), 테마, **웹 접근성(패턴·스크린 리더)**, 기타(리사이즈·프리로더·**데이터 없음**).

## Funnel 샘플에서 읽은 것 (Pyramid2DChart, Funnel 1)

- 필드: `weightField`(값), `nameField`(이름), `enableSort`/`sortType`(정렬), 데이터 예: 웹사이트 방문 2000 → 다운로드 페이지 방문 1300 → 다운로드 585 → 구매 관심 272 → 구매 80.
- 형태 제어: `topRatio`/`bottomRatio`(위·아래 폭 비율, 깔때기 목 모양), 좌우/수직 비율 파라미터.
- 라벨: `labelPosition`= inside | callout, `calloutGap`/`calloutStroke`(연결선), **`alwaysShowInsideLabel` 기본 false = 안 맞으면 안쪽 라벨 생략**(우리 "측정 후 라벨" 규칙과 같은 사상), `labelJsFunction`/`fillJsFunction`(라벨·색 사용자 함수).
- 효과: `SeriesInterpolate`(1초 보간 등장). 색: 조각별 고정 색 4~5개.
- 한계로 보이는 점(샘플 기준): 단계 간 **전환율·이탈 수치 표기가 기본 기능에 없음**(라벨 함수로 직접 구성해야 함 — 확인된 건 샘플 설정뿐이며 엔진 전체는 미확인).

## 반영 판단

### A. 반영 권장 (우리 스킬에 없고, 마케팅 제안서에 효용 큼)

| # | BIX5 항목 | 우리 쪽 반영안 | 타깃 |
|---|---|---|---|
| 1 | Funnel/Pyramid (callout 라벨, 목 비율, 정렬, 조건 색) | **퍼널**: 중앙 정렬 막대+연결 리본, 전 단계 전환율 칩, 최저 전환 단계 강조, 목 비율 옵션, 라벨은 측정 후 안/바깥(callout) | HTML·PPT(도형)·엑셀(스택 막대 트릭) |
| 2 | WaterFall / Steps (From-To) | **워터폴**: 예산 증감·매출 브리지 | 3타깃 (엑셀은 스택 막대 트릭) |
| 3 | Plot-사분면 / Matrix | **우선순위 사분면**: 효율 × 규모 버블 (채널 포트폴리오) | HTML·PPT |
| 4 | Wing (bar/column 양방향) | **나비/토네이도 막대**: 전·후, 남·여, 목표·실적 대비 | 3타깃 |
| 5 | Bump (순위 변화) | **범프 차트**: 채널·브랜드 순위 변화 | HTML·PPT |
| 6 | Target vs Actual (Linear) | **불렛 차트**: KPI 달성도 (게이지 대신 meter/bullet) | 3타깃 |
| 7 | Stacked(연결선) | 누적 막대의 **단계 연결선** 옵션 (100% 누적 막대와 함께) | 3타깃 |
| 8 | BoxPlot / Histogram / ErrorBar | 분포 비교(캠페인별 ROAS 분포) | HTML·엑셀 |
| 9 | Lollipop | 효율 비교의 **얇은 대안 형태** (소프트 스타일과 잘 맞음) | HTML·PPT |
| 10 | WordCloud (한글) | 소셜 리스닝 키워드 시각화 (충돌 회피 배치 필요) | HTML·PPT |
| 11 | Motion (버블/막대 시간 이동) | 연도·월별 변화 애니메이션 (재생/일시정지, 접근성 대체 표 병행) | HTML |

### B. 기능 반영 권장 (차트 종류가 아닌 공통 기능)

| # | BIX5 기능 | 우리 쪽 반영안 |
|---|---|---|
| 1 | 한계선/상하한선/범위+선/화살표 선 | 현재 `band`만 있음 → **참조선·구간·화살표 주석을 일반화한 `refs` 스펙** |
| 2 | 라벨 겹침 방지·그룹핑·자동 개행·많은 라벨 처리 | X축 라벨 **자동 솎기/회전/개행**, 연·분기 그룹 라벨 (현재 전부 출력) |
| 3 | 추세선(이동평균·선형 등) | 라인·산점도에 `trend` 옵션 (이동평균 우선, 회귀는 R² 병기) |
| 4 | 십자선 동기화(여러 차트) | 소형 다중 차트·대시보드에서 **X축 동기화 호버** |
| 5 | 범례 클릭 강조·해제 | 범례 클릭 시 시리즈 강조/격리 (**색은 개체를 따라가는 규칙 유지**) |
| 6 | 확대/축소·스크롤·대용량 3,000점 | 긴 시계열 줌/팬 + **LTTB 다운샘플링** |
| 7 | 웹 접근성: 패턴(라인·컬럼·영역·파이), 수치값에 따른 패턴 | dataviz의 **텍스처 옵트인(45°/135°)** 을 실제 구현 — PPT는 네이티브 패턴 채움 가능 |
| 8 | 데이터 에디터·Source/Layout/Data 라이브 수정 | 쇼케이스에 **스펙·데이터 편집 패널**(티키타카·QA용) |
| 9 | 이미지/CSV/PDF 저장 | **내보내기**: PNG(2x)·SVG·CSV (제안서에 바로 붙이기) |
| 10 | 데이터 없음·null 보간 | **빈 상태·결측 처리**(끊기/보간/0 구분 표기) — 실데이터 필수 |
| 11 | 조건별 색상 함수 | `colorRule` (목표 달성/미달): 상태색+아이콘 규칙 준수 |
| 12 | 메모(주석)·배경 로고 | 주석 레이어 + **고객사 로고/워터마크 슬롯** |
| 13 | 데이터 연동(CSV/JSON/HTML 표/XML) | 로드맵의 **데이터 어댑터**와 일치 — CSV/JSON/표 붙여넣기 → 형태 추천 |
| 14 | 레이아웃/데이터 분리 | **공통 차트 스펙(JSON)** 1개로 HTML·PPT·엑셀 빌더를 구동 (지금은 빌더별 중복) |
| 15 | 한국형 포맷(원·천단위·`YYYY년 M월 D일`) | `fmt` 프리셋 확장 (원/억/만, 날짜, 퍼센트포인트) |

### C. 반영하지 않음 (우리 원칙과 충돌)

| BIX5 항목 | 이유 |
|---|---|
| 3D Column/Bar/Pie/Cylinder/Stacked 3D (수십 샘플) | 원근 왜곡으로 값 비교 불가, dataviz 안티패턴 |
| 듀얼·트리플 축 | **이중축 금지**(임의 정렬이 상관을 만들어냄) → 지수화 단일 축·소형 다중 차트로 대체 |
| Rainbow/Gradient 게이지 | 무지개 팔레트 금지 → meter/bullet |
| BrokenAxis(축 절단) | 막대 길이 왜곡 위험. 이상치 처리가 꼭 필요하면 **명시적 절단 표기+주석** 조건에서만 검토 |
| Bounce 이펙트 | 데이터와 무관한 장식 모션 |
| 파이 3D·Wedge·Dual Pie | 근접값 비교 불가 |

## 디자인 관찰 (확인된 범위)

- 2017년 시점의 UI(jQuery UI 탭·아코디언, Open Sans + 맑은 고딕). 차트 샘플의 기본 색은 중간 채도의 단색 4~5개 고정 목록 (`#68727C`, `#53BC9E`, `#A2D076`, `#F9AF46` 등).
- 테마 전환 버튼(default/pastel/simple)이 있었으나 퍼널 샘플에서는 주석 처리되어 있었다.
- 우리 쪽 차별점으로 유지: **색 검증(CVD·명도·채도)**, 한국어 액션 타이틀·단위 규칙, 다크·팬톤 테마, 3타깃 동시 출력, 맞을 때만 라벨.

## 제안 순서 (사용자 확인 필요)

1. **퍼널** (요청) — 위 A-1 + 전환율 칩·병목 강조를 기본으로
2. **공통 스펙(JSON) 도입** (B-14) — 이후 차트 추가 비용을 크게 줄임
3. 워터폴 → 나비 막대 → 사분면 버블 → 불렛
4. 공통 기능: 라벨 겹침 방지, `refs`, 내보내기(PNG/SVG/CSV), 추세선(이동평균), 패턴(접근성)
