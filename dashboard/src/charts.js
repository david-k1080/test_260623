/* 의존성 없는 SVG 차트 모음. 모든 함수는 HTML 문자열을 돌려준다.
   마우스 오버 툴팁은 data-tip 속성을 app.js 가 위임 처리한다. */
(function (g) {
  'use strict';
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const tip = (...l) => 'data-tip="' + esc(l.filter(x => x !== null && x !== undefined && x !== '').join('\n')) + '"';
  const nice = v => {            // 4등분했을 때 눈금이 깔끔한 최댓값
    if (!(v > 0)) return 1;
    const e = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 1.2, 1.6, 2, 2.4, 2.8, 3.2, 4, 4.8, 6, 8, 10]) if (v <= m * e + 1e-9) return m * e;
    return 10 * e;
  };
  const open = (w, h, label, wide, cls) => `<div class="cw"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label || '차트')}" class="chart${wide ? ' wide' : ''}${w > 800 ? ' xwide' : ''}${cls ? ' ' + cls : ''}">`;
  const close = '</svg></div>';
  const gridY = (l, r, t, ph, fmt, ymin, ymax) => {
    let s = '';
    for (let i = 0; i <= 4; i++) {
      const v = ymin + (ymax - ymin) * i / 4, y = t + ph - ph * i / 4;
      s += `<line x1="${l}" x2="${r}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" class="${i ? 'grid' : 'axis'}"/>`;
      s += `<text x="${l - 7}" y="${(y + 4).toFixed(1)}" class="ax" text-anchor="end">${fmt(v)}</text>`;
    }
    return s;
  };
  const legend = list => list.length > 1 ? '<div class="legend">' + list.map(s => `<span><i style="background:var(${s.c})"></i>${esc(s.name)}</span>`).join('') + '</div>' : '';

  /* 세로 막대 */
  function bars(o) {
    const w = o.w || 640, h = o.h || 240, l = 48, r = 10, t = 20, b = 28;
    const data = o.data, fmt = o.fmt || (v => v);
    const ymax = o.ymax || nice(Math.max(...data.map(d => d.v), 0) * 1.1);
    const pw = w - l - r, ph = h - t - b, band = pw / Math.max(data.length, 1);
    const every = o.every || Math.max(1, Math.ceil(data.length / Math.floor(pw / 46)));
    let s = open(w, h, o.label, w > 420) + gridY(l, w - r, t, ph, fmt, 0, ymax);
    data.forEach((d, i) => {
      const bw = Math.min(o.bw || 34, band * 0.62), x = l + band * i + (band - bw) / 2;
      const bh = Math.max(0, ph * d.v / ymax), y = t + ph - bh, rr = Math.min(4, bh);
      if (bh > 0) s += `<path d="M${x.toFixed(1)},${(y + bh).toFixed(1)}V${(y + rr).toFixed(1)}Q${x.toFixed(1)},${y.toFixed(1)} ${(x + rr).toFixed(1)},${y.toFixed(1)}H${(x + bw - rr).toFixed(1)}Q${(x + bw).toFixed(1)},${y.toFixed(1)} ${(x + bw).toFixed(1)},${(y + rr).toFixed(1)}V${(y + bh).toFixed(1)}Z" class="bar ${d.cls || ''}"/>`;
      const lab = o.xl ? o.xl(d, i) : (i % every === 0 ? d.label : null);
      if (lab) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${h - 9}" class="ax" text-anchor="middle">${esc(lab)}</text>`;
      if (o.labelAt && o.labelAt(i, d)) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${(y - 5).toFixed(1)}" class="val" text-anchor="middle">${fmt(d.v)}</text>`;
      s += `<rect x="${(l + band * i).toFixed(1)}" y="${t}" width="${band.toFixed(1)}" height="${ph}" class="hit" ${tip(d.label, d.tip || fmt(d.v))}${o.attr ? ' ' + o.attr(d, i) : ''}/>`;
    });
    return s + close;
  }

  /* 누적 세로 막대(2px 간격) */
  function stack(o) {
    const w = o.w || 640, h = o.h || 240, l = 48, r = 10, t = 14, b = 28, fmt = o.fmt || (v => v);
    const tot = o.cats.map((_, i) => o.series.reduce((a, s) => a + (s.vals[i] || 0), 0));
    const ymax = o.ymax || nice(Math.max(...tot, 0) * 1.08);
    const pw = w - l - r, ph = h - t - b, band = pw / o.cats.length, every = Math.max(1, Math.ceil(o.cats.length / Math.floor(pw / 46)));
    let s = open(w, h, o.label, w > 420) + gridY(l, w - r, t, ph, fmt, 0, ymax);
    o.cats.forEach((c, i) => {
      const bw = Math.min(o.bw || 34, band * 0.62), x = l + band * i + (band - bw) / 2;
      let y0 = t + ph;
      o.series.forEach(se => {
        const v = se.vals[i] || 0, bh = ph * v / ymax;
        if (bh > 0) { s += `<rect x="${x.toFixed(1)}" y="${(y0 - bh).toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="3" class="bar ${se.cls}" style="stroke:var(--surface);stroke-width:2"/>`; }
        y0 -= bh;
      });
      const xlab = o.xl ? o.xl(c, i) : (i % every === 0 ? c : null);
      if (xlab) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${h - 9}" class="ax" text-anchor="middle">${esc(xlab)}</text>`;
      s += `<rect x="${(l + band * i).toFixed(1)}" y="${t}" width="${band.toFixed(1)}" height="${ph}" class="hit" ${tip(c, ...o.series.map(se => `${se.name}: ${fmt(se.vals[i] || 0)}`))}/>`;
    });
    return '<div class="legend">' + o.series.map(se => `<span><i class="bar ${se.cls}" style="background:var(--${se.cls === 'alt' ? 's2' : se.cls === 'c3' ? 's3' : 's1'})"></i>${esc(se.name)}</span>`).join('') + '</div>' + s + close;
  }

  /* 선 차트(범주형 x) */
  function lines(o) {
    const w = o.w || 640, h = o.h || 260, l = 48, r = o.rm === undefined ? 100 : o.rm, t = 14, b = 28, fmt = o.fmt || (v => v);
    const all = o.series.flatMap(s => s.v.filter(v => v !== null && v !== undefined));
    const ymin = o.ymin === undefined ? 0 : o.ymin, ymax = o.ymax || nice(Math.max(...all, 0) * 1.08);
    const pw = w - l - r, ph = h - t - b, n = o.xs.length, X = i => l + (n > 1 ? pw * i / (n - 1) : pw / 2), Y = v => t + ph - ph * (v - ymin) / (ymax - ymin);
    const every = o.every || Math.max(1, Math.ceil(n / Math.floor(pw / 48)));
    let s = open(w, h, o.label, w > 420) + gridY(l, w - r, t, ph, fmt, ymin, ymax);
    o.xs.forEach((x, i) => { if (i % every === 0 || i === n - 1 && n < 8) s += `<text x="${X(i).toFixed(1)}" y="${h - 9}" class="ax" text-anchor="middle">${esc(x)}</text>`; });
    const ends = [];
    o.series.forEach(se => {
      const pts = se.v.map((v, i) => v === null || v === undefined ? null : [X(i), Y(v)]).filter(Boolean);
      if (!pts.length) return;
      if (o.area && o.series.length === 1) s += `<polygon points="${pts.map(p => p.map(z => z.toFixed(1)).join(',')).join(' ')} ${pts[pts.length - 1][0].toFixed(1)},${t + ph} ${pts[0][0].toFixed(1)},${t + ph}" class="area" style="fill:var(${se.c})"/>`;
      s += `<polyline points="${pts.map(p => p.map(z => z.toFixed(1)).join(',')).join(' ')}" class="ln" style="stroke:var(${se.c})"/>`;
      if (n <= 16) pts.forEach(p => { s += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="4" class="mk" style="fill:var(${se.c})"/>`; });
      else { const p = pts[pts.length - 1]; s += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="4" class="mk" style="fill:var(${se.c})"/>`; }
      ends.push([pts[pts.length - 1][1], se]);
    });
    if (o.endLabels !== false && r > 40) {
      ends.sort((a, c) => a[0] - c[0]);
      for (let j = 1; j < ends.length; j++) ends[j][0] = Math.max(ends[j][0], ends[j - 1][0] + 15);
      ends.forEach(([y, se]) => { s += `<circle cx="${w - r + 12}" cy="${y.toFixed(1)}" r="4" style="fill:var(${se.c})"/><text x="${w - r + 22}" y="${(y + 4).toFixed(1)}" class="lab">${esc(se.short || se.name)}</text>`; });
    }
    o.xs.forEach((x, i) => {
      const lines_ = [x, ...o.series.filter(se => se.v[i] !== null && se.v[i] !== undefined).map(se => `${se.name}: ${(se.fmt || fmt)(se.v[i])}`), o.extra ? o.extra(i) : ''];
      s += `<rect x="${(X(i) - pw / n / 2).toFixed(1)}" y="${t}" width="${(pw / n).toFixed(1)}" height="${ph}" class="hit" ${tip(...lines_)}/>`;
    });
    return legend(o.series) + s + close;
  }

  /* 시간 축 차트: 점·선 */
  function time(o) {
    const w = o.w || 640, h = o.h || 260, l = 52, r = 14, t = 14, b = 28, fmt = o.fmt || (v => v);
    const pts = o.series.flatMap(s => s.pts);
    const t0 = o.t0 || Math.min(...pts.map(p => p.t)), t1 = o.t1 || Math.max(...pts.map(p => p.t));
    const ymin = o.ymin || 0, ymax = o.ymax || nice(Math.max(...pts.map(p => p.y), 0) * 1.08);
    const pw = w - l - r, ph = h - t - b, X = v => l + pw * (v - t0) / Math.max(1, t1 - t0), Y = v => t + ph - ph * (Math.min(v, ymax) - ymin) / (ymax - ymin);
    let s = open(w, h, o.label, w > 420) + gridY(l, w - r, t, ph, fmt, ymin, ymax);
    const y0 = new Date(t0).getFullYear(), y1 = new Date(t1).getFullYear();
    const span = y1 - y0;
    for (let y = y0; y <= y1 + 1; y++) {
      const x = X(new Date(y, 0, 1).getTime());
      if (x >= l - 1 && x <= w - r + 1) {
        s += `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${t}" y2="${t + ph}" class="grid"/>`;
        if (span <= 8 || y % 2 === 0) s += `<text x="${x.toFixed(1)}" y="${h - 9}" class="ax" text-anchor="middle">${y}</text>`;
      }
    }
    o.series.forEach(se => {
      const sp = se.pts.slice().sort((a, c) => a.t - c.t);
      if (se.line && sp.length > 1) {
        let d = '';
        sp.forEach((p, i) => { d += (i ? (se.step ? `H${X(p.t).toFixed(1)}V${Y(p.y).toFixed(1)}` : `L${X(p.t).toFixed(1)},${Y(p.y).toFixed(1)}`) : `M${X(p.t).toFixed(1)},${Y(p.y).toFixed(1)}`); });
        s += `<path d="${d}" class="ln" style="stroke:var(${se.c})"/>`;
      }
      if (se.dots !== false) sp.forEach(p => { s += `<circle cx="${X(p.t).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${se.r || 4}" class="cell mk" style="fill:var(${p.alt ? p.alt : se.c})" ${tip(...(p.tip || []))}/>`; });
    });
    return (o.legend ? '<div class="legend">' + o.legend.map(s => `<span><i style="background:var(${s.c})"></i>${esc(s.name)}</span>`).join('') + '</div>' : legend(o.series)) + s + close;
  }

  /* 요일 × 시간대 히트맵 */
  function heat(o) {
    const cw = o.cw || 108, ch = 34, l = 34, t = 26, rows = o.rows, cols = o.cols, v = o.v;
    const mx = Math.max(...v.flat().map(x => x || 0), 1), w = l + cw * cols.length, h = t + ch * rows.length + 4;
    let s = open(w, h, o.label, true, 'heat');
    cols.forEach((c, j) => { s += `<text x="${l + cw * j + cw / 2}" y="16" class="ax" text-anchor="middle">${esc(c)}</text>`; });
    rows.forEach((rl, i) => {
      s += `<text x="${l - 8}" y="${t + ch * i + ch / 2 + 4}" class="ax" text-anchor="end">${esc(rl)}</text>`;
      cols.forEach((c, j) => {
        const x = v[i][j], lvl = !x ? 0 : Math.min(5, 1 + Math.floor(x / mx * 4.999));
        s += `<rect x="${l + cw * j + 1}" y="${t + ch * i + 1}" width="${cw - 2}" height="${ch - 2}" rx="5" class="cell h${lvl}" ${tip(o.tip(i, j))}/>`;
      });
    });
    return s + '</svg></div>' + `<div class="legend scale"><span>적음</span>${[0, 1, 2, 3, 4, 5].map(k => `<i class="h${k}"></i>`).join('')}<span>많음</span></div>`;
  }

  /* 연도별 달력 히트맵 */
  function calendar(o) {
    const pitch = 15, cell = 12, l = 36, t = 18, w = l + 54 * pitch + 6, h = t + 7 * pitch + 6;
    const jan1 = new Date(o.year, 0, 1), start = new Date(jan1); start.setDate(1 - ((jan1.getDay() + 6) % 7));
    let s = `<div class="cw"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(o.year + '년 방문 달력')}" class="chart wide">`;
    s += `<text x="0" y="${t - 6}" class="val">${o.year}</text>`;
    ['월', '수', '금'].forEach((d, k) => { s += `<text x="${l - 6}" y="${t + (k * 2) * pitch + 10}" class="ax" text-anchor="end">${d}</text>`; });
    let lastMonth = -1;
    for (let wk = 0; wk < 54; wk++) {
      for (let d = 0; d < 7; d++) {
        const dt = new Date(start); dt.setDate(start.getDate() + wk * 7 + d);
        if (dt.getFullYear() !== o.year) continue;
        const key = dt.getFullYear() + '-' + String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0');
        if (d === 0 && dt.getMonth() !== lastMonth && dt.getDate() <= 7) { lastMonth = dt.getMonth(); s += `<text x="${l + wk * pitch}" y="${t - 6}" class="ax">${dt.getMonth() + 1}월</text>`; }
        const rec = o.values[key], na = key < o.min || key > o.max;
        const lvl = rec ? o.level(rec.v) : 0;
        s += `<rect x="${l + wk * pitch}" y="${t + d * pitch}" width="${cell}" height="${cell}" rx="3" class="cell h${lvl}" style="${na ? 'opacity:.35' : ''}" ${tip(key, rec ? rec.tip : (na ? '데이터 범위 밖' : '방문 없음'))}/>`;
      }
    }
    return s + '</svg></div>';
  }

  /* 작은 추이선 */
  function spark(vals, o) {
    o = o || {}; const w = o.w || 120, h = o.h || 28, v = vals.filter(x => x !== null && x !== undefined);
    if (v.length < 2) return '';
    const mn = Math.min(...v), mx = Math.max(...v), X = i => 2 + (w - 4) * i / (v.length - 1), Y = x => h - 3 - (h - 6) * (mx === mn ? .5 : (x - mn) / (mx - mn));
    const pts = v.map((x, i) => `${X(i).toFixed(1)},${Y(x).toFixed(1)}`).join(' ');
    return `<svg viewBox="0 0 ${w} ${h}" class="chart" style="height:${h}px" aria-hidden="true"><polygon points="${pts} ${X(v.length - 1).toFixed(1)},${h} ${X(0).toFixed(1)},${h}" class="area" style="fill:var(--s1)"/><polyline points="${pts}" class="ln" style="stroke:var(--s1);stroke-width:1.6"/><circle cx="${X(v.length - 1).toFixed(1)}" cy="${Y(v[v.length - 1]).toFixed(1)}" r="2.6" style="fill:var(--s1)"/></svg>`;
  }

  /* 가로 막대 목록(HTML) */
  function hbars(rows, fmt, max) {
    max = max || Math.max(...rows.map(r => r.v), 1);
    return '<div class="hb">' + rows.map(r => `<div class="row" ${tip(r.label, r.tip || fmt(r.v))} ${r.attr || ''}><span class="nm">${esc(r.label)}${r.sub ? `<small>${esc(r.sub)}</small>` : ''}</span><span class="tr"><b style="width:${Math.max(r.v / max * 100, 1.5).toFixed(1)}%${r.color ? ';background:var(' + r.color + ')' : ''}"></b></span><span class="nv">${fmt(r.v)}</span></div>`).join('') + '</div>';
  }

  g.Charts = { esc, tip, nice, bars, stack, lines, time, heat, calendar, spark, hbars };
})(window);
