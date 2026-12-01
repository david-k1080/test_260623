# 차트 스펙 (JSON) — 한 스펙이 HTML·PPT·엑셀을 모두 구동한다

```
spec/charts.json  ──resolve.py──▶  data/charts.resolved.json  ──▶  build_html.py / build_pptx.py / build_xlsx.py
 (직접 쓰는 것)    검증·파생 지표·제목 치환·주장 검증·표 생성        (모든 빌더가 이 파일 하나만 읽는다)
```

`python3 code/build_all.py --spec 내스펙.json` — 내 스펙으로 모든 테마×타깃을 빌드. 스펙이 틀리면 **빌드가 멈추고** 한국어로 이유를 알려 준다.
단일 파일만 필요하면: `python3 code/spec/resolve.py 내스펙.json /tmp/x.json` → `build_html.py --spec /tmp/x.json --out x.html` (PPT·XLSX도 `--spec`, `--out` 지원).
예시: `code/spec/example_minimal.json` (퍼널 + 막대, 내 데이터로 만든 2장짜리 덱) · `code/spec/example_uncertainty.json` (v1.1 구간 수염·속 빈 표식·숫자 기준선·통계 checks, 합성 데이터 4장).

## 왜 만들었나 (철학과 연결)

1. **제목의 숫자는 데이터에서 나온다.** 손으로 쓴 "평균의 1.7배"가 실제로는 틀렸던 경험(검색만 1.7배, 검색·커머스는 1.5배)을 구조로 막는다. 자리표시자 `{{…}}`를 쓰면 데이터가 바뀔 때 제목도 따라 바뀐다.
2. **제목의 주장은 데이터와 대조된다.** "연령이 오를수록 오프라인으로 무게가 옮겨 간다" 같은 문장은 `checks`로 검증한다. 어긋나면 빌드 실패 — 보기 좋은 거짓 장표를 못 만든다.
3. **바꾸는 곳이 한 군데.** 데이터·문구·옵션은 스펙에서, 색·톤은 테마에서, 형태는 렌더러에서. 사용자가 원하는 방향으로 키우기 쉽다 (`philosophy.md` §3).

## 스펙 구조

```jsonc
{
  "version": 1,
  "meta": { "deck": "덱 이름", "source": "출처: …" },          // source는 모든 장표 푸터에 표시
  "charts": [ { …차트… }, … ]
}
```

### 차트 공통 필드

| 필드 | 필수 | 설명 |
|---|---|---|
| `id` | ✅ | 고유 id (개체·시트 이름에 쓰임) |
| `type` | ✅ | `line` `heatmap` `bubbles` `bars` `funnel` `donut` `treemap` `tree` `map` `waterfall` `wing` `quadrant` `bullet` `bump` |
| `title` | ✅ | **액션 타이틀**(한 문장 결론). `{{…}}` 사용 가능. 폭 46단위 초과 시 경고 |
| `sub` | | 지표·단위·기간. `{{…}}` 사용 가능 |
| `eyebrow` | | 장표 상단 라벨 (`"03b  퍼널 전환"`). 엑셀 시트 이름의 기준 |
| `data` | ✅ | 형태별 데이터 (아래 표). `data_from: "다른id"`로 같은 데이터 재사용 |
| `options` | | 형태별 옵션 + 공통 `unit`, `metric` |
| `checks` | | 제목의 주장을 검증하는 규칙 목록 |
| `geo` | map만 | 지오메트리 이름 (`korea_provinces`) |

### 형태별 `data` / `options`

| type | data | 주요 options |
|---|---|---|
| `line` | `x:[]`, `series:[{name, values:[], muted?}]` | `unit`, `unitLabel`, `x_label`, `band:{from,to,label}`(구간 음영), `note:{i:"last"\|숫자, series, text}`(콜아웃) |
| `heatmap` / `bubbles` | `rows:[]`, `cols:[]`, `values:[[…]]` | `unit`, `digits`, `metric`, `colLabel`, `row_label` |
| `bars` | `items:[[이름, 값],…]`, `meta?:{이름:{lo,hi,p,n,def,status}}`(불확실성, 아래) | `unit`, `digits`, `highlight`(강조 개수), `metric`, `ref:{auto:"mean"\|"median", label}` 또는 `ref:{value:숫자, label}`, `better`(`"higher"` 기본 · `"lower"`) |
| `funnel` | `stages:[[이름, 값],…]` (뒤로 갈수록 작거나 같아야 함), `lead?:{label,value}` | `unit`, `lead`(문구) |
| `donut` | `items:[[이름, 값],…]` | `unit`, `center:{label,value}` |
| `treemap` | `groups:[{name, children:[[이름,값],…]}]` | `unit` |
| `tree` | `tree:{name, value, hl?, children?}` (`hl:true` = 강조 경로) | — |
| `map` | `values:{지역: 값}` | `unit`, `metric`, `labelShift:{지역:[dx,dy]}` |
| `waterfall` | `steps:[[이름,값,'total'?],…]` — 첫·끝은 `'total'`이고 **시작 + 증감 합 = 끝**이어야 함(아니면 오류) | `unit` |
| `wing` | `rows:[]`, `left:{name,values[]}`, `right:{name,values[]}` | `unit`, `digits`, `row_label` |
| `quadrant` | `points:[{name,x,y,size?, y_lo?,y_hi?, x_lo?,x_hi?, p?,n?,def?,status?},…]` | `x_label`, `y_label`, `size_label`, `x_unit`, `y_unit`, `x_ref`/`y_ref`(`"mean"`·`"median"`·숫자 — 라벨도 평균·중앙값·기준으로 구분), `x_ref_label`/`y_ref_label`(라벨 직접 지정), `quadrants:{tl,tr,bl,br}`(사분면 이름), `better` |
| `bullet` | `items:[{name,actual,target,unit?,lower_is_better?, lo?,hi?(실적 단위), p?,n?,def?,status?},…]` | — (달성률 = 실적÷목표, 낮을수록 좋은 지표는 목표÷실적. 실적 구간은 달성률 구간으로 바꿔 그림) |
| `bump` | `x:[]`, `series:[{name,ranks[]}]` — 각 시점의 순위는 1..N의 순열이어야 함 | `highlight`(강조 항목 이름) |

### 공통 옵션 (line)

| 옵션 | 설명 | HTML | PPT | 엑셀 |
|---|---|---|---|---|
| `trend:{series, window, label}` | 후행 이동평균 추세선 | ✅ | ✅ 네이티브 trendline | ✅ 네이티브 |
| `refs:[{kind:"hline", value, label}]` | 기준선(목표선 등). 현재 hline만 | ✅ | ✅ 도형 | ✅ 보조 시리즈 |
| X축 라벨 | 겹치면 자동 솎기(마지막 라벨은 유지) | ✅ | 네이티브 자동 | 네이티브 자동 |
| 값에 `null` | **결측**: 선을 끊어 그리고 표·툴팁에 `결측`/`—` 표기. `missing:"connect"`면 이어 그림 | ✅ | ✅ 빈 셀(끊김) | ✅ 빈 셀(끊김) |
| `zoom:true` | 드래그로 구간 확대, 더블클릭 복원 (이동평균은 전체 데이터로 계산) | ✅ | — | — |
| `maxPoints:N` | 점이 N개(기본 800)를 넘으면 LTTB로 그릴 점만 줄임(값은 유지) | ✅ | — | — |
| `sync:"그룹"` | 같은 그룹·같은 x 라벨의 차트끼리 호버 십자선 동기화 | ✅ | — | — |
| 범례 클릭 | 해당 시리즈 강조(나머지 흐리게, 색은 유지) | ✅ (자동) | — | — |

### 공통 옵션 (bars)

| 옵션 | 설명 |
|---|---|
| `highlight:N` | 상위 N개를 강조색으로 (기본 1) |
| `threshold:{value}` | 값이 임계값 이상이면 강조색 (상위 N 대신). 파생 키 `n_above`, `above_join`, `threshold_value` |
| `ref:{auto:"mean"\|"median", label}` | 기준선 = 표시값의 평균·중앙값. **비율 지표(CTR·CPA·ROAS)에는 쓰지 않는다** — '비율의 평균'은 합산 비율과 다르다 |
| `ref:{value:숫자, label}` (v1.1) | 기준선을 숫자로 지정. 비율 지표는 **합계로 계산한 값**(클릭 합 ÷ 노출 합)을 넣는다. 라벨 기본값 `기준 {{ref_value}}`, 툴팁은 '기준 대비'. 파생 키 `ref_value`, `n_above_ref`, `above_ref_join`, `n_below_ref`, `below_ref_join`, `top1_vs_ref` |

### 불확실성 표현 (v1.1) — 구간 수염 · 속 빈 표식

판정이 들어가는 장표(효율 비교·목표 달성·소재 지도)는 점 추정만으로 결론을 쓰지 않는다. 구간·확률·표본·정의를 데이터에 같이 넣으면 그림이 근거를 보여 주고, 통계 checks(아래)가 제목을 지킨다.

| 필드 | 뜻 | 쓰는 곳 |
|---|---|---|
| `lo`·`hi` | 구간 하한·상한 (값과 같은 단위). **수염**(양 끝 캡이 있는 선)으로 그린다. 구간 수준(90%·95%)은 `sub`에 적는다 | bars `meta`, bullet 항목(실적 단위), quadrant `y_lo`·`y_hi`(+ 선택 `x_lo`·`x_hi`) |
| `p` | 확률 (예: 최저 CPA 확률, 우위 확률). 0~1 | 셋 다 |
| `n` | 표본 (전환·클릭 수 등). 0 이상 | 셋 다 |
| `def` | 지표 정의 태그. 문자열 = 확인된 정의, `{key, confirmed:false}` = 미확인 | 셋 다 |
| `status` | `"hold"` = 판정 보류(속 빈 실선), `"lack"` = 데이터 부족(속 빈 점선·회색). 위치는 보이되 판정은 하지 않는다는 표시 | 셋 다 |

- 검사: 하한 > 상한·한쪽만 있음·`p`가 0~1 밖·알 수 없는 `status`는 빌드 중단. 값이 구간 밖이면 경고만(사후 구간이면 정상일 수 있음).
- 파생 키(bars·bullet·quadrant): `n_hold`, `hold_join`, `n_lack`, `lack_join` — 예: `보류 {{n_hold}}개`.
- 표 보기·CSV·엑셀 표에 구간·확률·표본·상태 열이 붙는다 (값이 있는 열만).
- 불렛: 보류·부족 항목은 칩이 `보류 93%`·`데이터 부족`(회색)으로 바뀌고 달성·미달을 말하지 않는다. 구간은 이름 아래 한 줄로도 적는다(내보낸 그림에 남게).

| 표현 | HTML | PPT | 엑셀 |
|---|---|---|---|
| 막대 수염 | ✅ SVG | ✅ 네이티브 오차 막대(사용자 지정 값) · 값 라벨은 수염 끝 바깥으로 밀어 글자로 씀 | ✅ 네이티브 오차 막대(표의 `수염 +`·`수염 −` 열 참조) · 값 라벨은 막대 안 시작점 |
| 사분면 수염 | ✅ 세로(y)·가로(x) | ✅ 네이티브 오차 막대 (점 뒤) | ✅ 네이티브 오차 막대 |
| 불렛 수염 | ✅ | ✅ 도형(선 + 캡) | ✅ 열 차트 오차 막대(달성률 구간 수식) |
| 속 빈 표식 | ✅ 막대·점·불렛 + 범례 | ✅ 채움 없음 + 테두리(점선) | ✅ 채움 없음 + 테두리(점선), 사분면은 보류·부족을 별도 시리즈로 |

### 자리표시자 문법

`{{키}}` · `{{키:서식}}` · `{{키@조사}}` · `{{키:서식@조사}}`

- **서식**: `pct0`(36%) `pct1`(71.8%) `spct0`(+36%) `n`(1,234) `n1`(1,234.5) `x1`(3.0x) `floor1`(1.5, 내림) `ko`(1,240만·3.5억) `krw`(1,240만원) `kdate`(2026-11-30 → 2026년 11월 30일) `raw`
- **조사**(받침에 따라 자동): `이/가` `은/는` `을/를` `와/과` `으로/로` — 숫자·`%`도 읽는 소리 기준 (예: `46%` → `를`, `7월` → `을`).
- **자동 제공 키** (형태별): 
  - 공통: `unit`, `metric`
  - line: `last_label`, `s0_name`, `s0_last`, `yoy_last`, `band_label`, `band_from_label`, `band_to_label`
  - heatmap/bubbles: `best_row`, `best_col`, `best_pair`, `max_val`, `mean`
  - bars: `mean`, `top1_name`, `top1`, `top2_join`, `top2_min_ratio`, `bottom3_join`, `n`, (ref가 있으면) `ref_value`, `n_above_ref`, `above_ref_join`, `n_below_ref`, `below_ref_join`, `top1_vs_ref`
  - funnel: `worst_index`, `worst_name`, `worst_prev_name`, `worst_conv`, `worst_leak`, `worst_leak10`, `worst_leak_count`, `overall`, `first_name`, `last_name`, (lead가 있으면) `lead_label`, `lead_value`, `ctr`
  - donut: `total`, `top1_name`, `top2_join`, `top2_share`
  - treemap: `total`, `top1_name`, `top1_share`, `top3_share`
  - tree: `root_name`, `root_value`, `hl_path`
  - map: `top3_join`, `bottom3_join`, `top1_name`, `max_val`, `min_val`
  - line(추가): `s0_first`, `growth_total`, (refs가 있으면) `ref_value`, `cross_label`(기준선을 처음 넘은 시점)
  - waterfall: `start`, `end`, `start_name`, `end_name`, `change`, `change_pct`, `up_name`, `up_value`, `down_name`, `down_value`, `n_up`, `n_down`
  - wing: `left_name`, `right_name`, `max_gap_row`, `max_gap`, `max_gap_side`, `max_gap_index`
  - quadrant: `x_ref`, `y_ref`, `x_ref_label`, `y_ref_label`, `tl_join`·`tr_join`·`bl_join`·`br_join`, `n_tl`… (중앙값은 짝수 개면 가운데 두 값의 평균)
  - bars·bullet·quadrant(v1.1): `n_hold`, `hold_join`, `n_lack`, `lack_join`
  - bullet: `n`, `met`, `worst_name`, `worst_ach`, `best_name`, `best_ach`
  - bump: `rise_name`, `rise_from`, `rise_to`, `rise_steps`, `first_label`, `last_label`, `last_top_name`
- 없는 키를 쓰면 **사용 가능한 키 목록과 함께** 오류가 난다.

### 주장 검증 `checks`

| kind | 인자 | 검증 |
|---|---|---|
| `argmax_cell` | `row`, `col` | 최고 셀이 그 위치인가 (heatmap/bubbles) |
| `increasing` / `decreasing` | `col` 또는 `row` | 값이 단조 증가/감소하는가 |
| `top_is` | `names:[…]` | 상위 N개가 그 이름들인가 (bars/donut/treemap/map) |
| `worst_is` | `name` | 최저 전환 단계가 그 단계인가 (funnel) |
| `ratio_increases` | `a`, `b`, `from` | 두 시리즈의 비율이 기준 시점보다 마지막에 커졌는가 ("격차를 벌렸다") |
| `stays_above_ref` | — | 첫 시리즈가 기준선(refs[0])을 처음 넘은 뒤 계속 위에 있는가 ("넘어섰다") |
| `biggest_up_is` / `biggest_down_is` | `name` | 워터폴에서 가장 크게 늘린/줄인 항목 |
| `max_gap_is` | `row` | 윙에서 격차가 가장 큰 행 |
| `quadrant_is` | `quadrant`(tl/tr/bl/br), `name` | 항목이 그 사분면에 있는가 |
| `rank_up_is` | `name` | 범프에서 가장 크게 오른 항목 |
| `worst_ach_is` | `name` | 불렛에서 달성률이 가장 낮은 항목 |

**통계 checks (v1.1)** — 점 추정이 아니라 구간·확률·표본·정의가 주장을 받쳐 주는지 본다 (bars·bullet·quadrant, `robust_top_is`는 bump도).

| kind | 인자 | 검증 | 막는 주장 |
|---|---|---|---|
| `prob_at_least` | `name`·`names`(없으면 전체), `min` | 확률 `p`가 문턱 이상인가 (없으면 실패) | 확률이 낮은 '1위'·'최고'·'확대' |
| `ci_excludes_ref` | `name`, `ref?`, `better?` | 구간 전체가 기준의 좋은 쪽에 있는가. 기준 = bars `ref.value` · bullet 목표 · quadrant `y_ref` (또는 `ref`로 지정). 방향 = `better`(bullet은 `lower_is_better`) | 구간이 기준을 걸치는데 '평균보다 낫다'·'목표 달성' |
| `min_volume` | `name`·`names`(없으면 전체), `min` | 표본 `n`이 문턱 이상인가 | 표본이 적은 항목에 대한 단정 |
| `robust_top_is` | `name`, `better?` | 점 추정 1위이고, 그 구간의 나쁜 쪽 끝이 다른 모든 항목의 좋은 쪽 끝보다 나은가. bump는 모든 시점(기준) 1위인가 | 구간이 겹치는 '압도적 1위'·기준을 바꾸면 뒤집히는 '1위' |
| `same_definition` | `names?` | 지표 정의 `def`가 모두 같고 확인됐는가 | 정의가 다른 매체끼리의 VTR·조회 순위 |

실패하면 `스펙 오류: [xt] 제목의 주장이 데이터와 어긋납니다 — 최고 셀이 20대 × SNS (7.9)인데 20대 × 검색(이)라고 주장함` 식으로 멈춘다. 임시로 경고만 받으려면 `--lenient`.

## 타깃별 지원 현황

| type | HTML | PPT | 엑셀 |
|---|---|---|---|
| line · bars · donut · funnel · heatmap · treemap · tree · map | ✅ | ✅ (네이티브 또는 도형) | ✅ (네이티브 또는 대체) |
| waterfall | ✅ | ✅ 네이티브 누적 막대 + 값 라벨 도형 | ✅ 네이티브 + 수식 |
| wing | ✅ | ✅ 네이티브 | ✅ 네이티브 |
| quadrant | ✅ | ✅ 네이티브 버블 + 기준선 도형 | ⚠️ 산점도로 대체 (버블 크기는 엑셀 미지원, 표에 크기 열) |
| bullet | ✅ | ✅ 도형 | ⚠️ 표 + 열 차트 + 100% 선으로 대체 |
| bump | ✅ | ✅ 네이티브 | ✅ 네이티브 |
| bubbles | ✅ | ✗ 건너뜀 | ✗ 건너뜀 |
| 구간 수염·속 빈 표식 (bars·bullet·quadrant) | ✅ | ✅ 네이티브 오차 막대·도형 | ✅ 네이티브 오차 막대 |

**HTML 전용 기능**: 내보내기(PNG 2x·SVG·CSV 버튼), 접근성 패턴(45°/135° 빗금 토글), 호버·키보드 툴팁, 소프트 스타일의 곡선·글로우.

## 새 차트 유형 추가 (사용자가 키우는 방법)

한 유형 = **4곳**. 모두 "함수 하나 + 등록 한 줄".

| 어디 | 무엇을 | 등록 |
|---|---|---|
| `spec/resolve.py` | `TYPES`에 추가, `validate`에 데이터 모양 검사, `derive`에 파생 지표, `make_table`에 표 | 코드 안 분기 |
| `html/vizkit.js` | 차트 함수 작성 | `Viz.register("type", (host, c) => …)` 또는 `RENDERERS` |
| `pptx/build_pptx.py` | `s_<type>(spec, n)` | `RENDERERS` 딕셔너리 |
| `xlsx/build_xlsx.py` | `x_<type>(ch)` | `RENDERERS` 딕셔너리 (`None`이면 "미지원"으로 건너뛰고 알림) |

지원하지 않는 타깃은 조용히 틀리지 않는다: 빌더가 `[skip] xt2 (bubbles): pptx 미지원 형태`를 출력한다. (현재 `bubbles`는 HTML 전용.)
HTML에서 등록되지 않은 type은 `지원하지 않는 차트 type 'x' (등록된 type: …)` 오류를 낸다.

## 한계

- **빈 상태 화면**(데이터가 비었을 때 '데이터 없음' 표시)은 아직 없다. 값이 전부 비면 빈 축만 그려진다. 일부 결측은 위 표처럼 처리된다.
- 결측 구간에서도 **이동평균선은 유효한 윈도우만 이어 그린다**(결측을 건너 연결).
- 확대·동기화·다운샘플링·범례 강조·내보내기·패턴은 **HTML 전용**이다.

- **제목 폭 점검은 어림값**이다(한글 1.0·영문숫자 0.55·공백 0.3 단위, 한계 46). 폰트가 바뀌면 달라질 수 있다.
- **조사 자동화**는 한글·숫자·`%` 기준이다. 영문 단어는 받침 없음으로 간주한다 (예: "CPA"는 "…가").
- `checks`는 점 추정 12종 + 통계 5종이다. 데이터 해석이 필요한 주장(예: "수도권")은 직접 쓴 문구로 남으며 검증되지 않는다.
- 통계 checks는 **스펙에 넣은 구간·확률을 믿는다**. 구간을 어떻게 계산했는지(사전분포·수준)는 검증하지 않으므로 `sub`에 적는다.
- 엑셀 막대 차트에는 기준선을 그리지 못한다(가로 막대 + 세로선 결합 미지원) → 표 아래 '기준선' 행과 '기준 대비' 열로 대신한다.
- PPT 막대에 수염·상태가 있으면 값 라벨을 수염 끝 바깥으로 옮기려고 글자로 쓴다(데이터를 고쳐도 라벨은 그대로). 수염·상태가 없으면 예전처럼 값과 연결된 라벨이다.
- 스펙 스키마 검증은 필수 항목·데이터 모양 위주다 (JSON Schema 파일은 아직 없다).
