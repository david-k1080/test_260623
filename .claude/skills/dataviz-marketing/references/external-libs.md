# 외부 라이브러리 정리 및 초기 조사 정정

> 상태: 이 문서의 코드는 **아직 실행 검증하지 않았다** (⚠️). 쓰기 전에 버전을 고정하고 렌더를 확인할 것.
> 제안서용 기본값은 `vizkit.js`(의존성 0)다. 아래는 그 바깥의 요구(대용량, 실시간, 금융)에만 쓴다.

## 1. 선택 가이드 (초기 조사 비교표 보정)

| 라이브러리 | 용도 | 비고 / 정정 |
|---|---|---|
| **vizkit.js** (이 스킬) | 제안서 장표 7종 | 디자인 토큰·라벨 측정·다크 모드 내장. 새 차트 형태는 함수 하나 추가 |
| Chart.js 4 | 빠른 표준 차트, 실시간 | Canvas. 성능은 "중"이 아니라 **수만 점까지 양호** (decimation·`parsing:false` 사용 시) |
| ECharts 5 | 화려한 인터랙션, 지도, 대용량 | Apache-2.0. 한국 지도는 GeoJSON 등록 필요 |
| D3 7 | 완전 맞춤 | 학습 비용 큼. `d3-delaunay`, `d3-hierarchy`는 개별로 가져다 쓰기 좋음 |
| Plotly.js | 3D, 과학 차트 | 번들이 큼 |
| Highcharts | 기업용, 내보내기 | 상업용 라이선스 — 계약 확인 |
| ApexCharts | 모던 기본 디자인 | ⚠️ **라이선스 조건이 버전별로 바뀐 것으로 알고 있음 — 도입 전 최신 조건 확인** |
| **uPlot** (추가) | 10만 점+ 시계열 | 매우 빠름, 기능은 최소 |
| **Observable Plot / Vega-Lite** (추가) | 선언형 탐색 | 빠른 프로토타입 |

## 2. 초기 조사 코드의 문제와 정정

### (a) "삼각측량"이라는 이름
조사의 `Mesh3d` / `d3.Delaunay` 예제는 **들로네 삼각분할(점 → 삼각형 메시)** 이다. 위치 계산용 **삼각측량(triangulation, 측위)** 과 다른 개념이다. 스킬 설명·태그에 섞어 쓰면 잘못 호출된다 → "삼각분할/메시"로 표기.

### (b) 웹워커 + OffscreenCanvas ⚠️
`transferControlToOffscreen()`으로 넘기면 **DOM 이벤트가 워커로 가지 않아** 툴팁·호버·리사이즈가 끊긴다. 초기 조사 예시에는 이 설명이 빠져 있었다.
- 정적 렌더(대용량 스냅샷 이미지)에만 쓴다. 인터랙션이 필요하면 uPlot / ECharts 사용.
- 쓸 때: `responsive:false`, `animation:false`, `parsing:false`, `normalized:true`, decimation 플러그인, 크기는 메시지로 전달.

```js
// main.js
const off = canvas.transferControlToOffscreen();
const worker = new Worker('chart-worker.js');
worker.postMessage({ canvas: off, width: canvas.clientWidth, height: canvas.clientHeight, dpr: devicePixelRatio }, [off]);
// chart-worker.js  (Chart.js는 importScripts 대신 번들하거나 module worker 사용 권장)
self.onmessage = ({ data: { canvas, width, height, dpr } }) => {
  canvas.width = width * dpr; canvas.height = height * dpr;
  const pts = Float64Array.from({ length: 1e5 }, (_, i) => Math.random() * 100);
  new Chart(canvas, { type: 'line',
    data: { datasets: [{ data: Array.from(pts, (y, x) => ({ x, y })), pointRadius: 0, borderWidth: 1.5 }] },
    options: { responsive: false, animation: false, parsing: false, normalized: true,
      plugins: { decimation: { enabled: true, algorithm: 'lttb', samples: 800 } },
      scales: { x: { type: 'linear' } } } });
};
```

### (c) 외부 HTML 툴팁의 XSS ⚠️
초기 조사는 `innerHTML`에 라벨·값을 이어붙였다. 라벨이 CSV·API에서 오면 스크립트가 실행될 수 있다 → **`textContent`로 노드를 만든다**.

```js
const tooltipEl = chart => {                       // 전용 클래스로 찾는다 (querySelector('div')는 깨지기 쉬움)
  let el = chart.canvas.parentNode.querySelector('.ext-tip');
  if (!el) { el = document.createElement('div'); el.className = 'ext-tip';
    Object.assign(el.style, { position: 'absolute', pointerEvents: 'none', transform: 'translate(-50%, -110%)', transition: 'opacity .12s' });
    chart.canvas.parentNode.style.position = 'relative'; chart.canvas.parentNode.appendChild(el); }
  return el;
};
const external = ({ chart, tooltip }) => {
  const el = tooltipEl(chart);
  if (tooltip.opacity === 0) { el.style.opacity = 0; return; }
  el.replaceChildren();
  const t = document.createElement('div'); t.textContent = tooltip.title?.[0] ?? ''; el.appendChild(t);
  tooltip.body.forEach(b => { const d = document.createElement('div'); d.textContent = b.lines.join(' '); el.appendChild(d); });
  el.style.opacity = 1; el.style.left = tooltip.caretX + 'px'; el.style.top = tooltip.caretY + 'px';
};
// options.plugins.tooltip = { enabled: false, external }
```
(스타일은 CSS 클래스로 분리해 다크 모드 변수를 따르게 한다.)

### (d) 실시간 스트리밍 / 캔들스틱 ⚠️ 버전 고정
```html
<script src="https://cdn.jsdelivr.net/npm/luxon@3.4.4"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-luxon@1.3.1"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-streaming@2.0.0"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-chart-financial@0.2.1"></script>
```
(`@^2` 같은 범위 지정은 빌드가 바뀔 수 있어 금지. 위 버전도 도입 시점에 호환성을 확인.)
- 스트리밍: `onRefresh`에서 push, `duration/delay/refresh` 설정은 초기 조사 예시 그대로 유효. 오래된 점은 플러그인이 정리한다.
- 캔들스틱: 데이터 `{x,o,h,l,c}`. **한국 증시 관례: 상승 = 빨강, 하락 = 파랑** — 데이터셋 `color: { up: ..., down: ..., unchanged: ... }`로 지정.
- 시가·고가·저가·종가 툴팁은 (c)의 `external` 방식으로 만든다.

## 3. 이 스킬로 대체되는 것

초기 조사의 "라인/막대/히스토그램/산점도/도넛" 기본 예제는 vizkit.js와 중복되므로 쿡북 매트릭스를 쓴다. 히스토그램·산점도는 아직 vizkit에 없다 → 로드맵 참고 (`README.md`).
