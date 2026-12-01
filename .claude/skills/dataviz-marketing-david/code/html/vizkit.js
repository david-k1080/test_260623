/* vizkit.js — 마케팅 제안서용 의존성 0 SVG 차트 키트
 * 원칙: dataviz 스킬(형태 선택→색 역할→마크 규격→호버→접근성)을 그대로 따르고,
 *       "한국어 제안서 장표" 디테일(숫자 단위, 액션 타이틀, 폰트, 측정 후 라벨)을 더한다.
 * 색은 전부 CSS 변수(.viz-root)에서 읽는다 → 라이트/다크/브랜드 교체는 CSS만 바꾸면 된다.
 */
(function (root) {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const FONT = '"Pretendard Variable", Pretendard, system-ui, -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';

  /* ---------- 유틸 ---------- */
  const css = (el, name) => getComputedStyle(el).getPropertyValue(name).trim();
  const svgEl = (tag, attrs, parent) => {
    const e = document.createElementNS(NS, tag);
    if (attrs) for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const text = (parent, str, attrs) => { const t = svgEl('text', attrs, parent); t.textContent = str; return t; };

  let _ctx;
  function measure(str, size, weight) {            // 라벨이 마크 안에 들어가는지 "재서" 판단
    _ctx = _ctx || document.createElement('canvas').getContext('2d');
    _ctx.font = `${weight || 500} ${size}px ${FONT}`;
    return _ctx.measureText(str).width;
  }

  /* 한국어 숫자: 1,284 / 1.2만 / 3.4억 — 축은 한 스타일로 통일 */
  const fmt = {
    n: (v, d = 0) => v.toLocaleString('ko-KR', { minimumFractionDigits: d, maximumFractionDigits: d }),
    pct: (v, d = 1) => v.toLocaleString('ko-KR', { minimumFractionDigits: d, maximumFractionDigits: d }) + '%',
    signed: (v, d = 0) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toLocaleString('ko-KR', { minimumFractionDigits: d, maximumFractionDigits: d }),
    auto: (v) => v.toLocaleString('ko-KR', { maximumFractionDigits: 2 }),          // 값 그대로(소수 최대 2자리) + 천 단위 쉼표
    compact: (v) => {
      const a = Math.abs(v);
      if (a >= 1e8) return (v / 1e8).toFixed(a >= 1e9 ? 0 : 1).replace(/\.0$/, '') + '억';
      if (a >= 1e4) return (v / 1e4).toFixed(a >= 1e5 ? 0 : 1).replace(/\.0$/, '') + '만';
      return v.toLocaleString('ko-KR');
    }
  };

  function niceTicks(min, max, count) {
    const span = max - min || 1, raw = span / count;
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
    const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step;
    const out = []; for (let v = lo; v <= hi + step / 2; v += step) out.push(+v.toFixed(10));
    return out;
  }

  /* 색 */
  const hex2rgb = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
  const rgb2hex = c => '#' + c.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const lum = hex => { const [r, g, b] = hex2rgb(hex).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * r + .7152 * g + .0722 * b; };
  const inkOn = hex => (1.05 / (lum(hex) + .05) >= (lum(hex) + .05) / .0533 ? '#ffffff' : '#0b0b0b');   // 흰/검 중 대비 큰 쪽
  const mix = (a, b, t) => { const A = hex2rgb(a), B = hex2rgb(b); return rgb2hex(A.map((v, i) => v + (B[i] - v) * t)); };

  function seqRamp(host) {                         // 100→700 (라이트: 연→진, 다크: 반전 — 값이 클수록 "눈에 띄게")
    const steps = [100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700].map(s => css(host, '--q' + s));
    return css(host, '--mode') === 'dark' ? steps.slice().reverse() : steps;
  }
  function seqColor(ramp, t) {
    t = Math.max(0, Math.min(1, t)); const p = t * (ramp.length - 1), i = Math.floor(p);
    return i >= ramp.length - 1 ? ramp[ramp.length - 1] : mix(ramp[i], ramp[i + 1], p - i);
  }

  /* ---------- 툴팁 (textContent만 사용: 라벨은 신뢰하지 않는다) ---------- */
  let tipEl;
  function tip(host) {
    if (!tipEl) { tipEl = document.createElement('div'); tipEl.className = 'viz-tip'; tipEl.setAttribute('role', 'status'); document.body.appendChild(tipEl); }
    return {
      show(x, y, title, rows) {
        tipEl.replaceChildren();
        if (title) { const t = document.createElement('div'); t.className = 'tt-title'; t.textContent = title; tipEl.appendChild(t); }
        rows.forEach(r => {
          const d = document.createElement('div'); d.className = 'tt-row';
          if (r.color) { const k = document.createElement('i'); k.style.background = r.color; d.appendChild(k); }
          const v = document.createElement('b'); v.textContent = r.value; d.appendChild(v);
          const l = document.createElement('span'); l.textContent = r.label || ''; d.appendChild(l);
          tipEl.appendChild(d);
        });
        tipEl.style.opacity = 1;
        const w = tipEl.offsetWidth, h = tipEl.offsetHeight;
        let px = x + 16, py = y - h - 12;
        if (px + w > innerWidth - 8) px = x - w - 16;
        if (py < 8) py = y + 18;
        tipEl.style.transform = `translate(${px}px,${py}px)`;
      },
      hide() { if (tipEl) tipEl.style.opacity = 0; }
    };
  }
  const clientXY = (e, svg, x, y) => { const r = svg.getBoundingClientRect(), s = r.width / svg.viewBox.baseVal.width; return [r.left + x * s, r.top + y * s]; };

  /* ---------- 공통 프레임 ---------- */
  function frame(host, spec) {
    host.replaceChildren();
    const W = host.clientWidth, H = host.clientHeight;
    const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': spec.aria || '' }, host);
    svg.style.fontFamily = FONT; svg.style.display = 'block'; svg.style.overflow = 'visible';
    if (spec.aria) svgEl('title', null, svg).textContent = spec.aria;
    return { svg, W, H, c: {
      surface: css(host, '--surface'), ink: css(host, '--ink'), ink2: css(host, '--ink2'),
      grid: css(host, '--grid'), axis: css(host, '--axis'), mute: css(host, '--mute'),
      s: [1, 2, 3, 4, 5, 6, 7, 8].map(i => css(host, '--s' + i)), up: css(host, '--up'), down: css(host, '--down')
    } };
  }
  const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cfg = { soft: false, pattern: false };                      // 기본 = 크리스프(각진 규격). soft: 곡선·알약·둥근 캡·글로우 (선택)

  /* 단조(monotone) 3차 보간 — 곡선이지만 값을 넘어서 튀지 않는다(극값 보존, Fritsch–Carlson). 데이터 정직성을 지키는 곡선. */
  function monoPath(P) {
    const n = P.length; if (n < 3) return P.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
    const h = [], dl = [], m = new Array(n);
    for (let i = 0; i < n - 1; i++) { h[i] = P[i + 1][0] - P[i][0]; dl[i] = (P[i + 1][1] - P[i][1]) / h[i]; }
    m[0] = dl[0]; m[n - 1] = dl[n - 2];
    for (let i = 1; i < n - 1; i++) m[i] = dl[i - 1] * dl[i] <= 0 ? 0 : (dl[i - 1] + dl[i]) / 2;
    for (let i = 0; i < n - 1; i++) {
      if (dl[i] === 0) { m[i] = m[i + 1] = 0; continue; }
      const a = m[i] / dl[i], b = m[i + 1] / dl[i], q = a * a + b * b;
      if (q > 9) { const t = 3 / Math.sqrt(q); m[i] = t * a * dl[i]; m[i + 1] = t * b * dl[i]; }
    }
    let d = `M${P[0][0].toFixed(1)} ${P[0][1].toFixed(1)}`;
    for (let i = 0; i < n - 1; i++) {
      const x0 = P[i][0], y0 = P[i][1], x1 = P[i + 1][0], y1 = P[i + 1][1], k = h[i] / 3;
      d += `C${(x0 + k).toFixed(1)} ${(y0 + m[i] * k).toFixed(1)} ${(x1 - k).toFixed(1)} ${(y1 - m[i + 1] * k).toFixed(1)} ${x1.toFixed(1)} ${y1.toFixed(1)}`;
    }
    return d;
  }
  /* 접근성 텍스처(옵트인): 색만으로 구분되지 않도록 45°/135° 빗금. 색은 유지하고 서피스색 줄무늬를 얹는다. k가 홀수면 45°, 짝수면 135°. */
  function pat(svg, color, k) {
    if (!cfg.pattern || k == null || k < 0) return color;
    let defs = svg.querySelector('defs') || svgEl('defs', null, svg); const id = 'pt' + Math.random().toString(36).slice(2, 8);
    const p = svgEl('pattern', { id, width: 8, height: 8, patternUnits: 'userSpaceOnUse', patternTransform: `rotate(${k % 2 ? 45 : 135})` }, defs);
    svgEl('rect', { width: 8, height: 8, fill: color }, p); svgEl('line', { x1: 0, y1: 0, x2: 0, y2: 8, stroke: css(svg.parentNode, '--surface') || '#fff', 'stroke-width': 2.4, opacity: .5 }, p);
    return `url(#${id})`;
  }
  /* 큰 값 + 작은 단위(억, %, x) — 숫자가 주인공이 되도록 단위는 78% 크기·보통 굵기 */
  function valUnit(parent, x, y, val, unit, o) {
    const t = svgEl('text', Object.assign({ x, y, 'font-size': o.size, 'font-weight': 700, fill: o.fill, style: 'font-variant-numeric:tabular-nums' }, o.attrs || {}), parent);
    t.appendChild(document.createTextNode(val));
    if (unit) { const u = svgEl('tspan', { 'font-size': Math.round(o.size * .78), 'font-weight': 500, fill: o.unitFill || o.fill, dx: 1.5 }, t); u.textContent = unit; }
    return t;
  }

  /* 불확실성 표현 (v1.1) — 구간 수염(lo~hi, 양 끝 캡)과 판정 상태(hold = 속 빈 실선, lack = 속 빈 점선·회색).
   * 수염은 '판정의 근거가 구간'임을 보여 주고, 속 빈 마크는 '위치는 보이되 판정은 하지 않음'을 글자(툴팁·표·칩)와 함께 알린다. */
  const ST = { hold: '판정 보류', lack: '데이터 부족' };
  function whisker(parent, a, b, at, cap, color, dir) {
    const g = svgEl('g', { stroke: color, 'stroke-width': 1.5, 'stroke-linecap': 'round', 'pointer-events': 'none', class: 'viz-ci' }, parent), h = cap / 2;
    const L = (x1, y1, x2, y2) => svgEl('line', { x1, y1, x2, y2 }, g);
    if (dir === 'h') { L(a, at, b, at); L(a, at - h, a, at + h); L(b, at - h, b, at + h); }
    else { L(at, a, at, b); L(at - h, a, at + h, a); L(at - h, b, at + h, b); }
    return g;
  }
  const hollow = (status, col, c) => status === 'lack' ? { fill: c.surface, stroke: c.mute, 'stroke-width': 2, 'stroke-dasharray': '4 3' } : { fill: c.surface, stroke: col, 'stroke-width': 2.5 };
  function uncRows(m, f, ciLabel) {                  // 툴팁 줄: 구간·확률·표본·판정 (값이 있을 때만)
    return [...(m.lo != null && m.hi != null ? [{ value: `${f(m.lo)}~${f(m.hi)}`, label: ciLabel || '구간' }] : []), ...(m.p != null ? [{ value: m.p.toFixed(2), label: '확률' }] : []),
      ...(m.n != null ? [{ value: fmt.auto(m.n), label: '표본' }] : []), ...(ST[m.status] ? [{ value: ST[m.status], label: '판정' }] : [])];
  }

  /* ------------------------------------------------------------
   * LTTB(Largest-Triangle-Three-Buckets) 다운샘플링 — 점이 많아도 모양(극값)을 보존하며 그릴 점만 줄인다. 값은 건드리지 않는다.
   * ------------------------------------------------------------ */
  function lttb(vals, thr) {
    const n = vals.length; if (thr >= n || thr < 3) return vals.map((_, i) => i);
    const idx = [0], every = (n - 2) / (thr - 2); let a = 0;
    for (let i = 0; i < thr - 2; i++) {
      const s0 = Math.floor((i + 1) * every) + 1, s1 = Math.min(Math.floor((i + 2) * every) + 1, n); let ax = 0, ay = 0, cnt = 0;
      for (let j = s0; j < s1; j++) if (vals[j] != null) { ax += j; ay += vals[j]; cnt++; } if (cnt) { ax /= cnt; ay /= cnt; } else { ax = s0; ay = 0; }
      const r0 = Math.floor(i * every) + 1, r1 = Math.floor((i + 1) * every) + 1; let best = -1, bi = r0;
      for (let j = r0; j < r1; j++) { if (vals[j] == null || vals[a] == null) continue; const ar = Math.abs((a - ax) * (vals[j] - vals[a]) - (a - j) * (ay - vals[a])); if (ar > best) { best = ar; bi = j; } }
      idx.push(bi); a = bi;
    }
    idx.push(n - 1); return idx;
  }

  /* ============================================================
   * 1) 시계열 라인 — 강조형 + 구간/기준선/추세선 + 호버 십자선.
   *    결측(null)은 끊어 그리고(기본) 'connect'면 이어 그린다. 점이 많으면 LTTB로 줄이고, zoom:true면 드래그 확대·더블클릭 복원.
   *    범례를 클릭하면 그 시리즈만 강조(색은 유지), sync 그룹이 같은 차트끼리 호버 십자선이 동기화된다.
   * spec: { x:[], series:[{name,values,color?,muted?}], unit, band, note, trend, refs, missing:'gap'|'connect', zoom, maxPoints, sync }
   * ============================================================ */
  function line(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), N = spec.x.length, ok = v => v != null && !Number.isNaN(v);
    if (host.__zoomN !== N) { host.__zoom = { a: 0, b: N - 1 }; host.__zoomN = N; } const Z = host.__zoom, zoomed = Z.a > 0 || Z.b < N - 1;
    const M = { l: 48, r: 132, t: 40, b: 36 }, iw = W - M.l - M.r, ih = H - M.t - M.b, n = Z.b - Z.a + 1, I0 = Z.a;
    const xs = spec.x.slice(Z.a, Z.b + 1), S = spec.series.map(s => Object.assign({}, s, { full: s.values, values: s.values.slice(Z.a, Z.b + 1) }));
    const all = S.flatMap(s => s.values.filter(ok)), dgt = all.some(v => v % 1 !== 0) ? 1 : 0;
    const refs = (spec.refs || []).filter(r => r.kind === 'hline'), all2 = all.concat(refs.map(r => r.value));
    const ticks = niceTicks(Math.min(...all2) * .8, Math.max(...all2) * 1.05, 4), y0 = ticks[0], y1 = ticks[ticks.length - 1];
    const X = i => M.l + (n === 1 ? iw / 2 : iw * i / (n - 1)), Y = v => M.t + ih - (v - y0) / (y1 - y0) * ih;
    const col = (s, k) => s.muted ? c.mute : (s.color || c.s[k]);
    host.__iso = host.__iso != null && host.__iso < S.length ? host.__iso : -1; const els = S.map(() => []);

    // 범례(≥2 시리즈는 항상) — 클릭하면 해당 시리즈 강조
    let lx = M.l;
    S.forEach((s, k) => {
      const g = svgEl('g', { tabindex: 0, role: 'button', 'aria-pressed': host.__iso === k, 'aria-label': `${s.name} 강조`, style: 'cursor:pointer;outline:none' }, svg);
      svgEl('line', { x1: lx, x2: lx + 18, y1: 12, y2: 12, stroke: col(s, k), 'stroke-width': 2, 'stroke-linecap': 'round' }, g); text(g, s.name, { x: lx + 24, y: 16, 'font-size': 13, fill: c.ink2 });
      svgEl('rect', { x: lx - 4, y: 2, width: 24 + measure(s.name, 13) + 10, height: 20, fill: 'transparent' }, g);
      const toggle = () => { host.__iso = host.__iso === k ? -1 : k; applyIso(); g.setAttribute('aria-pressed', host.__iso === k); }; g.addEventListener('click', toggle); g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
      lx += 24 + measure(s.name, 13) + 22;
    });
    const applyIso = () => els.forEach((arr, k) => arr.forEach(e => { e.style.opacity = host.__iso < 0 || host.__iso === k ? '' : .15; e.style.transition = 'opacity .15s'; }));
    text(svg, spec.unitLabel || '', { x: M.l, y: M.t - 8, 'font-size': 12, fill: c.ink2 });
    if (spec.zoom) text(svg, zoomed ? `확대: ${xs[0]}–${xs[n - 1]} · 더블클릭으로 복원` : '드래그로 확대', { x: W - M.r, y: M.t - 8, 'text-anchor': 'end', 'font-size': 12, fill: c.ink2 });

    if (spec.band && spec.band.to >= Z.a && spec.band.from <= Z.b) {                               // 구간 음영(확대 구간과 겹치는 부분만)
      const step = n > 1 ? iw / (n - 1) : iw, a = Math.max(spec.band.from, Z.a) - I0, b = Math.min(spec.band.to, Z.b) - I0, bx = X(a) - step / 2, bw = X(b) - X(a) + step;
      svgEl('rect', { x: Math.max(M.l, bx), y: M.t, width: Math.min(bw, W - M.r - Math.max(M.l, bx)), height: ih, fill: c.ink, opacity: .045, rx: cfg.soft ? 14 : 4 }, svg);
      text(svg, spec.band.label, { x: Math.max(M.l, bx) + 10, y: M.t + 18, 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
    }
    ticks.forEach(v => {
      svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: v === y0 ? c.axis : c.grid, 'stroke-width': 1 }, svg);
      text(svg, fmt.n(v), { x: M.l - 10, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
    });
    const lw = Math.max(...xs.map(l => measure(String(l), 12))) + 12, stepL = n > 1 ? Math.max(1, Math.ceil(lw / (iw / (n - 1)))) : 1;     // 라벨이 겹치면 솎되 마지막 라벨은 항상 보인다
    xs.forEach((lab, i) => { if (i % stepL === 0 || i === n - 1) { if (i !== n - 1 && n - 1 - i < stepL) return; text(svg, lab, { x: X(i), y: H - 12, 'text-anchor': 'middle', 'font-size': 12, fill: c.ink2 }); } });
    refs.forEach(r => { svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(r.value), y2: Y(r.value), stroke: c.ink2, 'stroke-width': 1.25 }, svg); text(svg, r.label || '', { x: M.l + 8, y: Y(r.value) - 6, 'font-size': 12, 'font-weight': 700, fill: c.ink2 }); });
    if (spec.trend) {                                                                                                   // 이동평균(전체 데이터로 계산 후 확대 구간만 표시)
      const sr = S[spec.trend.series || 0].full, w = spec.trend.window, pts = [];
      for (let i = Math.max(Z.a, w - 1); i <= Z.b; i++) { const win = sr.slice(i - w + 1, i + 1); if (win.every(ok)) pts.push([X(i - I0), Y(win.reduce((a, b) => a + b, 0) / w)]); }
      svgEl('path', { d: pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(''), fill: 'none', stroke: c.ink, 'stroke-width': 1.5, 'stroke-linejoin': 'round', opacity: .85 }, svg);
      svgEl('line', { x1: lx + 4, x2: lx + 22, y1: 12, y2: 12, stroke: c.ink, 'stroke-width': 1.5 }, svg); text(svg, spec.trend.label || `${w}기간 이동평균`, { x: lx + 28, y: 16, 'font-size': 13, fill: c.ink2 });
    }
    const maxPts = spec.maxPoints || 800, keepIdx = new Set(); if (n > maxPts) S.forEach(s => lttb(s.values, maxPts).forEach(i => keepIdx.add(i)));    // 점이 많으면 모양을 보존하며 줄인다
    const order = S.map((s, k) => k).sort((a, b) => (S[a].muted ? 0 : 1) - (S[b].muted ? 0 : 1)), defs = svgEl('defs', null, svg), ends = [];
    order.forEach(k => {
      const s = S[k], cc = col(s, k); let idx = s.values.map((v, i) => i).filter(i => ok(s.values[i]) && (!keepIdx.size || keepIdx.has(i)));
      const runs = []; let cur = [];                                                                                      // 결측은 끊는다(기본) / connect면 한 줄로
      s.values.forEach((v, i) => { if (!idx.includes(i) && ok(v)) return; if (ok(v)) cur.push(i); else if (spec.missing !== 'connect') { if (cur.length) runs.push(cur); cur = []; } }); if (cur.length) runs.push(cur);
      runs.forEach(run => {
        const pts = run.map(i => [X(i), Y(s.values[i])]); if (pts.length < 2) { els[k].push(svgEl('circle', { cx: pts[0][0], cy: pts[0][1], r: 3.5, fill: cc }, svg)); return; }
        const d = cfg.soft ? monoPath(pts) : pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
        if (!s.muted) { const gid = 'g' + Math.random().toString(36).slice(2, 7), g = svgEl('linearGradient', { id: gid, x1: 0, x2: 0, y1: 0, y2: 1 }, defs); svgEl('stop', { offset: '0%', 'stop-color': cc, 'stop-opacity': .14 }, g); svgEl('stop', { offset: '100%', 'stop-color': cc, 'stop-opacity': 0 }, g);
          els[k].push(svgEl('path', { d: d + `L${pts[pts.length - 1][0]} ${Y(y0)}L${pts[0][0]} ${Y(y0)}Z`, fill: `url(#${gid})` }, svg)); }
        const p = svgEl('path', { d, fill: 'none', stroke: cc, 'stroke-width': s.muted ? 1.75 : 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, svg); els[k].push(p);
        if (spec.animate !== false && !reduced() && !zoomed) { const L = p.getTotalLength(); p.style.strokeDasharray = L; p.style.strokeDashoffset = L; p.getBoundingClientRect(); p.style.transition = 'stroke-dashoffset .9s cubic-bezier(.22,.8,.3,1)'; p.style.strokeDashoffset = 0; }
      });
      const li = (() => { for (let i = n - 1; i >= 0; i--) if (ok(s.values[i])) return i; return -1; })(); if (li < 0) return;
      const ex = X(li), ey = Y(s.values[li]); if (!s.muted && cfg.soft) els[k].push(svgEl('circle', { cx: ex, cy: ey, r: 12, fill: cc, class: 'pulse', opacity: .22 }, svg));
      els[k].push(svgEl('circle', { cx: ex, cy: ey, r: 5.5, fill: cc, stroke: c.surface, 'stroke-width': 2.5 }, svg)); ends.push({ k, ey, v: s.values[li], s });
    });
    const ey2 = ends.map(e => e.ey).sort((a, b) => a - b), crowded = ey2.some((v, i) => i && v - ey2[i - 1] < 30);
    if (!crowded) ends.forEach(e => els[e.k].push(valUnit(svg, W - M.r + 16, e.ey + 6, fmt.n(e.v, dgt), spec.unit || '', { size: 18, fill: e.s.muted ? c.ink2 : c.ink, unitFill: c.ink2 })));
    if (spec.note && spec.note.i >= Z.a && spec.note.i <= Z.b) {
      const s = S[spec.note.series], i = spec.note.i - I0, px = X(i), py = Y(s.values[i]);
      svgEl('line', { x1: px, x2: px, y1: py - 8, y2: M.t + 6, stroke: c.axis, 'stroke-width': 1 }, svg);
      const w = measure(spec.note.text, 13, 700) + 20; svgEl('rect', { x: px - w / 2, y: M.t - 22, width: w, height: 26, rx: 13, fill: c.ink }, svg);
      text(svg, spec.note.text, { x: px, y: M.t - 4.5, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 700, fill: c.surface });
    }
    applyIso();
    // 호버: 십자선이 X를 찾는다. 같은 sync 그룹의 차트는 x 라벨이 같은 위치에 십자선이 함께 뜬다.
    const cross = svgEl('line', { y1: M.t, y2: M.t + ih, stroke: c.ink2, 'stroke-width': 1, opacity: 0 }, svg);
    const dots = S.map((s, k) => svgEl('circle', { r: 5, fill: col(s, k), stroke: c.surface, 'stroke-width': 2, opacity: 0 }, svg));
    const sel = svgEl('rect', { y: M.t, height: ih, fill: c.s[0], opacity: 0, rx: 4 }, svg);
    const hit = svgEl('rect', { x: M.l, y: M.t - 8, width: iw, height: ih + 8, fill: 'transparent', tabindex: 0, 'aria-label': '차트 값 탐색: 좌우 방향키' + (spec.zoom ? ', 드래그로 확대' : '') }, svg);
    let cur = -1, drag = null;
    const place = i => { cur = Math.max(0, Math.min(n - 1, i)); cross.setAttribute('x1', X(cur)); cross.setAttribute('x2', X(cur)); cross.setAttribute('opacity', .5); S.forEach((s, k) => { if (ok(s.values[cur])) { dots[k].setAttribute('cx', X(cur)); dots[k].setAttribute('cy', Y(s.values[cur])); dots[k].setAttribute('opacity', 1); } else dots[k].setAttribute('opacity', 0); }); };
    const clear = () => { cross.setAttribute('opacity', 0); dots.forEach(d => d.setAttribute('opacity', 0)); };
    const show = (i, e) => {
      place(i);
      const rows = S.map((s, k) => ({ color: col(s, k), value: ok(s.values[cur]) ? fmt.n(s.values[cur], dgt) + (spec.unit || '') : '결측', label: s.name }));
      if (S.length === 2 && ok(S[0].values[cur]) && ok(S[1].values[cur])) rows.push({ value: fmt.signed((S[0].values[cur] / S[1].values[cur] - 1) * 100, 1) + '%', label: `${S[1].name} 대비` });
      const [px, py] = e ? [e.clientX, e.clientY] : clientXY(null, svg, X(cur), M.t + ih / 2); tp.show(px, py, xs[cur], rows);
      if (spec.sync) window.dispatchEvent(new CustomEvent('viz:hover', { detail: { group: spec.sync, label: xs[cur], src: host } }));
    };
    const idxAt = e => { const r = svg.getBoundingClientRect(), s = r.width / W; return Math.round(((e.clientX - r.left) / s - M.l) / iw * (n - 1)); };
    hit.addEventListener('pointerdown', e => { if (!spec.zoom) return; drag = { a: Math.max(0, Math.min(n - 1, idxAt(e))) }; hit.setPointerCapture(e.pointerId); });
    hit.addEventListener('pointermove', e => { const i = idxAt(e); if (drag) { drag.b = Math.max(0, Math.min(n - 1, i)); const a = Math.min(drag.a, drag.b), b = Math.max(drag.a, drag.b); sel.setAttribute('x', X(a)); sel.setAttribute('width', Math.max(2, X(b) - X(a))); sel.setAttribute('opacity', .12); tp.hide(); return; } show(i, e); });
    hit.addEventListener('pointerup', e => { if (!drag) return; const a = Math.min(drag.a, drag.b ?? drag.a), b = Math.max(drag.a, drag.b ?? drag.a); drag = null; sel.setAttribute('opacity', 0); if (b - a >= 2) { host.__zoom = { a: I0 + a, b: I0 + b }; line(host, spec); } });
    hit.addEventListener('dblclick', () => { if (spec.zoom && zoomed) { host.__zoom = { a: 0, b: N - 1 }; line(host, spec); } });
    hit.addEventListener('pointerleave', () => { if (drag) return; tp.hide(); clear(); if (spec.sync) window.dispatchEvent(new CustomEvent('viz:hover', { detail: { group: spec.sync, label: null, src: host } })); });
    hit.addEventListener('keydown', e => { if (e.key === 'ArrowRight') show(cur + 1); else if (e.key === 'ArrowLeft') show(cur < 0 ? 0 : cur - 1); else return; e.preventDefault(); });
    hit.addEventListener('blur', () => hit.dispatchEvent(new Event('pointerleave')));
    if (host.__syncOff) host.__syncOff();
    if (spec.sync) { const fn = ev => { const d = ev.detail; if (d.group !== spec.sync || d.src === host) return; if (d.label == null) { clear(); return; } const i = xs.indexOf(d.label); if (i >= 0) place(i); }; window.addEventListener('viz:hover', fn); host.__syncOff = () => window.removeEventListener('viz:hover', fn); }
  }

  /* ============================================================
   * 2) 효율 비교 랭킹 바 — 강조형(1위만 강조색) + 평균 기준선 + 막대 끝 값
   * spec: { items:[[name,value]], unit:'x', digits:1, highlight:n(상위 n개), ref:{value,label} }
   * ============================================================ */
  const barH = (x, y, w, h, r) => { r = Math.min(r, w, h / 2); return `M${x} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h - r}Q${x + w} ${y + h} ${x + w - r} ${y + h}H${x}Z`; };
  function bars(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host);
    const items = spec.items.slice().sort((a, b) => b[1] - a[1]), d = spec.digits ?? 1, unit = spec.unit || '', MT = spec.meta || {}, mt = n => MT[n] || {};
    const tagW = Math.max(0, ...items.map(([n]) => ST[mt(n).status] ? measure('· ' + ST[mt(n).status], 12) + 8 : 0));
    const lw = Math.max(...items.map(i => measure(i[0], 14))) + 14, M = { l: lw, r: 70 + tagW, t: 34, b: 8 };
    const pitch = (H - M.t - M.b) / items.length, th = Math.min(22, pitch * .6), max = Math.max(...items.map(i => Math.max(i[1], mt(i[0]).hi ?? 0)), spec.ref ? spec.ref.value : 0) * 1.0;
    const refTip = !spec.ref ? '' : spec.ref.kind === 'median' ? '중앙값 대비' : spec.ref.kind === 'value' ? '기준 대비' : '평균 대비';
    const iw = W - M.l - M.r, sx = v => v / max * iw, hi = spec.highlight ?? 1;
    svgEl('line', { x1: M.l, x2: M.l, y1: M.t - 6, y2: H - M.b, stroke: c.axis, 'stroke-width': 1 }, svg);
    if (spec.ref) {
      const rx = M.l + sx(spec.ref.value);
      svgEl('line', { x1: rx, x2: rx, y1: M.t - 6, y2: H - M.b, stroke: c.ink2, 'stroke-width': 1 }, svg);
      text(svg, spec.ref.label, { x: rx, y: M.t - 14, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
    }
    items.forEach(([name, v], i) => {
      const y = M.t + i * pitch + (pitch - th) / 2, w = Math.max(2, sx(v)), top = spec.threshold ? v >= spec.threshold.value : i < hi, m = mt(name), st = ST[m.status];
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${name} ${fmt.n(v, d)}${unit}${m.lo != null ? ` 구간 ${fmt.n(m.lo, d)}~${fmt.n(m.hi, d)}${unit}` : ''}${st ? ' ' + st : ''}`, style: 'outline:none;cursor:default' }, svg);
      text(g, name, { x: M.l - 12, y: y + th / 2 + 5, 'text-anchor': 'end', 'font-size': 14, 'font-weight': top ? 700 : 500, fill: top ? c.ink : c.ink2 });
      if (cfg.soft) svgEl('rect', { x: M.l, y, width: iw, height: th, rx: th / 2, fill: c.grid, opacity: .55 }, g);       // 은은한 트랙
      const col = top ? c.s[0] : c.mute, bar = svgEl('path', Object.assign({ d: barH(M.l, y, w, th, cfg.soft ? th / 2 : 5) }, st ? hollow(m.status, col, c) : { fill: pat(svg, col, top ? 1 : 2) }), g);   // 판정 보류·데이터 부족 = 속 빈 막대
      if (!reduced() && spec.animate !== false) { bar.style.transformOrigin = `${M.l}px ${y}px`; bar.style.transform = 'scaleX(0)'; bar.getBoundingClientRect(); bar.style.transition = `transform .7s cubic-bezier(.22,.8,.3,1) ${i * 45}ms`; bar.style.transform = 'scaleX(1)'; }
      if (m.lo != null && m.hi != null) whisker(g, M.l + sx(m.lo), M.l + sx(m.hi), y + th / 2, th * .7, c.ink, 'h');
      const lx = M.l + Math.max(w, m.hi != null ? sx(m.hi) : 0) + 12, vs = fmt.n(v, d);
      valUnit(g, lx, y + th / 2 + 6, vs, unit, { size: 16, fill: top ? c.ink : c.ink2, unitFill: c.ink2 });
      if (st) text(g, '· ' + st, { x: lx + measure(vs, 16, 700) + measure(unit, 12) + 8, y: y + th / 2 + 5, 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
      svgEl('rect', { x: 0, y: M.t + i * pitch, width: W, height: pitch, fill: 'transparent' }, g);   // 히트 영역 = 행 전체
      const on = e => { bar.style.filter = 'brightness(1.08)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, M.l + w, y); tp.show(px, py, name, [{ value: fmt.n(v, d) + unit, label: spec.metric || '' }, ...(spec.ref ? [{ value: fmt.signed((v / spec.ref.value - 1) * 100, 0) + '%', label: refTip }] : []), ...uncRows(m, x => fmt.n(x, d) + unit)]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { bar.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { bar.style.filter = ''; tp.hide(); });
    });
  }

  /* ============================================================
   * 3) 도넛 — ≤5 조각, 중앙 값, 오른쪽 값 리스트(범례 겸용). 호버 시 중앙 값이 바뀐다.
   * ============================================================ */
  function donut(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host);
    const total = spec.items.reduce((a, i) => a + i[1], 0), R = Math.min(H / 2 - 8, 190), sw = cfg.soft ? 22 : 28, rm = R - sw / 2, cx = R + 12, cy = H / 2;
    const capA = cfg.soft ? (sw / 2) / rm : 0, gapA = (cfg.soft ? 7 : 3) / rm;                    // 둥근 캡이 튀어나오는 만큼 각도를 줄여 간격 유지
    const P = ang => [cx + rm * Math.cos(ang), cy + rm * Math.sin(ang)];
    const arc = (a, b) => { const [x1, y1] = P(a), [x2, y2] = P(b); return `M${x1.toFixed(2)} ${y1.toFixed(2)}A${rm} ${rm} 0 ${b - a > Math.PI ? 1 : 0} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}`; };
    svgEl('circle', { cx, cy, r: rm, fill: 'none', stroke: c.grid, 'stroke-width': sw, opacity: .5 }, svg);            // 트랙 링
    const cLab = text(svg, spec.center.label, { x: cx, y: cy - 20, 'text-anchor': 'middle', 'font-size': 14, fill: c.ink2 });
    let cVal = null;
    const setCenter = (lab, val) => { cLab.textContent = lab; if (cVal) cVal.remove(); const m = /^([\d,.]+)(.*)$/.exec(val) || [0, val, '']; cVal = valUnit(svg, cx, cy + 28, m[1], m[2], { size: 46, fill: c.ink, unitFill: c.ink2, attrs: { 'text-anchor': 'middle' } }); };
    setCenter(spec.center.label, spec.center.value);
    const slices = [], lis = []; let a0 = -Math.PI / 2;
    const reset = () => { setCenter(spec.center.label, spec.center.value); slices.forEach(s => { s.el.setAttribute('stroke-width', sw); s.el.style.opacity = 1; }); lis.forEach(l => l.style.opacity = 1); tp.hide(); };
    const list = { x: cx + R + 72, y: cy - spec.items.length * 26 };
    spec.items.forEach(([name, v], k) => {
      const a = a0, b = a0 + v / total * Math.PI * 2; a0 = b;
      const a2 = a + gapA / 2 + capA, b2 = Math.max(a2 + .002, b - gapA / 2 - capA);
      const el = svgEl('path', { d: arc(a2, b2), fill: 'none', stroke: pat(svg, c.s[k], k % 2 ? 1 : 2), 'stroke-width': sw, 'stroke-linecap': cfg.soft ? 'round' : 'butt', tabindex: 0, 'aria-label': `${name} ${fmt.auto(v)}${spec.unit || ''} ${(v / total * 100).toFixed(0)}%`, style: 'outline:none;transition:opacity .15s,stroke-width .15s' }, svg);
      slices.push({ el });
      const y = list.y + k * 52, row = svgEl('g', { style: 'transition:opacity .15s' }, svg); lis.push(row);
      svgEl('rect', { x: list.x, y: y - 12, width: 14, height: 14, rx: cfg.soft ? 7 : 3, fill: c.s[k] }, row);
      text(row, name, { x: list.x + 24, y: y, 'font-size': 15, fill: c.ink });
      valUnit(row, list.x + 300, y, fmt.auto(v), spec.unit || '', { size: 16, fill: c.ink, unitFill: c.ink2, attrs: { 'text-anchor': 'end' } });
      text(row, (v / total * 100).toFixed(0) + '%', { x: list.x + 360, y: y, 'text-anchor': 'end', 'font-size': 14, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
      svgEl('line', { x1: list.x, x2: list.x + 360, y1: y + 20, y2: y + 20, stroke: c.grid }, row);
      const on = () => { slices.forEach((s, j) => { s.el.style.opacity = j === k ? 1 : .3; lis[j].style.opacity = j === k ? 1 : .35; }); el.setAttribute('stroke-width', sw + 6); setCenter(name, (v / total * 100).toFixed(0) + '%'); };
      [el, row].forEach(t => { t.addEventListener('pointerenter', on); t.addEventListener('pointerleave', reset); });
      el.addEventListener('focus', on); el.addEventListener('blur', reset);
    });
    text(svg, '합계', { x: list.x + 24, y: list.y + spec.items.length * 52 - 4, 'font-size': 13, fill: c.ink2 });
    text(svg, total + (spec.unit || ''), { x: list.x + 300, y: list.y + spec.items.length * 52 - 4, 'text-anchor': 'end', 'font-size': 13, 'font-weight': 700, fill: c.ink2 });
  }

  /* ============================================================
   * 4) 트리맵 — 2단계(그룹→매체). 그룹명은 면 위, 라벨은 "맞을 때만" 안에.
   * spec: { groups:[{name, children:[[name,value]]}], unit:'억' }
   * ============================================================ */
  function squarify(items, x, y, w, h) {                 // items: [{v}] 값 내림차순, 면적 ∝ v
    const out = []; let rest = items.slice();
    while (rest.length) {
      const remTotal = rest.reduce((a, i) => a + i.v, 0), horiz = w >= h, side = horiz ? h : w, scale = (w * h) / remTotal;   // 남은 합계 기준
      let row = [], sum = 0, prev = Infinity;
      while (rest.length) {
        const nx = rest[0], ns = sum + nx.v * scale, cand = row.concat([nx]);
        const ratio = Math.max(...cand.map(i => { const a = i.v * scale; return Math.max(side * side * a / (ns * ns), ns * ns / (side * side * a)); }));
        if (row.length && ratio > prev) break; row = cand; sum = ns; prev = ratio; rest.shift();
      }
      const thick = sum / side; let off = 0;
      row.forEach(i => { const len = i.v * scale / thick; out.push(Object.assign(i, horiz ? { x, y: y + off, w: thick, h: len } : { x: x + off, y, w: len, h: thick })); off += len; });
      if (horiz) { x += thick; w -= thick; } else { y += thick; h -= thick; }
    }
    return out;
  }
  function treemap(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), unit = spec.unit || '';
    const gs = spec.groups.map((g, k) => ({ g, k, v: g.children.reduce((a, i) => a + i[1], 0) })).sort((a, b) => b.v - a.v), grand = gs.reduce((a, g) => a + g.v, 0);
    const GAP = 8, HEAD = 26;
    squarify(gs, 0, 0, W, H).forEach(G => {
      const gx = G.x + (G.x > 0 ? GAP / 2 : 0), gy = G.y + (G.y > 0 ? GAP / 2 : 0), gw = G.w - (G.x > 0 ? GAP / 2 : 0) - (G.x + G.w < W - 1 ? GAP / 2 : 0), gh = G.h - (G.y > 0 ? GAP / 2 : 0) - (G.y + G.h < H - 1 ? GAP / 2 : 0);
      const color = c.s[G.k];
      svgEl('rect', { x: gx, y: gy + 4, width: 10, height: 10, rx: 3, fill: color }, svg);
      text(svg, G.g.name, { x: gx + 17, y: gy + 14, 'font-size': 14, 'font-weight': 700, fill: c.ink });
      text(svg, `${G.v}${unit} · ${(G.v / grand * 100).toFixed(0)}%`, { x: gx + gw, y: gy + 14, 'text-anchor': 'end', 'font-size': 13, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
      const kids = squarify(G.g.children.map(i => ({ n: i[0], v: i[1] })).sort((a, b) => b.v - a.v), gx, gy + HEAD, gw, gh - HEAD);
      kids.forEach(K => {
        const gp = cfg.soft ? 2 : 1, x = K.x + gp, y = K.y + gp, w = K.w - 2 * gp, h = K.h - 2 * gp, fg = inkOn(color);                // 2px 서피스 갭
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${G.g.name} ${K.n} ${K.v}${unit}`, style: 'outline:none' }, svg);
        const rc = svgEl('rect', { x, y, width: w, height: h, rx: cfg.soft ? 14 : 4, fill: pat(svg, color, G.k % 2 ? 1 : 2), style: 'transition:filter .15s' }, g);
        const t1 = measure(K.n, 14, 700), t2 = measure(K.v + unit, 13, 500);
        if (w >= Math.max(t1, t2) + 20 && h >= 46) { text(g, K.n, { x: x + 12, y: y + 24, 'font-size': 14, 'font-weight': 700, fill: fg }); text(g, fmt.auto(K.v) + unit, { x: x + 12, y: y + 43, 'font-size': 13, fill: fg, opacity: .9, style: 'font-variant-numeric:tabular-nums' }); }
        else if (w >= t1 + 16 && h >= 26) text(g, K.n, { x: x + 10, y: y + 19, 'font-size': 13, 'font-weight': 700, fill: fg });       // 이름만
        const on = e => { rc.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, x + w / 2, y); tp.show(px, py, `${G.g.name} › ${K.n}`, [{ value: fmt.auto(K.v) + unit, label: `그룹 내 ${(K.v / G.v * 100).toFixed(0)}% · 전체 ${(K.v / grand * 100).toFixed(0)}%` }]); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { rc.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { rc.style.filter = ''; tp.hide(); });
      });
    });
  }

  /* ============================================================
   * 5) 교차분석 히트맵 — 값이 곧 내용이므로 셀 안에 수치를 싣는다(표+차트 하이브리드). 합계 행·열, 최고값 강조.
   * spec: { rows, cols, values, unit:'%', digits:1, rowLabel, colLabel }
   * ============================================================ */
  function heatmap(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), ramp = seqRamp(host), d = spec.digits ?? 1, unit = spec.unit || '';
    const R = spec.rows.length, C = spec.cols.length, v = spec.values, flat = v.flat(), mn = Math.min(...flat), mx = Math.max(...flat);
    const rowAvg = v.map(r => r.reduce((a, b) => a + b, 0) / C), colAvg = spec.cols.map((_, j) => v.reduce((a, r) => a + r[j], 0) / R), all = flat.reduce((a, b) => a + b, 0) / flat.length;
    const M = { l: 70, t: 46, r: 8, b: 44 }, TOT = 86, gapT = 14;
    const cw = (W - M.l - M.r - TOT - gapT) / C, ch = (H - M.t - M.b - TOT * 0.55 - gapT) / R, G = 3;
    if (spec.colLabel) text(svg, spec.colLabel, { x: M.l, y: 12, 'font-size': 12, fill: c.ink2 });
    spec.cols.forEach((n, j) => text(svg, n, { x: M.l + j * cw + cw / 2, y: M.t - 14, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': 600, fill: c.ink }));
    text(svg, '평균', { x: M.l + C * cw + gapT + TOT / 2, y: M.t - 14, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 600, fill: c.ink2 });
    let best = [0, 0]; v.forEach((r, i) => r.forEach((x, j) => { if (x > v[best[0]][best[1]]) best = [i, j]; }));
    spec.rows.forEach((n, i) => {
      text(svg, n, { x: M.l - 14, y: M.t + i * ch + ch / 2 + 5, 'text-anchor': 'end', 'font-size': 14, 'font-weight': 600, fill: c.ink });
      spec.cols.forEach((cn, j) => {
        const val = v[i][j], fill = seqColor(ramp, (val - mn) / (mx - mn)), x = M.l + j * cw + G / 2, y = M.t + i * ch + G / 2, w = cw - G, h = ch - G;
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${n} ${cn} ${fmt.n(val, d)}${unit}`, style: 'outline:none' }, svg);
        const rc = svgEl('rect', { x, y, width: w, height: h, rx: cfg.soft ? 16 : 5, fill, style: 'transition:filter .15s' }, g);
        if (i === best[0] && j === best[1]) svgEl('rect', { x: x + 2, y: y + 2, width: w - 4, height: h - 4, rx: cfg.soft ? 14 : 4, fill: 'none', stroke: inkOn(fill), 'stroke-width': 2 }, g);
        text(g, fmt.n(val, d) + unit, { x: x + w / 2, y: y + h / 2 + 6, 'text-anchor': 'middle', 'font-size': 18, 'font-weight': 700, fill: inkOn(fill), style: 'font-variant-numeric:tabular-nums' });
        const on = e => { rc.style.filter = 'brightness(1.08)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, x + w / 2, y); tp.show(px, py, `${n} × ${cn}`, [{ value: fmt.n(val, d) + unit, label: spec.metric || '' }, { value: fmt.signed(val - all, d) + 'p', label: '전체 평균 대비' }]); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { rc.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { rc.style.filter = ''; tp.hide(); });
      });
      text(svg, fmt.n(rowAvg[i], d) + unit, { x: M.l + C * cw + gapT + TOT / 2, y: M.t + i * ch + ch / 2 + 5, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 600, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
    });
    const ty = M.t + R * ch + gapT;
    svgEl('line', { x1: M.l, x2: W - M.r, y1: ty - gapT / 2, y2: ty - gapT / 2, stroke: c.grid }, svg);
    text(svg, '평균', { x: M.l - 14, y: ty + 12, 'text-anchor': 'end', 'font-size': 13, 'font-weight': 600, fill: c.ink2 });
    colAvg.forEach((a, j) => text(svg, fmt.n(a, d) + unit, { x: M.l + j * cw + cw / 2, y: ty + 12, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 600, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' }));
    text(svg, fmt.n(all, d) + unit, { x: M.l + C * cw + gapT + TOT / 2, y: ty + 12, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: c.ink, style: 'font-variant-numeric:tabular-nums' });
    // 스케일 범례 (연속 램프 → 반드시 스케일 표기)
    const lx = M.l, ly = H - 14, lw = 160, gid = 'hm' + Math.random().toString(36).slice(2, 6), defs = svgEl('defs', null, svg), lg = svgEl('linearGradient', { id: gid }, defs);
    for (let s = 0; s <= 10; s++) svgEl('stop', { offset: s * 10 + '%', 'stop-color': seqColor(ramp, s / 10) }, lg);
    text(svg, fmt.n(mn, d) + unit, { x: lx, y: ly - 1, 'font-size': 12, fill: c.ink2 });
    svgEl('rect', { x: lx + 40, y: ly - 11, width: lw, height: 8, rx: 4, fill: `url(#${gid})` }, svg);
    text(svg, fmt.n(mx, d) + unit, { x: lx + 40 + lw + 8, y: ly - 1, 'font-size': 12, fill: c.ink2 });
    text(svg, '※ 테두리 = 최고 셀', { x: lx + 40 + lw + 70, y: ly - 1, 'font-size': 12, fill: c.ink2 });
  }

  /* ============================================================
   * 5b) 교차 버블 매트릭스 — 면적 ∝ 값인 원 + 연한 둥근 타일. 히트맵의 "부드러운" 대안(곡선·타원 계열).
   * ============================================================ */
  function bubbles(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), ramp = seqRamp(host), d = spec.digits ?? 1, unit = spec.unit || '';
    const R = spec.rows.length, C = spec.cols.length, v = spec.values, flat = v.flat(), mn = Math.min(...flat), mx = Math.max(...flat), all = flat.reduce((a, b) => a + b, 0) / flat.length;
    const M = { l: 70, t: 44, r: 8, b: 44 }, cw = (W - M.l - M.r) / C, ch = (H - M.t - M.b) / R, rmax = Math.min(cw, ch) / 2 - 8;
    let best = [0, 0]; v.forEach((r, i) => r.forEach((x, j) => { if (x > v[best[0]][best[1]]) best = [i, j]; }));
    spec.cols.forEach((n, j) => text(svg, n, { x: M.l + j * cw + cw / 2, y: M.t - 16, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': 600, fill: c.ink }));
    spec.rows.forEach((n, i) => {
      text(svg, n, { x: M.l - 14, y: M.t + i * ch + ch / 2 + 5, 'text-anchor': 'end', 'font-size': 14, 'font-weight': 600, fill: c.ink });
      spec.cols.forEach((cn, j) => {
        const val = v[i][j], fill = seqColor(ramp, (val - mn) / (mx - mn)), x = M.l + j * cw + 3, y = M.t + i * ch + 3, w = cw - 6, h = ch - 6, cx = x + w / 2, cy = y + h / 2;
        const r = Math.max(7, rmax * Math.sqrt(val / mx));
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${n} ${cn} ${fmt.n(val, d)}${unit}`, style: 'outline:none' }, svg);
        const tile = svgEl('rect', { x, y, width: w, height: h, rx: 22, fill: c.grid, opacity: .45, style: 'transition:opacity .15s' }, g);
        svgEl('circle', { cx, cy, r: r + 5, fill, opacity: .18 }, g);                                   // 후광
        const dot = svgEl('circle', { cx, cy, r, fill, stroke: seqColor(ramp, Math.min(1, (val - mn) / (mx - mn) + .28)), 'stroke-width': 1.5 }, g);   // 옅은 값도 윤곽이 보이도록 한 단계 진한 링
        if (i === best[0] && j === best[1]) svgEl('circle', { cx, cy, r: r + 9, fill: 'none', stroke: c.ink, 'stroke-width': 1.5 }, g);
        const txt = fmt.n(val, d) + unit, tw = measure(txt, 15, 700);
        if (2 * r >= tw + 12) text(g, txt, { x: cx, y: cy + 5.5, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: inkOn(fill), 'pointer-events': 'none', style: 'font-variant-numeric:tabular-nums' });
        else text(g, txt, { x: cx + r + 12, y: cy + 5.5, 'font-size': 14, 'font-weight': 700, fill: c.ink, 'pointer-events': 'none', style: 'font-variant-numeric:tabular-nums' });   // 작은 원: 값은 오른쪽 바깥
        const on = e => { tile.setAttribute('opacity', .8); const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, cx, y); tp.show(px, py, `${n} × ${cn}`, [{ value: txt, label: spec.metric || '' }, { value: fmt.signed(val - all, d) + 'p', label: '전체 평균 대비' }]); };
        const off = () => { tile.setAttribute('opacity', .45); tp.hide(); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', off); g.addEventListener('blur', off);
      });
    });
    // 크기 범례: 원 면적 = 값
    const ly = H - 14; let lx = M.l; text(svg, '원 면적 = ' + (spec.metric || '값'), { x: lx, y: ly + 4, 'font-size': 12, fill: c.ink2 }); lx += 110;
    [mn, (mn + mx) / 2, mx].forEach(val => { const r = Math.max(5, 13 * Math.sqrt(val / mx)); svgEl('circle', { cx: lx + r, cy: ly, r, fill: seqColor(ramp, (val - mn) / (mx - mn)), stroke: c.surface, 'stroke-width': 1.5 }, svg); text(svg, fmt.n(val, d) + unit, { x: lx + 2 * r + 7, y: ly + 4, 'font-size': 12, fill: c.ink2 }); lx += 2 * r + 7 + measure(fmt.n(val, d) + unit, 12) + 22; });
    text(svg, '○ 바깥 링 = 최고 셀', { x: lx + 10, y: ly + 4, 'font-size': 12, fill: c.ink2 });
  }

  /* ============================================================
   * 5c) 퍼널 — 중앙 정렬 막대(너비 ∝ 값) + 단계 사이 리본 + 전 단계 전환 칩 + 최저 전환 단계(병목) 강조.
   *     사다리꼴 깔때기 대신 막대 폭으로 인코딩해 값 비교를 정직하게 유지한다.
   * spec: { stages:[[이름,값]], unit:'명', lead:'노출 1,240만 → 클릭률 3.0%' }
   * ============================================================ */
  function funnel(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), ramp = seqRamp(host), unit = spec.unit || '', soft = cfg.soft;
    const st = spec.stages, n = st.length, v0 = st[0][1];
    const colL = 214, colR = 262, top = spec.lead ? 36 : 10, bot = 6, cx = colL + (W - colL - colR) / 2, fullW = W - colL - colR - 6;
    const pitch = (H - top - bot) / n, th = 24;
    const conv = st.map((s, i) => i ? s[1] / st[i - 1][1] : null);
    let worst = spec.worst ?? 1; if (spec.worst == null) for (let i = 2; i < n; i++) if (conv[i] < conv[worst]) worst = i;       // 최저 전환 = 병목 (스펙 해석기가 계산해 주면 그 값을 쓴다)
    const col = i => seqColor(ramp, .3 + .65 * (n > 1 ? i / (n - 1) : 0));                                // 서수 램프(순서 있는 단계)
    const yT = i => top + i * pitch + (pitch - th) / 2, wOf = i => Math.max(8, fullW * st[i][1] / v0);
    if (spec.lead) text(svg, spec.lead, { x: 0, y: 16, 'font-size': 13, fill: c.ink2 });
    text(svg, '전 단계 대비 전환', { x: W - colR + 16, y: 16, 'font-size': 12, fill: c.ink2 });
    // 리본(단계 사이) — 막대 뒤에 먼저 그린다
    for (let i = 0; i < n - 1; i++) {
      const ya = yT(i) + th, yb = yT(i + 1), ym = (ya + yb) / 2, L1 = cx - wOf(i) / 2, R1 = cx + wOf(i) / 2, L2 = cx - wOf(i + 1) / 2, R2 = cx + wOf(i + 1) / 2;
      const d = soft ? `M${L1} ${ya}C${L1} ${ym} ${L2} ${ym} ${L2} ${yb}L${R2} ${yb}C${R2} ${ym} ${R1} ${ym} ${R1} ${ya}Z` : `M${L1} ${ya}L${L2} ${yb}L${R2} ${yb}L${R1} ${ya}Z`;
      svgEl('path', { d, fill: col(i + 1), opacity: i + 1 === worst ? .34 : .15 }, svg);
    }
    st.forEach(([name, v], i) => {
      const yc = yT(i) + th / 2, w = wOf(i), x = cx - w / 2;
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${name} ${fmt.n(v)}${unit}${i ? ' 전 단계 대비 ' + (conv[i] * 100).toFixed(1) + '%' : ''}`, style: 'outline:none' }, svg);
      const bar = svgEl('rect', { x, y: yT(i), width: w, height: th, rx: soft ? th / 2 : 4, fill: pat(svg, col(i), i % 2 ? 1 : 2), style: 'transition:filter .15s' }, g);
      if (!reduced() && spec.animate !== false) { bar.style.transformBox = 'fill-box'; bar.style.transformOrigin = 'center'; bar.style.transform = 'scaleX(0)'; bar.getBoundingClientRect(); bar.style.transition = `transform .6s cubic-bezier(.22,.8,.3,1) ${i * 70}ms, filter .15s`; bar.style.transform = 'scaleX(1)'; }
      svgEl('circle', { cx: 11, cy: yc, r: 11, fill: col(i) }, g);                                                            // 서수 칩
      text(g, String(i + 1), { x: 11, y: yc + 4.5, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 700, fill: inkOn(col(i)) });
      text(g, name, { x: 32, y: yc - 3, 'font-size': 15, 'font-weight': 600, fill: c.ink });
      valUnit(g, 32, yc + 17, fmt.n(v), unit, { size: 16, fill: c.ink, unitFill: c.ink2 });
      svgEl('rect', { x: 0, y: top + i * pitch, width: W, height: pitch, fill: 'transparent' }, g);                           // 히트 영역 = 행 전체
      if (i) {                                                                                                               // 전환 칩 + 지시선 + 이탈 수
        const ym = (yT(i - 1) + th + yT(i)) / 2, isW = i === worst, txt = (conv[i] * 100).toFixed(1) + '%', cw = measure(txt, 15, 700) + 22, chipX = W - colR + 16;
        const edge = cx + (wOf(i - 1) + wOf(i)) / 4 + 6;
        svgEl('line', { x1: edge, x2: chipX - 6, y1: ym, y2: ym, stroke: c.axis, 'stroke-width': 1 }, g);
        svgEl('circle', { cx: edge, cy: ym, r: 3.5, fill: col(i), stroke: c.surface, 'stroke-width': 1.5 }, g);
        svgEl('rect', { x: chipX, y: ym - 14, width: cw, height: 28, rx: soft ? 14 : 6, fill: isW ? c.ink : c.grid }, g);
        text(g, txt, { x: chipX + cw / 2, y: ym + 5.5, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: isW ? c.surface : c.ink, style: 'font-variant-numeric:tabular-nums' });
        text(g, `이탈 ${fmt.n(st[i - 1][1] - v)}${isW ? ' · 병목' : ''}`, { x: chipX + cw + 10, y: ym + 4.5, 'font-size': 12, 'font-weight': isW ? 700 : 500, fill: isW ? c.ink : c.ink2 });
      }
      const on = e => { bar.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, cx + w / 2, yc);
        tp.show(px, py, name, [{ value: fmt.n(v) + unit, label: '사용자' }, ...(i ? [{ value: (conv[i] * 100).toFixed(1) + '%', label: '전 단계 대비' }, { value: fmt.n(st[i - 1][1] - v) + unit, label: '이탈' }] : []), { value: (v / v0 * 100).toFixed(1) + '%', label: st[0][0] + ' 대비' }]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { bar.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { bar.style.filter = ''; tp.hide(); });
    });
  }

  /* ============================================================
   * 6) KPI 드라이버 트리 — 가로 트리, 핵심 경로만 강조색. 라벨은 서피스 헤일로로 링크와 분리.
   * spec: { tree:{name,value,hl,children} }
   * ============================================================ */
  function tree(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host);
    const leaves = []; (function walk(n, d) { n.d = d; if (!n.children) leaves.push(n); else n.children.forEach(k => walk(k, d + 1)); })(spec.tree, 0);
    const depth = Math.max(...leaves.map(l => l.d)), M = { l: 20, r: 190, t: 16, b: 16 }, dx = (W - M.l - M.r) / depth, dy = (H - M.t - M.b) / (leaves.length - 1 || 1);
    leaves.forEach((l, i) => l.y = M.t + i * dy);
    (function place(n) { n.x = M.l + n.d * dx; if (n.children) { n.children.forEach(place); n.y = (n.children[0].y + n.children[n.children.length - 1].y) / 2; } })(spec.tree);
    const links = [], nodes = []; (function col(n) { nodes.push(n); (n.children || []).forEach(k => { links.push([n, k]); col(k); }); })(spec.tree);
    links.sort((a, b) => (a[1].hl ? 1 : 0) - (b[1].hl ? 1 : 0)).forEach(([p, k]) => {
      const mx = (p.x + k.x) / 2;
      svgEl('path', { d: `M${p.x} ${p.y}C${mx} ${p.y} ${mx} ${k.y} ${k.x} ${k.y}`, fill: 'none', stroke: k.hl ? c.s[0] : c.axis, 'stroke-width': k.hl ? 2.5 : 1.5, 'stroke-linecap': 'round' }, svg);
    });
    nodes.forEach(n => {
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${n.name} ${n.value}`, style: 'outline:none' }, svg), hl = n.hl || n.d === 0;
      if (hl && cfg.soft) svgEl('circle', { cx: n.x, cy: n.y, r: 13, fill: c.s[0], opacity: .16 }, g);
      svgEl('circle', { cx: n.x, cy: n.y, r: hl ? 7 : 5.5, fill: hl ? c.s[0] : c.mute, stroke: c.surface, 'stroke-width': 2.5 }, g);
      const halo = { 'paint-order': 'stroke', stroke: c.surface, 'stroke-width': 5, 'stroke-linejoin': 'round' };
      if (hl && cfg.soft) { const vw = measure(n.value, 15, 700) + 16; svgEl('rect', n.children ? { x: n.x - vw / 2, y: n.y - 28, width: vw, height: 23, rx: 11.5, fill: c.s[0], opacity: .13 } : { x: n.x + 14 - 8, y: n.y + 1, width: vw, height: 22, rx: 11, fill: c.s[0], opacity: .13 }, g); }
      if (n.children) {                                   // 부모: 노드 위 중앙 → 좌우로 드나드는 링크와 겹치지 않는다
        text(g, n.name, Object.assign({ x: n.x, y: n.y - 26, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': hl ? 700 : 500, fill: hl ? c.ink : c.ink2 }, halo));
        text(g, n.value, Object.assign({ x: n.x, y: n.y - 10, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: c.ink, style: 'font-variant-numeric:tabular-nums' }, halo));
      } else {
        text(g, n.name, Object.assign({ x: n.x + 14, y: n.y - 2, 'font-size': 14, 'font-weight': hl ? 700 : 500, fill: hl ? c.ink : c.ink2 }, halo));
        text(g, n.value, Object.assign({ x: n.x + 14, y: n.y + 16, 'font-size': 14, 'font-weight': 700, fill: c.ink, style: 'font-variant-numeric:tabular-nums' }, halo));
      }
      g.addEventListener('pointermove', e => tp.show(e.clientX, e.clientY, n.name, [{ value: n.value, label: n.note || (n.children ? `하위 ${n.children.length}개 요인` : '말단 지표') }]));
      g.addEventListener('pointerleave', () => tp.hide());
    });
  }

  /* ============================================================
   * 7) 한국 시도 단계구분도 — 순차 램프 + 상·하위 직접 라벨 + 오른쪽 랭킹(표 겸용)
   * spec: { geo:[{name,type,coords}], values:{서울:68}, unit:'%', metric }
   * ============================================================ */
  function choropleth(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), ramp = seqRamp(host), unit = spec.unit || '';
    const rings = f => f.type === 'Polygon' ? [f.coords] : f.coords;
    let lo = [1e9, 1e9], hi = [-1e9, -1e9]; spec.geo.forEach(f => rings(f).forEach(p => p[0].forEach(([x, y]) => { lo = [Math.min(lo[0], x), Math.min(lo[1], y)]; hi = [Math.max(hi[0], x), Math.max(hi[1], y)]; })));
    const k = Math.cos(36 * Math.PI / 180), mapW = Math.min(W * .5, 470), sc = Math.min(mapW / ((hi[0] - lo[0]) * k), (H - 12) / (hi[1] - lo[1])), ox = 10 + (mapW - (hi[0] - lo[0]) * k * sc) / 2, oy = 6;
    const P = ([x, y]) => [ox + (x - lo[0]) * k * sc, oy + (hi[1] - y) * sc];
    const vals = Object.values(spec.values), mn = Math.min(...vals), mx = Math.max(...vals), col = v => seqColor(ramp, (v - mn) / (mx - mn));
    const sorted = Object.entries(spec.values).sort((a, b) => b[1] - a[1]), label = new Set([sorted[0][0], sorted[1][0], sorted[2][0], sorted[sorted.length - 1][0]]);
    const shapes = {}, fid = 'sh' + Math.random().toString(36).slice(2, 6);
    const defs = svgEl('defs', null, svg), flt = svgEl('filter', { id: fid, x: '-10%', y: '-10%', width: '120%', height: '130%' }, defs);
    svgEl('feDropShadow', { dx: 0, dy: cfg.soft ? 7 : 0, stdDeviation: cfg.soft ? 7 : 0, 'flood-color': c.ink, 'flood-opacity': .14 }, flt);
    const mapG = svgEl('g', { filter: `url(#${fid})` }, svg);
    spec.geo.forEach(f => {
      const v = spec.values[f.name], fill = col(v);
      let d = '', best = { a: 0 };
      rings(f).forEach(poly => poly.forEach((ring, ri) => { const pts = ring.map(P); if (pts.length < 12 && ri === 0 && Math.abs(pts[0][0] - pts[Math.floor(pts.length / 2)][0]) < 5) return; d += 'M' + pts.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L') + 'Z'; if (!ri) { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), bb = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) }; bb.a = (bb.x1 - bb.x0) * (bb.y1 - bb.y0); if (bb.a > best.a) best = bb; } }));
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${f.full} ${fmt.auto(v)}${unit}`, style: 'outline:none' }, mapG);
      const p = svgEl('path', { d, fill, stroke: c.surface, 'stroke-width': 1.5, 'stroke-linejoin': 'round', style: 'transition:filter .15s' }, g);
      shapes[f.name] = { g, p, best, fill };
      const on = e => { p.style.filter = 'brightness(1.1) drop-shadow(0 1px 2px rgba(0,0,0,.35))'; g.parentNode.appendChild(g); rowHi(f.name, true); const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, (best.x0 + best.x1) / 2, best.y0); tp.show(px, py, f.full, [{ value: fmt.auto(v) + unit, label: spec.metric || '' }, { value: `${sorted.findIndex(s => s[0] === f.name) + 1}위 / ${sorted.length}`, label: '순위' }]); };
      const off = () => { p.style.filter = ''; rowHi(f.name, false); tp.hide(); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', off); g.addEventListener('blur', off);
    });
    Object.entries(shapes).forEach(([n, s]) => {                         // 라벨: 선택적 + 들어갈 때만
      const w = s.best.x1 - s.best.x0, t = measure(n, 13, 700);
      const sh = (spec.labelShift || {})[n] || [0, 0];
      if (label.has(n) && w >= t + 8) text(s.g, n, { x: (s.best.x0 + s.best.x1) / 2 + sh[0] * w, y: (s.best.y0 + s.best.y1) / 2 + 4.5 + sh[1] * (s.best.y1 - s.best.y0), 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 700, fill: inkOn(s.fill), 'pointer-events': 'none' });
    });
    // 오른쪽: 랭킹 리스트 (얇은 막대, 지도와 상호 하이라이트)
    const lx = mapW + 60, lw = W - lx - 10, rowH = Math.min(30, (H - 40) / sorted.length), rows = {};
    text(svg, `${spec.metric || '지표'} 순위`, { x: lx, y: 14, 'font-size': 12, fill: c.ink2 });
    sorted.forEach(([n, v], i) => {
      const y = 34 + i * rowH, g = svgEl('g', { style: 'transition:opacity .15s' }, svg); rows[n] = g;
      text(g, String(i + 1), { x: lx, y: y + 11, 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
      text(g, n, { x: lx + 24, y: y + 11, 'font-size': 14, 'font-weight': i < 3 ? 700 : 500, fill: i < 3 ? c.ink : c.ink2 });
      const bx = lx + 76, bw = (lw - 76 - 44) * (v / mx);
      svgEl('rect', { x: bx, y: y + 3, width: bw, height: 8, rx: 4, fill: shapes[n].fill }, g);
      text(g, fmt.auto(v) + unit, { x: bx + bw + 8, y: y + 11, 'font-size': 13, 'font-weight': 700, fill: i < 3 ? c.ink : c.ink2, style: 'font-variant-numeric:tabular-nums' });
      g.addEventListener('pointerenter', () => shapes[n].g.dispatchEvent(new PointerEvent('pointermove', { clientX: 0, clientY: 0 })));
      g.addEventListener('pointerleave', () => shapes[n].g.dispatchEvent(new Event('pointerleave')));
    });
    function rowHi(name, on) { Object.entries(rows).forEach(([n, g]) => g.style.opacity = on && n !== name ? .35 : 1); }
  }

  /* ---------- 표 보기(접근성 트윈) ---------- */
  function table(host, head, rows) {
    host.replaceChildren();
    const t = document.createElement('table'); t.className = 'viz-table';
    const th = t.createTHead().insertRow(); head.forEach(h => { const c = document.createElement('th'); c.textContent = h; th.appendChild(c); });
    const tb = t.createTBody(); rows.forEach(r => { const tr = tb.insertRow(); r.forEach((v, i) => { const c = tr.insertCell(); c.textContent = v; if (i) c.className = 'num'; }); });
    host.appendChild(t);
  }

  /* ============================================================
   * 8) 워터폴 — 시작 합계 → 증감 → 끝 합계. 증가=강조색, 감소=하락색(+부호 병기), 합계=중립. 연결선은 헤어라인.
   * spec: { steps:[[이름,값,'total'?]], unit }
   * ============================================================ */
  function waterfall(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), unit = spec.unit || '', soft = cfg.soft, st = spec.steps, n = st.length, wd = st.some(r => Math.round(r[1] * 1e6) % 1e6) ? 1 : 0;
    let cum = 0; const B = st.map(r => { const tot = r.length > 2, s0 = tot ? 0 : cum; cum = tot ? r[1] : cum + r[1]; return { name: r[0], v: r[1], tot, lo: Math.min(s0, cum), hi: Math.max(s0, cum), end: cum }; });
    const M = { l: 44, r: 16, t: 40, b: 38 }, iw = W - M.l - M.r, ih = H - M.t - M.b, ticks = niceTicks(0, Math.max(...B.map(b => b.hi)) * 1.06, 6), y1 = ticks[ticks.length - 1];
    const Y = v => M.t + ih - v / y1 * ih, band = iw / n, bw = Math.min(58, band * .62), cx = i => M.l + band * (i + .5), net = B[n - 1].v - B[0].v;
    [['증가', c.s[0]], ['감소', c.down], ['합계', c.ink2]].reduce((x, [lab, col]) => { svgEl('rect', { x, y: 6, width: 12, height: 12, rx: soft ? 6 : 3, fill: col }, svg); text(svg, lab, { x: x + 18, y: 16.5, 'font-size': 13, fill: c.ink2 }); return x + 18 + measure(lab, 13) + 20; }, M.l);
    ticks.forEach(v => { svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: v === 0 ? c.axis : c.grid }, svg); text(svg, fmt.n(v), { x: M.l - 10, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' }); });
    B.forEach((b, i) => { if (i < n - 1) svgEl('line', { x1: cx(i) + bw / 2, x2: cx(i + 1) - bw / 2, y1: Y(b.end), y2: Y(b.end), stroke: c.axis }, svg); });
    B.forEach((b, i) => {
      const col = b.tot ? c.ink2 : b.v >= 0 ? pat(svg, c.s[0], 1) : pat(svg, c.down, 2), h = Math.max(2, Y(b.lo) - Y(b.hi));
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${b.name} ${b.tot ? fmt.n(b.v, wd) : (b.v > 0 ? '+' : '−') + fmt.n(Math.abs(b.v), wd)}${unit}`, style: 'outline:none' }, svg);
      const bar = svgEl('rect', { x: cx(i) - bw / 2, y: Y(b.hi), width: bw, height: h, rx: soft ? 7 : 3, fill: col, style: 'transition:filter .15s' }, g);
      if (!reduced() && spec.animate !== false) { bar.style.transformBox = 'fill-box'; bar.style.transformOrigin = 'bottom'; bar.style.transform = 'scaleY(0)'; bar.getBoundingClientRect(); bar.style.transition = `transform .6s cubic-bezier(.22,.8,.3,1) ${i * 50}ms, filter .15s`; bar.style.transform = 'scaleY(1)'; }
      valUnit(g, cx(i), Y(b.hi) - 8, b.tot ? fmt.n(b.v, wd) : (b.v > 0 ? '+' : '−') + fmt.n(Math.abs(b.v), wd), unit, { size: 15, fill: c.ink, unitFill: c.ink2, attrs: { 'text-anchor': 'middle' } });
      text(g, b.name, { x: cx(i), y: H - 12, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': b.tot ? 700 : 500, fill: b.tot ? c.ink : c.ink2 });
      svgEl('rect', { x: cx(i) - band / 2, y: M.t, width: band, height: ih + M.b, fill: 'transparent' }, g);
      const on = e => { bar.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, cx(i), Y(b.hi));
        tp.show(px, py, b.name, [{ value: (b.tot ? fmt.n(b.v, wd) : (b.v > 0 ? '+' : '−') + fmt.n(Math.abs(b.v), wd)) + unit, label: b.tot ? '합계' : '증감' }, { value: fmt.n(b.end, wd) + unit, label: '누계' }, ...(b.tot ? [] : [{ value: fmt.signed(b.v / net * 100, 0) + '%', label: '순증감 대비' }])]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { bar.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { bar.style.filter = ''; tp.hide(); });
    });
  }

  /* ============================================================
   * 9) 나비(윙) 막대 — 가운데 라벨 열, 양쪽으로 같은 스케일 막대. 격차가 가장 큰 행을 띠와 칩으로 강조.
   * spec: { rows, left:{name,values}, right:{name,values}, unit, digits, highlight(행 인덱스) }
   * ============================================================ */
  function wing(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), unit = spec.unit || '', dg = spec.digits ?? 1, soft = cfg.soft, R = spec.rows.length, L = spec.left, Rt = spec.right;
    const M = { t: 40, b: 6 }, gapW = 92, mid = W / 2, side = (W - gapW) / 2 - 120, mx = Math.max(...L.values, ...Rt.values) * 1.08, sx = v => v / mx * side, pitch = (H - M.t - M.b) / R, th = Math.min(24, pitch * .56);
    svgEl('rect', { x: mid - gapW / 2 - 20 - measure(L.name, 14, 700), y: 8, width: 12, height: 12, rx: soft ? 6 : 3, fill: c.s[0] }, svg); text(svg, L.name, { x: mid - gapW / 2 - 2, y: 19, 'text-anchor': 'end', 'font-size': 14, 'font-weight': 700, fill: c.ink });
    svgEl('rect', { x: mid + gapW / 2 + 2, y: 8, width: 12, height: 12, rx: soft ? 6 : 3, fill: c.s[1] }, svg); text(svg, Rt.name, { x: mid + gapW / 2 + 20, y: 19, 'font-size': 14, 'font-weight': 700, fill: c.ink });
    const barL = (xr, y, w, h, r) => { r = Math.min(r, w, h / 2); return `M${xr} ${y}H${xr - w + r}Q${xr - w} ${y} ${xr - w} ${y + r}V${y + h - r}Q${xr - w} ${y + h} ${xr - w + r} ${y + h}H${xr}Z`; };
    spec.rows.forEach((name, i) => {
      const y = M.t + i * pitch + (pitch - th) / 2, yc = y + th / 2, lv = L.values[i], rv = Rt.values[i], hl = i === spec.highlight, rad = soft ? th / 2 : 4;
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${name} ${L.name} ${fmt.n(lv, dg)}${unit} ${Rt.name} ${fmt.n(rv, dg)}${unit}`, style: 'outline:none' }, svg);
      if (hl) svgEl('rect', { x: 0, y: M.t + i * pitch + 2, width: W, height: pitch - 4, rx: soft ? 14 : 4, fill: c.ink, opacity: .045 }, g);
      text(g, name, { x: mid, y: yc + 5, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': hl ? 700 : 600, fill: c.ink });
      const bl = svgEl('path', { d: barL(mid - gapW / 2, y, Math.max(2, sx(lv)), th, rad), fill: pat(svg, c.s[0], 1), style: 'transition:filter .15s' }, g), br = svgEl('path', { d: barH(mid + gapW / 2, y, Math.max(2, sx(rv)), th, rad), fill: pat(svg, c.s[1], 2), style: 'transition:filter .15s' }, g);
      valUnit(g, mid - gapW / 2 - sx(lv) - 8, yc + 6, fmt.n(lv, dg), unit, { size: 15, fill: c.ink, unitFill: c.ink2, attrs: { 'text-anchor': 'end' } });
      valUnit(g, mid + gapW / 2 + sx(rv) + 8, yc + 6, fmt.n(rv, dg), unit, { size: 15, fill: c.ink, unitFill: c.ink2 });
      if (hl) { const gap = rv - lv, txt = `${gap > 0 ? Rt.name : L.name} +${fmt.n(Math.abs(gap), dg)}${unit === '%' ? '%p' : unit}`, w = measure(txt, 13, 700) + 20; svgEl('rect', { x: W - w - 4, y: yc - 13, width: w, height: 26, rx: soft ? 13 : 6, fill: c.ink }, g); text(g, txt, { x: W - w / 2 - 4, y: yc + 4.5, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 700, fill: c.surface }); }
      svgEl('rect', { x: 0, y: M.t + i * pitch, width: W, height: pitch, fill: 'transparent' }, g);
      const on = e => { bl.style.filter = br.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, mid, yc); tp.show(px, py, name, [{ color: c.s[0], value: fmt.n(lv, dg) + unit, label: L.name }, { color: c.s[1], value: fmt.n(rv, dg) + unit, label: Rt.name }, { value: fmt.signed(rv - lv, dg) + (unit === '%' ? '%p' : unit), label: `격차 (${Rt.name} − ${L.name})` }]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { bl.style.filter = br.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { bl.style.filter = br.style.filter = ''; tp.hide(); });
    });
  }

  /* ============================================================
   * 10) 우선순위 사분면(버블) — x·y 기준선으로 4분면, 버블 면적 ∝ 크기. 이야기 사분면(증액 후보·효율 점검)만 강조색.
   * spec: { points:[{name,x,y,size}], xRef, yRef, quadrants:{tl,tr,bl,br}, xLabel, yLabel, sizeLabel, xUnit, yUnit }
   * ============================================================ */
  function quadrant(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), P = spec.points, Q = spec.quadrants || {}, xu = spec.xUnit || '', yu = spec.yUnit || '', soft = cfg.soft;
    // 상태 범례가 붙으면 기준선 라벨과 겹치지 않게 위 여백을 늘린다
    const M = { l: 62, r: 24, t: P.some(p => ST[p.status]) ? 50 : 34, b: 52 }, iw = W - M.l - M.r, ih = H - M.t - M.b, xt = niceTicks(0, Math.max(...P.map(p => Math.max(p.x, p.x_hi ?? 0))) * 1.1, 5), yt = niceTicks(0, Math.max(...P.map(p => Math.max(p.y, p.y_hi ?? 0))) * 1.12, 5), x1 = xt[xt.length - 1], y1 = yt[yt.length - 1];
    const X = v => M.l + v / x1 * iw, Y = v => M.t + ih - v / y1 * ih, smax = Math.max(...P.map(p => p.size || 1)), rad = p => 7 + 26 * Math.sqrt((p.size || 1) / smax);
    const cls = p => (p.y >= spec.yRef ? 't' : 'b') + (p.x < spec.xRef ? 'l' : 'r'), colOf = p => cls(p) === 'tl' ? c.s[0] : cls(p) === 'br' ? c.s[1] : c.mute;
    svgEl('rect', { x: M.l, y: M.t, width: X(spec.xRef) - M.l, height: Y(spec.yRef) - M.t, fill: c.s[0], opacity: .07, rx: soft ? 12 : 0 }, svg);
    svgEl('rect', { x: X(spec.xRef), y: Y(spec.yRef), width: W - M.r - X(spec.xRef), height: M.t + ih - Y(spec.yRef), fill: c.s[1], opacity: .07, rx: soft ? 12 : 0 }, svg);
    yt.forEach(v => { svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: v === 0 ? c.axis : c.grid }, svg); text(svg, fmt.n(v, v % 1 ? 1 : 0), { x: M.l - 10, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' }); });
    xt.forEach(v => text(svg, fmt.n(v), { x: X(v), y: M.t + ih + 18, 'text-anchor': 'middle', 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' }));
    text(svg, spec.xLabel || '', { x: M.l + iw / 2, y: H - 8, 'text-anchor': 'middle', 'font-size': 13, fill: c.ink2 });
    text(svg, spec.yLabel || '', { x: 14, y: M.t + ih / 2, 'text-anchor': 'middle', 'font-size': 13, fill: c.ink2, transform: `rotate(-90 14 ${M.t + ih / 2})` });
    svgEl('line', { x1: X(spec.xRef), x2: X(spec.xRef), y1: M.t, y2: M.t + ih, stroke: c.ink2 }, svg); svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(spec.yRef), y2: Y(spec.yRef), stroke: c.ink2 }, svg);
    text(svg, spec.xRefLabel || `평균 ${fmt.n(spec.xRef, 1)}${xu}`, { x: X(spec.xRef), y: M.t - 8, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 600, fill: c.ink2 });   // 평균·중앙값·기준(숫자)을 구분해 표기 (v1.1)
    text(svg, spec.yRefLabel || `평균 ${fmt.n(spec.yRef, 1)}${yu}`, { x: W - M.r, y: Y(spec.yRef) - 6, 'text-anchor': 'end', 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
    [['tl', M.l + 10, M.t + 20, 'start'], ['tr', W - M.r - 10, M.t + 20, 'end'], ['bl', M.l + 10, M.t + ih - 10, 'start'], ['br', W - M.r - 10, M.t + ih - 10, 'end']].forEach(([k, x, y, a]) => Q[k] && text(svg, Q[k], { x, y, 'text-anchor': a, 'font-size': 13, 'font-weight': 700, fill: k === 'tl' ? c.ink : k === 'br' ? c.ink : c.ink2, opacity: k === 'tl' || k === 'br' ? 1 : .8 }));
    const boxes = [], hit = (b, o) => !(b.x1 < o.x0 || b.x0 > o.x1 || b.y1 < o.y0 || b.y0 > o.y1);
    P.forEach(p => boxes.push({ x0: X(p.x) - rad(p), x1: X(p.x) + rad(p), y0: Y(p.y) - rad(p), y1: Y(p.y) + rad(p) }));
    P.slice().sort((a, b) => (b.size || 1) - (a.size || 1)).forEach(p => {
      const st = ST[p.status], m = { lo: p.y_lo, hi: p.y_hi, p: p.p, n: p.n, status: p.status };
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${p.name} ${spec.xLabel || 'x'} ${p.x}${xu} ${spec.yLabel || 'y'} ${p.y}${yu}${p.y_lo != null ? ` 구간 ${p.y_lo}~${p.y_hi}${yu}` : ''}${st ? ' ' + st : ''}`, style: 'outline:none' }, svg), cx = X(p.x), cy = Y(p.y), r = rad(p), col = colOf(p);
      if (p.y_lo != null && p.y_hi != null) whisker(g, Y(Math.max(0, p.y_lo)), Y(p.y_hi), cx, 10, c.ink2, 'v');            // 구간 수염은 점 뒤에
      if (p.x_lo != null && p.x_hi != null) whisker(g, X(Math.max(0, p.x_lo)), X(p.x_hi), cy, 10, c.ink2, 'h');
      const dot = svgEl('circle', Object.assign({ cx, cy, r, style: 'transition:filter .15s' }, st ? hollow(p.status, col, c) : { fill: col, opacity: .88, stroke: c.surface, 'stroke-width': 2 }), g); svgEl('circle', { cx, cy, r: Math.max(r, 14) + 6, fill: 'transparent' }, g);
      const w = measure(p.name, 13, 600), cand = [[cx + r + 6, cy + 4.5, 'start', cx + r + 6, cx + r + 6 + w], [cx - r - 6, cy + 4.5, 'end', cx - r - 6 - w, cx - r - 6], [cx - w / 2, cy - r - 6, 'middle', cx - w / 2, cx + w / 2], [cx - w / 2, cy + r + 16, 'middle', cx - w / 2, cx + w / 2]];
      for (const [lx, ly, an, a0, a1] of cand) { const b = { x0: a0, x1: a1, y0: ly - 13, y1: ly + 3 }; if (a0 < M.l || a1 > W - M.r || b.y0 < M.t || b.y1 > M.t + ih) continue; if (boxes.some(o => hit(b, o) && !(o.self))) continue; boxes.push(Object.assign(b, { self: false })); text(g, p.name, { x: lx, y: ly, 'text-anchor': an, 'font-size': 13, 'font-weight': 600, fill: c.ink, 'pointer-events': 'none' }); break; }   // 라벨은 겹치지 않을 때만 (안 되면 툴팁)
      const on = e => { dot.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, cx, cy - r); tp.show(px, py, p.name, [{ value: fmt.auto(p.x) + xu, label: spec.xLabel || 'x' }, { value: fmt.auto(p.y) + yu, label: spec.yLabel || 'y' }, ...(p.size != null ? [{ value: fmt.auto(p.size), label: spec.sizeLabel || '크기' }] : []), { value: Q[cls(p)] || '', label: '사분면' }, ...uncRows(m, x => fmt.auto(x) + yu, `구간(${spec.yLabel || 'y'})`)]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { dot.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { dot.style.filter = ''; tp.hide(); });
    });
    const lg = [[Q.tl, c.s[0]], [Q.br, c.s[1]], ['그 외', c.mute]].concat(Object.keys(ST).filter(k => P.some(p => p.status === k)).map(k => [ST[k], c.ink2, k]));   // 속 빈 원이 있으면 범례에 뜻을 적는다
    lg.reduce((x, [lab, col, k]) => { if (!lab) return x; svgEl('circle', Object.assign({ cx: x + 6, cy: 12, r: 6 }, k ? Object.assign(hollow(k, col, c), { 'stroke-width': 1.5 }) : { fill: col }), svg); text(svg, lab, { x: x + 18, y: 16.5, 'font-size': 13, fill: c.ink2 }); return x + 18 + measure(lab, 13) + 20; }, M.l);
  }

  /* ============================================================
   * 11) 불렛(KPI 달성도) — 실적/목표를 100% 기준으로 정규화한 한 줄 막대. 목표 눈금 + 구간 띠 + 달성/미달 칩(색+글자 이중 표기).
   * spec: { items:[{name,actual,target,unit,lower_is_better}] }
   * ============================================================ */
  function bullet(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), I = spec.items, soft = cfg.soft, ach = I.map(i => i.lower_is_better ? i.target / i.actual : i.actual / i.target);
    const ci = I.map(i => i.lo == null || i.hi == null ? null : i.lower_is_better ? [i.target / i.hi, i.target / i.lo] : [i.lo / i.target, i.hi / i.target]);   // 실적 구간 → 달성률 구간
    const ax = Math.max(1.3, Math.max(...ach) * 1.08, ...ci.map(r => r ? r[1] * 1.04 : 0));
    const M = { l: 250, r: 150, t: 40, b: 6 }, x0 = M.l, x1 = W - M.r, X = a => x0 + a / ax * (x1 - x0), pitch = (H - M.t - M.b) / I.length, bh = 12, th = 28;
    const defs = svgEl('defs', null, svg);
    [[0, 50], [50, 100], [100, 130]].forEach(([a, b]) => text(svg, a === 100 ? '목표 100%' : a + '%', { x: X(a / 100), y: 22, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': a === 100 ? 700 : 500, fill: a === 100 ? c.ink : c.ink2 }));
    I.forEach((it, i) => {
      const yc = M.t + i * pitch + pitch / 2, a = ach[i], met = a >= 1, st = ST[it.status], col = st ? c.ink2 : met ? c.s[0] : c.s[1], g = svgEl('g', { tabindex: 0, 'aria-label': `${it.name} 실적 ${fmt.auto(it.actual)}${it.unit || ''} 목표 ${fmt.auto(it.target)}${it.unit || ''} 달성률 ${(a * 100).toFixed(0)}%${ci[i] ? ` 구간 ${fmt.auto(it.lo)}~${fmt.auto(it.hi)}${it.unit || ''}` : ''}${st ? ' ' + st : ''}`, style: 'outline:none' }, svg);
      text(g, it.name, { x: 0, y: yc - 3, 'font-size': 15, 'font-weight': 600, fill: c.ink }); text(g, `실적 ${fmt.auto(it.actual)}${it.unit || ''} · 목표 ${fmt.auto(it.target)}${it.unit || ''}${it.lower_is_better ? ' (낮을수록 좋음)' : ''}`, { x: 0, y: yc + 15, 'font-size': 12, fill: c.ink2 });
      if (ci[i]) text(g, `구간 ${fmt.auto(it.lo)}~${fmt.auto(it.hi)}${it.unit || ''}${it.p != null ? ` · 확률 ${it.p.toFixed(2)}` : ''}`, { x: 0, y: yc + 31, 'font-size': 12, fill: c.ink2 });   // 내보낸 그림에도 구간이 남게
      const cid = 'bc' + Math.random().toString(36).slice(2, 7), cp = svgEl('clipPath', { id: cid }, defs); svgEl('rect', { x: x0, y: yc - th / 2, width: x1 - x0, height: th, rx: soft ? th / 2 : 3 }, cp);
      const tr = svgEl('g', { 'clip-path': `url(#${cid})` }, g);
      svgEl('rect', { x: x0, y: yc - th / 2, width: X(.9) - x0, height: th, fill: c.grid, opacity: .95 }, tr); svgEl('rect', { x: X(.9), y: yc - th / 2, width: X(1) - X(.9), height: th, fill: c.grid, opacity: .6 }, tr); svgEl('rect', { x: X(1), y: yc - th / 2, width: x1 - X(1), height: th, fill: c.grid, opacity: .3 }, tr);
      const bar = svgEl('rect', Object.assign({ x: x0, y: yc - bh / 2, width: Math.max(3, X(Math.min(a, ax)) - x0), height: bh, rx: soft ? bh / 2 : 2, style: 'transition:filter .15s' }, st ? hollow(it.status, col, c) : { fill: col }), g);   // 판정 보류·데이터 부족 = 속 빈 막대(중립색)
      svgEl('line', { x1: X(1), x2: X(1), y1: yc - th / 2 - 4, y2: yc + th / 2 + 4, stroke: c.ink, 'stroke-width': 2.5, 'stroke-linecap': 'round' }, g);
      if (ci[i]) whisker(g, X(ci[i][0]), X(Math.min(ci[i][1], ax)), yc, th * .6, c.ink, 'h');
      const txt = st ? (it.status === 'lack' ? st : `보류 ${(a * 100).toFixed(0)}%`) : `${met ? '달성' : '미달'} ${(a * 100).toFixed(0)}%`, chipCol = st ? c.mute : col, w = measure(txt, 14, 700) + 22, chip = svgEl('rect', { x: x1 + 18, y: yc - 14, width: w, height: 28, rx: soft ? 14 : 6, fill: chipCol }, g); text(g, txt, { x: x1 + 18 + w / 2, y: yc + 5, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': 700, fill: inkOn(chipCol) });
      svgEl('rect', { x: 0, y: M.t + i * pitch, width: W, height: pitch, fill: 'transparent' }, g);
      const on = e => { bar.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, X(a), yc); tp.show(px, py, it.name, [{ value: fmt.auto(it.actual) + (it.unit || ''), label: '실적' }, { value: fmt.auto(it.target) + (it.unit || ''), label: '목표' }, { value: (a * 100).toFixed(1) + '%', label: it.lower_is_better ? '달성률 (목표 ÷ 실적)' : '달성률' }, ...uncRows(it, x => fmt.auto(x) + (it.unit || ''), '실적 구간')]); };
      g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { bar.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { bar.style.filter = ''; tp.hide(); });
    });
  }

  /* ============================================================
   * 12) 범프 — 시점별 순위 변화. 강조 항목만 색, 나머지는 회색. 점 안에 순위 숫자, 양끝에 이름.
   * spec: { x:[], series:[{name,ranks}], highlight:이름 }
   * ============================================================ */
  function bump(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host), S = spec.series, m = spec.x.length, n = S.length, soft = cfg.soft;
    const M = { l: 110, r: 110, t: 24, b: 36 }, iw = W - M.l - M.r, ih = H - M.t - M.b, X = j => M.l + iw * j / (m - 1), Y = r => M.t + (r - 1) / (n - 1) * ih;
    for (let r = 1; r <= n; r++) svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(r), y2: Y(r), stroke: c.grid }, svg);
    spec.x.forEach((lab, j) => text(svg, lab, { x: X(j), y: H - 10, 'text-anchor': 'middle', 'font-size': 13, fill: c.ink2 }));
    const order = S.slice().sort((a, b) => (a.name === spec.highlight ? 1 : 0) - (b.name === spec.highlight ? 1 : 0));
    order.forEach(s => {
      const hl = s.name === spec.highlight, col = hl ? c.s[0] : c.mute;
      const d = s.ranks.map((r, j) => [X(j), Y(r)]).map((p, j, a) => j === 0 ? `M${p[0]} ${p[1]}` : (soft ? `C${(a[j - 1][0] + p[0]) / 2} ${a[j - 1][1]} ${(a[j - 1][0] + p[0]) / 2} ${p[1]} ${p[0]} ${p[1]}` : `L${p[0]} ${p[1]}`)).join('');
      svgEl('path', { d, fill: 'none', stroke: col, 'stroke-width': hl ? 3.5 : 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, svg);
      text(svg, s.name, { x: M.l - 22, y: Y(s.ranks[0]) + 5, 'text-anchor': 'end', 'font-size': 14, 'font-weight': hl ? 700 : 500, fill: hl ? c.ink : c.ink2 });
      text(svg, s.name, { x: W - M.r + 22, y: Y(s.ranks[m - 1]) + 5, 'font-size': 14, 'font-weight': hl ? 700 : 500, fill: hl ? c.ink : c.ink2 });
      s.ranks.forEach((r, j) => {
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${s.name} ${spec.x[j]} ${r}위`, style: 'outline:none' }, svg);
        svgEl('circle', { cx: X(j), cy: Y(r), r: 12, fill: col, stroke: c.surface, 'stroke-width': 2.5 }, g); text(g, String(r), { x: X(j), y: Y(r) + 4.5, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 700, fill: inkOn(col), 'pointer-events': 'none' });
        svgEl('circle', { cx: X(j), cy: Y(r), r: 18, fill: 'transparent' }, g);
        const on = e => { const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, X(j), Y(r)); tp.show(px, py, `${s.name} · ${spec.x[j]}`, [{ value: r + '위', label: '순위' }, ...(j ? [{ value: (s.ranks[j - 1] - r > 0 ? '▲ ' : s.ranks[j - 1] - r < 0 ? '▼ ' : '– ') + Math.abs(s.ranks[j - 1] - r), label: `${spec.x[j - 1]} 대비` }] : [])]); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => tp.hide()); g.addEventListener('blur', () => tp.hide());
      });
    });
  }

  /* ============================================================
   * 스펙 렌더러 등록부 — 차트 스펙(JSON) 한 개로 어떤 차트든 그린다. 새 차트 유형은 Viz.register(type, (host, chartSpec) => …)로 추가.
   * ============================================================ */
  const geos = {};                                                    // 지도 지오메트리 이름 → 데이터 (예: geos.korea_provinces)
  const o_ = c => c.options || {};
  const RENDERERS = {
    line: (h, c) => line(h, { aria: c.title, x: c.data.x, series: c.data.series, unit: o_(c).unit, unitLabel: o_(c).unitLabel, band: o_(c).band, note: o_(c).note, trend: o_(c).trend, refs: o_(c).refs, missing: o_(c).missing, zoom: o_(c).zoom, maxPoints: o_(c).maxPoints, sync: o_(c).sync }),
    heatmap: (h, c) => heatmap(h, { aria: c.title, rows: c.data.rows, cols: c.data.cols, values: c.data.values, unit: o_(c).unit, digits: o_(c).digits, metric: o_(c).metric, colLabel: o_(c).colLabel }),
    bubbles: (h, c) => bubbles(h, { aria: c.title, rows: c.data.rows, cols: c.data.cols, values: c.data.values, unit: o_(c).unit, digits: o_(c).digits, metric: o_(c).metric }),
    bars: (h, c) => bars(h, { aria: c.title, items: c.data.items, meta: c.data.meta, unit: o_(c).unit, digits: o_(c).digits, highlight: o_(c).highlight, threshold: o_(c).threshold, metric: o_(c).metric, ref: o_(c).ref }),
    funnel: (h, c) => funnel(h, { aria: c.title, stages: c.data.stages, unit: o_(c).unit, lead: o_(c).lead, worst: c.derived && c.derived.worst_index }),
    donut: (h, c) => donut(h, { aria: c.title, items: c.data.items, unit: o_(c).unit, center: o_(c).center }),
    treemap: (h, c) => treemap(h, { aria: c.title, groups: c.data.groups, unit: o_(c).unit }),
    tree: (h, c) => tree(h, { aria: c.title, tree: JSON.parse(JSON.stringify(c.data.tree)) }),
    waterfall: (h, c) => waterfall(h, { aria: c.title, steps: c.data.steps, unit: o_(c).unit }),
    wing: (h, c) => wing(h, { aria: c.title, rows: c.data.rows, left: c.data.left, right: c.data.right, unit: o_(c).unit, digits: o_(c).digits, highlight: c.derived && c.derived.max_gap_index }),
    quadrant: (h, c) => quadrant(h, { aria: c.title, points: c.data.points, xRef: c.derived.x_ref, yRef: c.derived.y_ref, xRefLabel: c.derived.x_ref_label, yRefLabel: c.derived.y_ref_label, quadrants: o_(c).quadrants, xLabel: o_(c).x_label, yLabel: o_(c).y_label, sizeLabel: o_(c).size_label, xUnit: o_(c).x_unit, yUnit: o_(c).y_unit }),
    bullet: (h, c) => bullet(h, { aria: c.title, items: c.data.items }),
    bump: (h, c) => bump(h, { aria: c.title, x: c.data.x, series: c.data.series, highlight: o_(c).highlight }),
    map: (h, c) => choropleth(h, { aria: c.title, geo: geos[c.geo], values: c.data.values, unit: o_(c).unit, metric: o_(c).metric, labelShift: o_(c).labelShift })
  };
  function render(host, c) {
    const r = RENDERERS[c.type];
    if (!r) throw new Error(`지원하지 않는 차트 type '${c.type}' (등록된 type: ${Object.keys(RENDERERS).join(', ')} — Viz.register로 추가)`);
    if (c.type === 'map' && !geos[c.geo]) throw new Error(`지도 지오메트리 '${c.geo}'가 등록되지 않았습니다 (Viz.geos.${c.geo} = …)`);
    r(host, c);
  }
  const register = (type, fn) => { RENDERERS[type] = fn; };

  root.Viz = { render, register, geos, renderers: RENDERERS, cfg, monoPath, line, bars, donut, treemap, heatmap, bubbles, funnel, tree, choropleth, table, fmt, niceTicks, squarify, inkOn, seqColor, seqRamp, measure };
})(window);
