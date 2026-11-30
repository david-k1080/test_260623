# 차트 스펙 (JSON) — 한 스펙이 HTML·PPT·엑셀을 모두 구동한다

```
spec/charts.json  ──resolve.py──▶  data/charts.resolved.json  ──▶  build_html.py / build_pptx.py / build_xlsx.py
 (직접 쓰는 것)    검증·파생 지표·제목 치환·주장 검증·표 생성        (모든 빌더가 이 파일 하나만 읽는다)
```

`python3 code/build_all.py --spec 내스펙.json` — 내 스펙으로 모든 테마×타깃을 빌드. 스펙이 틀리면 **빌드가 멈추고** 한국어로 이유를 알려 준다.
단일 파일만 필요하면: `python3 code/spec/resolve.py 내스펙.json /tmp/x.json` → `build_html.py --spec /tmp/x.json --out x.html` (PPT·XLSX도 `--spec`, `--out` 지원).
예시: `code/spec/example_minimal.json` (퍼널 + 막대, 내 데이터로 만든 2장짜리 덱).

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
| `bars` | `items:[[이름, 값],…]` | `unit`, `digits`, `highlight`(강조 개수), `metric`, `ref:{auto:"mean", label}` |
| `funnel` | `stages:[[이름, 값],…]` (뒤로 갈수록 작거나 같아야 함), `lead?:{label,value}` | `unit`, `lead`(문구) |
| `donut` | `items:[[이름, 값],…]` | `unit`, `center:{label,value}` |
| `treemap` | `groups:[{name, children:[[이름,값],…]}]` | `unit` |
| `tree` | `tree:{name, value, hl?, children?}` (`hl:true` = 강조 경로) | — |
| `map` | `values:{지역: 값}` | `unit`, `metric`, `labelShift:{지역:[dx,dy]}` |
| `waterfall` | `steps:[[이름,값,'total'?],…]` — 첫·끝은 `'total'`이고 **시작 + 증감 합 = 끝**이어야 함(아니면 오류) | `unit` |
| `wing` | `rows:[]`, `left:{name,values[]}`, `right:{name,values[]}` | `unit`, `digits`, `row_label` |
| `quadrant` | `points:[{name,x,y,size?},…]` | `x_label`, `y_label`, `size_label`, `x_unit`, `y_unit`, `x_ref`/`y_ref`(`"mean"`·`"median"`·숫자), `quadrants:{tl,tr,bl,br}`(사분면 이름) |
| `bullet` | `items:[{name,actual,target,unit?,lower_is_better?},…]` | — (달성률 = 실적÷목표, 낮을수록 좋은 지표는 목표÷실적) |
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

### 자리표시자 문법

`{{키}}` · `{{키:서식}}` · `{{키@조사}}` · `{{키:서식@조사}}`

- **서식**: `pct0`(36%) `pct1`(71.8%) `spct0`(+36%) `n`(1,234) `n1`(1,234.5) `x1`(3.0x) `floor1`(1.5, 내림) `ko`(1,240만·3.5억) `krw`(1,240만원) `kdate`(2026-11-30 → 2026년 11월 30일) `raw`
- **조사**(받침에 따라 자동): `이/가` `은/는` `을/를` `와/과` `으로/로` — 숫자·`%`도 읽는 소리 기준 (예: `46%` → `를`, `7월` → `을`).
- **자동 제공 키** (형태별): 
  - 공통: `unit`, `metric`
  - line: `last_label`, `s0_name`, `s0_last`, `yoy_last`, `band_label`, `band_from_label`, `band_to_label`
  - heatmap/bubbles: `best_row`, `best_col`, `best_pair`, `max_val`, `mean`
  - bars: `mean`, `top1_name`, `top1`, `top2_join`, `top2_min_ratio`, `bottom3_join`, `n`
  - funnel: `worst_index`, `worst_name`, `worst_prev_name`, `worst_conv`, `worst_leak`, `worst_leak10`, `worst_leak_count`, `overall`, `first_name`, `last_name`, (lead가 있으면) `lead_label`, `lead_value`, `ctr`
  - donut: `total`, `top1_name`, `top2_join`, `top2_share`
  - treemap: `total`, `top1_name`, `top1_share`, `top3_share`
  - tree: `root_name`, `root_value`, `hl_path`
  - map: `top3_join`, `bottom3_join`, `top1_name`, `max_val`, `min_val`
  - line(추가): `s0_first`, `growth_total`, (refs가 있으면) `ref_value`, `cross_label`(기준선을 처음 넘은 시점)
  - waterfall: `start`, `end`, `start_name`, `end_name`, `change`, `change_pct`, `up_name`, `up_value`, `down_name`, `down_value`, `n_up`, `n_down`
  - wing: `left_name`, `right_name`, `max_gap_row`, `max_gap`, `max_gap_side`, `max_gap_index`
  - quadrant: `x_ref`, `y_ref`, `tl_join`·`tr_join`·`bl_join`·`br_join`, `n_tl`…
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
- `checks`는 위 6종뿐이다. 데이터 해석이 필요한 주장(예: "수도권")은 직접 쓴 문구로 남으며 검증되지 않는다.
- 스펙 스키마 검증은 필수 항목·데이터 모양 위주다 (JSON Schema 파일은 아직 없다).
