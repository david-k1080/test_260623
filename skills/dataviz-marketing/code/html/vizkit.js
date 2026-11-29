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
    pct: (v, d = 1) => v.toFixed(d) + '%',
    signed: (v, d = 0) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d),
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
  const cfg = { soft: false };                      // 기본 = 크리스프(각진 규격). soft: 곡선·알약·둥근 캡·글로우 (선택)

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
  /* 큰 값 + 작은 단위(억, %, x) — 숫자가 주인공이 되도록 단위는 78% 크기·보통 굵기 */
  function valUnit(parent, x, y, val, unit, o) {
    const t = svgEl('text', Object.assign({ x, y, 'font-size': o.size, 'font-weight': 700, fill: o.fill, style: 'font-variant-numeric:tabular-nums' }, o.attrs || {}), parent);
    t.appendChild(document.createTextNode(val));
    if (unit) { const u = svgEl('tspan', { 'font-size': Math.round(o.size * .78), 'font-weight': 500, fill: o.unitFill || o.fill, dx: 1.5 }, t); u.textContent = unit; }
    return t;
  }

  /* ============================================================
   * 1) 시계열 라인 — 강조형(올해=강조색, 전년=회색) + 캠페인 구간 + 호버 십자선
   * spec: { x:[], series:[{name,values,color?,muted?}], unit:'억', band:{from,to,label}, note:{i,series,text}, animate }
   * ============================================================ */
  function line(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host);
    const M = { l: 48, r: 132, t: 40, b: 36 }, iw = W - M.l - M.r, ih = H - M.t - M.b;
    const n = spec.x.length, all = spec.series.flatMap(s => s.values);
    const ticks = niceTicks(Math.min(...all) * .8, Math.max(...all) * 1.05, 4), y0 = ticks[0], y1 = ticks[ticks.length - 1];
    const X = i => M.l + (n === 1 ? iw / 2 : iw * i / (n - 1)), Y = v => M.t + ih - (v - y0) / (y1 - y0) * ih;
    const col = (s, k) => s.muted ? c.mute : (s.color || c.s[k]);

    // 범례(≥2 시리즈는 항상) — 라인 키
    let lx = M.l;
    spec.series.forEach((s, k) => {
      svgEl('line', { x1: lx, x2: lx + 18, y1: 12, y2: 12, stroke: col(s, k), 'stroke-width': 2, 'stroke-linecap': 'round' }, svg);
      const t = text(svg, s.name, { x: lx + 24, y: 16, 'font-size': 13, fill: c.ink2 }); lx += 24 + measure(s.name, 13) + 22;
    });
    text(svg, spec.unitLabel || '', { x: M.l, y: M.t - 8, 'font-size': 12, fill: c.ink2 });

    // 캠페인 구간 (배경 워시)
    if (spec.band) {
      const step = iw / (n - 1), bx = X(spec.band.from) - step / 2, bw = X(spec.band.to) - X(spec.band.from) + step;
      svgEl('rect', { x: bx, y: M.t, width: bw, height: ih, fill: c.ink, opacity: .045, rx: cfg.soft ? 14 : 4 }, svg);
      text(svg, spec.band.label, { x: bx + 10, y: M.t + 18, 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
    }
    // 그리드 + Y축 (헤어라인, 실선)
    ticks.forEach(v => {
      svgEl('line', { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: v === y0 ? c.axis : c.grid, 'stroke-width': 1 }, svg);
      text(svg, fmt.n(v), { x: M.l - 10, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 12, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
    });
    spec.x.forEach((lab, i) => text(svg, lab, { x: X(i), y: H - 12, 'text-anchor': 'middle', 'font-size': 12, fill: c.ink2 }));

    // 시리즈: 약한 것 먼저, 강조 시리즈를 위에
    const order = spec.series.map((s, k) => k).sort((a, b) => (spec.series[a].muted ? 0 : 1) - (spec.series[b].muted ? 0 : 1));
    const defs = svgEl('defs', null, svg);
    order.forEach(k => {
      const s = spec.series[k], cc = col(s, k), pts = s.values.map((v, i) => [X(i), Y(v)]);
      const d = cfg.soft ? monoPath(pts) : pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
      if (!s.muted) {                                      // 면 워시: 12% → 0 그라데이션
        const gid = 'g' + Math.random().toString(36).slice(2, 7);
        const g = svgEl('linearGradient', { id: gid, x1: 0, x2: 0, y1: 0, y2: 1 }, defs);
        svgEl('stop', { offset: '0%', 'stop-color': cc, 'stop-opacity': .14 }, g); svgEl('stop', { offset: '100%', 'stop-color': cc, 'stop-opacity': 0 }, g);
        svgEl('path', { d: d + `L${X(n - 1)} ${Y(y0)}L${X(0)} ${Y(y0)}Z`, fill: `url(#${gid})` }, svg);
      }
      const p = svgEl('path', { d, fill: 'none', stroke: cc, 'stroke-width': s.muted ? 1.75 : 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, svg);
      if (spec.animate !== false && !reduced()) {
        const L = p.getTotalLength(); p.style.strokeDasharray = L; p.style.strokeDashoffset = L;
        p.getBoundingClientRect(); p.style.transition = 'stroke-dashoffset .9s cubic-bezier(.22,.8,.3,1)'; p.style.strokeDashoffset = 0;
      }
      // 끝점 + 직접 라벨 (이름은 잉크색, 색은 마크가 전달)
      const [ex, ey] = pts[pts.length - 1];
      if (!s.muted && cfg.soft) svgEl('circle', { cx: ex, cy: ey, r: 12, fill: cc, class: 'pulse', opacity: .22 }, svg);   // 부드러운 후광(천천히 숨쉬듯)
      svgEl('circle', { cx: ex, cy: ey, r: 5.5, fill: cc, stroke: c.surface, 'stroke-width': 2.5 }, svg);
      s._ey = ey; s._k = k;
    });
    const ends = spec.series.map(s => s._ey).sort((a, b) => a - b), crowded = ends.some((v, i) => i && v - ends[i - 1] < 30);
    if (!crowded) spec.series.forEach(s => {
      const last = s.values[n - 1];
      valUnit(svg, W - M.r + 16, s._ey + 6, fmt.n(last), spec.unit || '', { size: 18, fill: s.muted ? c.ink2 : c.ink, unitFill: c.ink2 });
    });
    // 주석(콜아웃): 점선 아님 — 헤어라인 리더
    if (spec.note) {
      const s = spec.series[spec.note.series], i = spec.note.i, px = X(i), py = Y(s.values[i]);
      svgEl('line', { x1: px, x2: px, y1: py - 8, y2: M.t + 6, stroke: c.axis, 'stroke-width': 1 }, svg);
      const w = measure(spec.note.text, 13, 700) + 20;
      svgEl('rect', { x: px - w / 2, y: M.t - 22, width: w, height: 26, rx: 13, fill: c.ink }, svg);
      text(svg, spec.note.text, { x: px, y: M.t - 4.5, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 700, fill: c.surface });
    }
    // 호버 레이어: 십자선이 X를 찾는다
    const cross = svgEl('line', { y1: M.t, y2: M.t + ih, stroke: c.ink2, 'stroke-width': 1, opacity: 0 }, svg);
    const dots = spec.series.map((s, k) => svgEl('circle', { r: 5, fill: col(s, k), stroke: c.surface, 'stroke-width': 2, opacity: 0 }, svg));
    const hit = svgEl('rect', { x: M.l, y: M.t - 8, width: iw, height: ih + 8, fill: 'transparent', tabindex: 0, 'aria-label': '차트 값 탐색: 좌우 방향키' }, svg);
    let cur = -1;
    const show = (i, e) => {
      cur = Math.max(0, Math.min(n - 1, i));
      cross.setAttribute('x1', X(cur)); cross.setAttribute('x2', X(cur)); cross.setAttribute('opacity', .5);
      const rows = spec.series.map((s, k) => { dots[k].setAttribute('cx', X(cur)); dots[k].setAttribute('cy', Y(s.values[cur])); dots[k].setAttribute('opacity', 1); return { color: col(s, k), value: fmt.n(s.values[cur]) + (spec.unit || ''), label: s.name }; });
      if (spec.series.length === 2) { const a = spec.series[0].values[cur], b = spec.series[1].values[cur]; rows.push({ value: fmt.signed((a / b - 1) * 100, 1) + '%', label: `${spec.series[1].name} 대비` }); }
      const [px, py] = e ? [e.clientX, e.clientY] : clientXY(null, svg, X(cur), M.t + ih / 2);
      tp.show(px, py, spec.x[cur], rows);
    };
    hit.addEventListener('pointermove', e => { const r = svg.getBoundingClientRect(), s = r.width / W; show(Math.round(((e.clientX - r.left) / s - M.l) / iw * (n - 1)), e); });
    hit.addEventListener('pointerleave', () => { tp.hide(); cross.setAttribute('opacity', 0); dots.forEach(d => d.setAttribute('opacity', 0)); });
    hit.addEventListener('keydown', e => { if (e.key === 'ArrowRight') show(cur + 1); else if (e.key === 'ArrowLeft') show(cur < 0 ? 0 : cur - 1); else return; e.preventDefault(); });
    hit.addEventListener('blur', () => hit.dispatchEvent(new Event('pointerleave')));
  }

  /* ============================================================
   * 2) 효율 비교 랭킹 바 — 강조형(1위만 강조색) + 평균 기준선 + 막대 끝 값
   * spec: { items:[[name,value]], unit:'x', digits:1, highlight:n(상위 n개), ref:{value,label} }
   * ============================================================ */
  const barH = (x, y, w, h, r) => { r = Math.min(r, w, h / 2); return `M${x} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h - r}Q${x + w} ${y + h} ${x + w - r} ${y + h}H${x}Z`; };
  function bars(host, spec) {
    const { svg, W, H, c } = frame(host, spec), tp = tip(host);
    const items = spec.items.slice().sort((a, b) => b[1] - a[1]), d = spec.digits ?? 1, unit = spec.unit || '';
    const lw = Math.max(...items.map(i => measure(i[0], 14))) + 14, M = { l: lw, r: 70, t: 34, b: 8 };
    const pitch = (H - M.t - M.b) / items.length, th = Math.min(22, pitch * .6), max = Math.max(...items.map(i => i[1]), spec.ref ? spec.ref.value : 0) * 1.0;
    const iw = W - M.l - M.r, sx = v => v / max * iw, hi = spec.highlight ?? 1;
    svgEl('line', { x1: M.l, x2: M.l, y1: M.t - 6, y2: H - M.b, stroke: c.axis, 'stroke-width': 1 }, svg);
    if (spec.ref) {
      const rx = M.l + sx(spec.ref.value);
      svgEl('line', { x1: rx, x2: rx, y1: M.t - 6, y2: H - M.b, stroke: c.ink2, 'stroke-width': 1 }, svg);
      text(svg, spec.ref.label, { x: rx, y: M.t - 14, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 600, fill: c.ink2 });
    }
    items.forEach(([name, v], i) => {
      const y = M.t + i * pitch + (pitch - th) / 2, w = Math.max(2, sx(v)), top = i < hi;
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${name} ${v.toFixed(d)}${unit}`, style: 'outline:none;cursor:default' }, svg);
      text(g, name, { x: M.l - 12, y: y + th / 2 + 5, 'text-anchor': 'end', 'font-size': 14, 'font-weight': top ? 700 : 500, fill: top ? c.ink : c.ink2 });
      if (cfg.soft) svgEl('rect', { x: M.l, y, width: iw, height: th, rx: th / 2, fill: c.grid, opacity: .55 }, g);       // 은은한 트랙
      const bar = svgEl('path', { d: barH(M.l, y, w, th, cfg.soft ? th / 2 : 5), fill: top ? c.s[0] : c.mute }, g);
      if (!reduced() && spec.animate !== false) { bar.style.transformOrigin = `${M.l}px ${y}px`; bar.style.transform = 'scaleX(0)'; bar.getBoundingClientRect(); bar.style.transition = `transform .7s cubic-bezier(.22,.8,.3,1) ${i * 45}ms`; bar.style.transform = 'scaleX(1)'; }
      valUnit(g, M.l + w + 12, y + th / 2 + 6, v.toFixed(d), unit, { size: 16, fill: top ? c.ink : c.ink2, unitFill: c.ink2 });
      svgEl('rect', { x: 0, y: M.t + i * pitch, width: W, height: pitch, fill: 'transparent' }, g);   // 히트 영역 = 행 전체
      const on = e => { bar.style.filter = 'brightness(1.08)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, M.l + w, y); tp.show(px, py, name, [{ value: v.toFixed(d) + unit, label: spec.metric || '' }, ...(spec.ref ? [{ value: fmt.signed((v / spec.ref.value - 1) * 100, 0) + '%', label: '평균 대비' }] : [])]); };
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
      const el = svgEl('path', { d: arc(a2, b2), fill: 'none', stroke: c.s[k], 'stroke-width': sw, 'stroke-linecap': cfg.soft ? 'round' : 'butt', tabindex: 0, 'aria-label': `${name} ${v}${spec.unit || ''} ${(v / total * 100).toFixed(0)}%`, style: 'outline:none;transition:opacity .15s,stroke-width .15s' }, svg);
      slices.push({ el });
      const y = list.y + k * 52, row = svgEl('g', { style: 'transition:opacity .15s' }, svg); lis.push(row);
      svgEl('rect', { x: list.x, y: y - 12, width: 14, height: 14, rx: cfg.soft ? 7 : 3, fill: c.s[k] }, row);
      text(row, name, { x: list.x + 24, y: y, 'font-size': 15, fill: c.ink });
      valUnit(row, list.x + 300, y, String(v), spec.unit || '', { size: 16, fill: c.ink, unitFill: c.ink2, attrs: { 'text-anchor': 'end' } });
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
        const rc = svgEl('rect', { x, y, width: w, height: h, rx: cfg.soft ? 14 : 4, fill: color, style: 'transition:filter .15s' }, g);
        const t1 = measure(K.n, 14, 700), t2 = measure(K.v + unit, 13, 500);
        if (w >= Math.max(t1, t2) + 20 && h >= 46) { text(g, K.n, { x: x + 12, y: y + 24, 'font-size': 14, 'font-weight': 700, fill: fg }); text(g, K.v + unit, { x: x + 12, y: y + 43, 'font-size': 13, fill: fg, opacity: .9, style: 'font-variant-numeric:tabular-nums' }); }
        else if (w >= t1 + 16 && h >= 26) text(g, K.n, { x: x + 10, y: y + 19, 'font-size': 13, 'font-weight': 700, fill: fg });       // 이름만
        const on = e => { rc.style.filter = 'brightness(1.1)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, x + w / 2, y); tp.show(px, py, `${G.g.name} › ${K.n}`, [{ value: K.v + unit, label: `그룹 내 ${(K.v / G.v * 100).toFixed(0)}% · 전체 ${(K.v / grand * 100).toFixed(0)}%` }]); };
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
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${n} ${cn} ${val.toFixed(d)}${unit}`, style: 'outline:none' }, svg);
        const rc = svgEl('rect', { x, y, width: w, height: h, rx: cfg.soft ? 16 : 5, fill, style: 'transition:filter .15s' }, g);
        if (i === best[0] && j === best[1]) svgEl('rect', { x: x + 2, y: y + 2, width: w - 4, height: h - 4, rx: cfg.soft ? 14 : 4, fill: 'none', stroke: inkOn(fill), 'stroke-width': 2 }, g);
        text(g, val.toFixed(d) + unit, { x: x + w / 2, y: y + h / 2 + 6, 'text-anchor': 'middle', 'font-size': 18, 'font-weight': 700, fill: inkOn(fill), style: 'font-variant-numeric:tabular-nums' });
        const on = e => { rc.style.filter = 'brightness(1.08)'; const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, x + w / 2, y); tp.show(px, py, `${n} × ${cn}`, [{ value: val.toFixed(d) + unit, label: spec.metric || '' }, { value: fmt.signed(val - all, d) + 'p', label: '전체 평균 대비' }]); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', () => { rc.style.filter = ''; tp.hide(); }); g.addEventListener('blur', () => { rc.style.filter = ''; tp.hide(); });
      });
      text(svg, rowAvg[i].toFixed(d) + unit, { x: M.l + C * cw + gapT + TOT / 2, y: M.t + i * ch + ch / 2 + 5, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 600, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' });
    });
    const ty = M.t + R * ch + gapT;
    svgEl('line', { x1: M.l, x2: W - M.r, y1: ty - gapT / 2, y2: ty - gapT / 2, stroke: c.grid }, svg);
    text(svg, '평균', { x: M.l - 14, y: ty + 12, 'text-anchor': 'end', 'font-size': 13, 'font-weight': 600, fill: c.ink2 });
    colAvg.forEach((a, j) => text(svg, a.toFixed(d) + unit, { x: M.l + j * cw + cw / 2, y: ty + 12, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 600, fill: c.ink2, style: 'font-variant-numeric:tabular-nums' }));
    text(svg, all.toFixed(d) + unit, { x: M.l + C * cw + gapT + TOT / 2, y: ty + 12, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: c.ink, style: 'font-variant-numeric:tabular-nums' });
    // 스케일 범례 (연속 램프 → 반드시 스케일 표기)
    const lx = M.l, ly = H - 14, lw = 160, gid = 'hm' + Math.random().toString(36).slice(2, 6), defs = svgEl('defs', null, svg), lg = svgEl('linearGradient', { id: gid }, defs);
    for (let s = 0; s <= 10; s++) svgEl('stop', { offset: s * 10 + '%', 'stop-color': seqColor(ramp, s / 10) }, lg);
    text(svg, mn.toFixed(d) + unit, { x: lx, y: ly - 1, 'font-size': 12, fill: c.ink2 });
    svgEl('rect', { x: lx + 40, y: ly - 11, width: lw, height: 8, rx: 4, fill: `url(#${gid})` }, svg);
    text(svg, mx.toFixed(d) + unit, { x: lx + 40 + lw + 8, y: ly - 1, 'font-size': 12, fill: c.ink2 });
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
        const g = svgEl('g', { tabindex: 0, 'aria-label': `${n} ${cn} ${val.toFixed(d)}${unit}`, style: 'outline:none' }, svg);
        const tile = svgEl('rect', { x, y, width: w, height: h, rx: 22, fill: c.grid, opacity: .45, style: 'transition:opacity .15s' }, g);
        svgEl('circle', { cx, cy, r: r + 5, fill, opacity: .18 }, g);                                   // 후광
        const dot = svgEl('circle', { cx, cy, r, fill, stroke: seqColor(ramp, Math.min(1, (val - mn) / (mx - mn) + .28)), 'stroke-width': 1.5 }, g);   // 옅은 값도 윤곽이 보이도록 한 단계 진한 링
        if (i === best[0] && j === best[1]) svgEl('circle', { cx, cy, r: r + 9, fill: 'none', stroke: c.ink, 'stroke-width': 1.5 }, g);
        const txt = val.toFixed(d) + unit, tw = measure(txt, 15, 700);
        if (2 * r >= tw + 12) text(g, txt, { x: cx, y: cy + 5.5, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: inkOn(fill), 'pointer-events': 'none', style: 'font-variant-numeric:tabular-nums' });
        else text(g, txt, { x: cx + r + 12, y: cy + 5.5, 'font-size': 14, 'font-weight': 700, fill: c.ink, 'pointer-events': 'none', style: 'font-variant-numeric:tabular-nums' });   // 작은 원: 값은 오른쪽 바깥
        const on = e => { tile.setAttribute('opacity', .8); const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, cx, y); tp.show(px, py, `${n} × ${cn}`, [{ value: txt, label: spec.metric || '' }, { value: fmt.signed(val - all, d) + 'p', label: '전체 평균 대비' }]); };
        const off = () => { tile.setAttribute('opacity', .45); tp.hide(); };
        g.addEventListener('pointermove', on); g.addEventListener('focus', () => on()); g.addEventListener('pointerleave', off); g.addEventListener('blur', off);
      });
    });
    // 크기 범례: 원 면적 = 값
    const ly = H - 14; let lx = M.l; text(svg, '원 면적 = ' + (spec.metric || '값'), { x: lx, y: ly + 4, 'font-size': 12, fill: c.ink2 }); lx += 110;
    [mn, (mn + mx) / 2, mx].forEach(val => { const r = Math.max(5, 13 * Math.sqrt(val / mx)); svgEl('circle', { cx: lx + r, cy: ly, r, fill: seqColor(ramp, (val - mn) / (mx - mn)), stroke: c.surface, 'stroke-width': 1.5 }, svg); text(svg, val.toFixed(d) + unit, { x: lx + 2 * r + 7, y: ly + 4, 'font-size': 12, fill: c.ink2 }); lx += 2 * r + 7 + measure(val.toFixed(d) + unit, 12) + 22; });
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
      const bar = svgEl('rect', { x, y: yT(i), width: w, height: th, rx: soft ? th / 2 : 4, fill: col(i), style: 'transition:filter .15s' }, g);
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
      const g = svgEl('g', { tabindex: 0, 'aria-label': `${f.full} ${v}${unit}`, style: 'outline:none' }, mapG);
      const p = svgEl('path', { d, fill, stroke: c.surface, 'stroke-width': 1.5, 'stroke-linejoin': 'round', style: 'transition:filter .15s' }, g);
      shapes[f.name] = { g, p, best, fill };
      const on = e => { p.style.filter = 'brightness(1.1) drop-shadow(0 1px 2px rgba(0,0,0,.35))'; g.parentNode.appendChild(g); rowHi(f.name, true); const [px, py] = e && e.clientX ? [e.clientX, e.clientY] : clientXY(null, svg, (best.x0 + best.x1) / 2, best.y0); tp.show(px, py, f.full, [{ value: v + unit, label: spec.metric || '' }, { value: `${sorted.findIndex(s => s[0] === f.name) + 1}위 / ${sorted.length}`, label: '순위' }]); };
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
      text(g, v + unit, { x: bx + bw + 8, y: y + 11, 'font-size': 13, 'font-weight': 700, fill: i < 3 ? c.ink : c.ink2, style: 'font-variant-numeric:tabular-nums' });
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
   * 스펙 렌더러 등록부 — 차트 스펙(JSON) 한 개로 어떤 차트든 그린다. 새 차트 유형은 Viz.register(type, (host, chartSpec) => …)로 추가.
   * ============================================================ */
  const geos = {};                                                    // 지도 지오메트리 이름 → 데이터 (예: geos.korea_provinces)
  const o_ = c => c.options || {};
  const RENDERERS = {
    line: (h, c) => line(h, { aria: c.title, x: c.data.x, series: c.data.series, unit: o_(c).unit, unitLabel: o_(c).unitLabel, band: o_(c).band, note: o_(c).note }),
    heatmap: (h, c) => heatmap(h, { aria: c.title, rows: c.data.rows, cols: c.data.cols, values: c.data.values, unit: o_(c).unit, digits: o_(c).digits, metric: o_(c).metric, colLabel: o_(c).colLabel }),
    bubbles: (h, c) => bubbles(h, { aria: c.title, rows: c.data.rows, cols: c.data.cols, values: c.data.values, unit: o_(c).unit, digits: o_(c).digits, metric: o_(c).metric }),
    bars: (h, c) => bars(h, { aria: c.title, items: c.data.items, unit: o_(c).unit, digits: o_(c).digits, highlight: o_(c).highlight, metric: o_(c).metric, ref: o_(c).ref }),
    funnel: (h, c) => funnel(h, { aria: c.title, stages: c.data.stages, unit: o_(c).unit, lead: o_(c).lead, worst: c.derived && c.derived.worst_index }),
    donut: (h, c) => donut(h, { aria: c.title, items: c.data.items, unit: o_(c).unit, center: o_(c).center }),
    treemap: (h, c) => treemap(h, { aria: c.title, groups: c.data.groups, unit: o_(c).unit }),
    tree: (h, c) => tree(h, { aria: c.title, tree: JSON.parse(JSON.stringify(c.data.tree)) }),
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
