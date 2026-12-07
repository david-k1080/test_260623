/* 세대별 밈 트렌드 — 숏츠형 뷰어 (의존성 없음) */
(function () {
  'use strict';
  var R = window.REPORT;
  var CONF = { ok: '확인', sec: '2차 인용', unv: '미검증' };
  var STATUS = { rising: '상승', peak: '정점', fading: '하락', steady: '지속', unknown: '미상' };
  var TYPE = { src: '기사·자료', yt: '유튜브', com: '커뮤니티', db: '밈 DB' };
  var GENS = {}; R.generations.forEach(function (g) { GENS[g.id] = g; });
  var NSEC = { alpha: '알파', z: 'Z', m: '밀레니얼', x: 'X·시니어' };

  /* ───────── helpers ───────── */
  function h(tag, props) {
    var e = document.createElement(tag);
    if (props) Object.keys(props).forEach(function (k) {
      var v = props[k];
      if (v == null || v === false) return;
      if (k === 'class') e.className = v;
      else if (k === 'text') e.textContent = v;
      else if (k.indexOf('on') === 0) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? '' : v);
    });
    for (var i = 2; i < arguments.length; i++) add(e, arguments[i]);
    return e;
  }
  function add(e, c) {
    if (c == null || c === false) return;
    if (Array.isArray(c)) c.forEach(function (x) { add(e, x); });
    else e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  }
  function $(sel, root) { return (root || document).querySelector(sel); }
  function safeUrl(u) { return /^https?:\/\//i.test(u) ? u : '#'; }
  var toastT;
  function toast(msg) { var t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove('on'); }, 2800); }
  function brief(t, n) {
    t = String(t || '').replace(/\s+/g, ' ').trim();
    if (t.length <= n) return t;
    var cut = t.slice(0, n), i = Math.max(cut.lastIndexOf('다. '), cut.lastIndexOf('. '), cut.lastIndexOf('다.'));
    if (i > n * 0.45) return cut.slice(0, i + (cut.charAt(i) === '다' ? 2 : 1)).trim();
    return cut.replace(/[\s,.·(]+$/, '') + '…';
  }
  function copy(text, okMsg) {
    function fb() {
      var ta = h('textarea', { style: 'position:fixed;opacity:0' }); ta.value = text; document.body.appendChild(ta); ta.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      ta.remove();
      if (ok) toast(okMsg); else { try { window.prompt('자동 복사가 막혀 있습니다. 직접 복사하세요 (Ctrl+C)', text); } catch (e) { toast('복사가 막혀 있습니다. 주소창 주소를 직접 복사하세요'); } }
    }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function () { toast(okMsg); }, fb); else fb();
  }

  /* ───────── 검색 링크 · 집계 (export.js 가 사용) ───────── */
  function liveLinks(t) {
    var q = encodeURIComponent(t.q);
    var site = encodeURIComponent(t.q + ' site:dcinside.com OR site:fmkorea.com OR site:theqoo.net OR site:clien.net');
    var out = [['YouTube', 'https://www.youtube.com/results?search_query=' + q], ['네이버 뉴스', 'https://search.naver.com/search.naver?where=news&query=' + q],
      ['구글 트렌드', 'https://trends.google.com/trends/explore?geo=KR&q=' + q], ['틱톡', 'https://www.tiktok.com/search?q=' + q],
      ['커뮤니티(디시·에펨·더쿠·클리앙)', 'https://www.google.com/search?q=' + site]];
    if (t.tag) out.splice(3, 0, ['인스타 태그', 'https://www.instagram.com/explore/tags/' + encodeURIComponent(t.tag) + '/']);
    return out;
  }
  function trendsFor(gid) { return R.trends.filter(function (t) { return t.gens.indexOf(gid) >= 0; }); }
  function allSources() {
    var seen = {}, out = [];
    function push(ev, where, conf) {
      if (!ev || !ev.url) return;
      if (seen[ev.url]) { if (seen[ev.url].where.indexOf(where) < 0) seen[ev.url].where.push(where); return; }
      seen[ev.url] = { t: ev.t, label: ev.label, url: ev.url, note: ev.note || '', where: [where], conf: conf || 'sec' }; out.push(seen[ev.url]);
    }
    R.trends.forEach(function (t) { t.ev.forEach(function (e) { push(e, t.name, t.conf); }); });
    R.generations.forEach(function (g) { (g.insightSrc || []).forEach(function (e) { push(e, g.name + ' 인사이트'); }); (g.implSrc || []).forEach(function (e) { push(e, g.name + ' 시사점'); }); });
    R.kpis.forEach(function (k) { push(k.src, '핵심 수치: ' + k.l, k.conf); });
    R.diffusion.paths.forEach(function (p) { push(p.src, '확산 경로: ' + p.t, p.conf); });
    R.diffusion.timeline.forEach(function (p) { push(p.src, '타임라인 ' + p.when, p.conf); });
    R.diffusion.aiSlop.src.forEach(function (e) { push(e, 'AI slop'); });
    R.cases.success.concat(R.cases.fail).forEach(function (c) { c.src.forEach(function (e) { push(e, '브랜드 사례: ' + c.brand, c.conf); }); });
    R.cases.lessonSrc.forEach(function (e) { push(e, '브랜드 사례 종합'); });
    R.frames.forEach(function (f) { push(f.src, '트렌드 프레임: ' + f.name, f.conf); });
    return out;
  }
  window.TD = { R: R, CONF: CONF, STATUS: STATUS, TYPE: TYPE, GENS: GENS, trendsFor: trendsFor, allSources: allSources, liveLinks: liveLinks };

  /* ───────── 챕터 · 컷 ───────── */
  var CH = [
    { id: 'sum', name: '한눈에', bg: '#FFE14D', dot: '#121212' },
    { id: 'alpha', name: '알파', bg: '#8BE0C0', dot: GENS.alpha.color, gen: 'alpha' },
    { id: 'z', name: 'Z세대', bg: '#FF9EC7', dot: GENS.z.color, gen: 'z' },
    { id: 'm', name: '밀레니얼', bg: '#A9CCFF', dot: GENS.m.color, gen: 'm' },
    { id: 'x', name: 'X·시니어', bg: '#FFC785', dot: GENS.x.color, gen: 'x' },
    { id: 'flow', name: '확산·AI', bg: '#FF4D2E', dot: '#FF4D2E', lt: true },
    { id: 'cases', name: '브랜드 사례', bg: '#FFF4D6', dot: '#E8B800' },
    { id: 'basis', name: '한계·검증', bg: '#121212', dot: '#777', lt: true }
  ];
  var CHB = {}; CH.forEach(function (c) { CHB[c.id] = c; });
  var cuts = [];
  function cut(ch, o) { o.ch = ch; o.ev = (o.ev || []).filter(Boolean); o.fields = o.fields || []; o.tags = o.tags || []; cuts.push(o); return o; }
  function arr(x) { return Array.isArray(x) ? x : (x ? [x] : []); }
  var CAPS = ['속도와 사람 냄새, 선이 두 개', '같은 밈, 세대마다 다른 뜻', '브랜드가 챙길 것은 셋'];
  var CAPHOT = [['사람 냄새'], ['다른 뜻'], ['셋']];

  function build() {
    cut('sum', { id: 'cover', kind: 'cover', title: R.meta.title, cap: '2026년 12월, 밈은 이렇게 돈다', hot: ['밈'], stk: { b: R.meta.asOf + ' 기준', p: R.headline, s: R.trends.length + '개 트렌드 · ' + allSources().length + '개 근거 링크 · 탭하면 다음 컷' }, fields: [['방법', R.meta.method], ['범위', R.meta.subtitle]], chips: [{ t: R.meta.asOf }] });
    R.bluf.forEach(function (p, i) { cut('sum', { id: 'bluf-' + i, kind: 'bluf', title: CAPS[i], cap: CAPS[i], hot: CAPHOT[i], stk: { b: '요약 ' + (i + 1) + '/3', p: brief(p, 150) }, fields: [['전문', p]] }); });
    R.kpis.forEach(function (k, i) { cut('sum', { id: 'kpi-' + i, kind: 'kpi', title: k.v + ' ' + k.l, big: k.v, conf: k.conf, stk: { b: '핵심 수치', p: k.l }, ev: [k.src], fields: [['수치', k.v + ' — ' + k.l]], tags: ['conf:' + k.conf] }); });
    R.generations.forEach(function (g) {
      var ts = trendsFor(g.id);
      cut(g.id, { id: g.id + '-intro', kind: 'gen', title: g.name + ' — ' + g.tagline, gen: g.id, cap: g.tagline, hot: [], chips: [{ t: g.name, g: g.id }, { t: g.range }], stk: { b: '이 세대의 밈', p: brief(g.insight, 130) }, ev: arr(g.insightSrc), fields: [['인사이트', g.insight]] });
      R.trends.filter(function (t) { return t.gens[0] === g.id; }).forEach(function (t) {
        cut(g.id, { id: t.id, kind: 'trend', trend: t, title: t.name, gen: g.id, cap: t.hook, hot: t.hot, conf: t.conf,
          chips: t.gens.map(function (x) { return { t: NSEC[x], g: x }; }).concat([{ t: STATUS[t.status], c: 's-' + t.status }]),
          stk: { b: brief(t.period.split(' · ')[0].replace(/\s*\(.*$/, ''), 34), p: brief(t.why || t.summary, 105) }, ev: t.ev,
          fields: [['기간', t.period], ['시작·출처', t.origin], ['확산 플랫폼', t.platform], ['요약', t.summary], ['왜 먹혔나', t.why], ['브랜드 시사점', t.brand]] });
      });
      if (g.implications && g.implications.length) cut(g.id, { id: g.id + '-impl', kind: 'rows', title: g.name + ' — 브랜드 시사점', cap: '브랜드는 이렇게', hot: ['이렇게'], chips: [{ t: g.name, g: g.id }], rows: g.implications.map(function (x) { return [brief(x, 62)]; }).slice(0, 4), ev: arr(g.implSrc), fields: g.implications.map(function (x, i) { return ['시사점 ' + (i + 1), x]; }) });
      if (g.gaps && g.gaps.length) cut(g.id, { id: g.id + '-gaps', kind: 'rows', title: g.name + ' — 못 찾은 것', cap: '아직 못 찾은 것', hot: ['못 찾은'], chips: [{ t: g.name, g: g.id }], rows: g.gaps.map(function (x) { return [brief(x, 60)]; }).slice(0, 4), fields: g.gaps.map(function (x, i) { return ['공백 ' + (i + 1), x]; }) });
    });
    var d = R.diffusion;
    d.paths.forEach(function (p, i) { cut('flow', { id: 'path-' + i, kind: 'bluf', title: p.t, cap: p.t, hot: [], conf: p.conf, stk: { b: '확산 경로 ' + (i + 1) + '/' + d.paths.length, p: brief(p.d, 130) }, ev: [p.src], fields: [['설명', p.d]], tags: ['conf:' + p.conf] }); });
    cut('flow', { id: 'life', kind: 'rows', title: '유행의 수명', cap: '유행은 얼마나 사나', hot: ['얼마나'], rows: d.lifecycle.map(function (l) { return [l.name, l.note]; }), fields: d.lifecycle.map(function (l) { return [l.name, l.note]; }) });
    cut('flow', { id: 'decay', kind: 'rows', title: '정점 이후', cap: '정점 뒤엔 급행', hot: ['급행'], rows: d.decay.map(function (l) { return [l.name, l.points.map(function (p) { return p[0] + l.unit + ' 후 ' + p[1]; }).join(' → ')]; }), fields: d.decay.map(function (l) { return [l.name, l.points.map(function (p) { return p[0] + l.unit + ': ' + p[1] + ' (' + p[2] + ')'; }).join(' / ')]; }) });
    cut('flow', { id: 'relay', kind: 'rows', title: '릴레이', cap: '하나 가면 하나 온다', hot: ['릴레이'], rows: d.relay.slice(0, 5).map(function (l) { return [l.name, l.note]; }), fields: d.relay.map(function (l) { return [l.name, l.note]; }) });
    d.timeline.forEach(function (r, i) { cut('flow', { id: 'tl-' + i, kind: 'bluf', title: r.when + ' ' + r.ev, cap: brief(r.ev, 44), hot: [], chips: [{ t: r.when }], conf: r.conf, stk: { b: '타임라인 ' + r.when, p: brief(r.ev, 130) }, ev: [r.src], fields: [['사건', r.ev]], tags: ['conf:' + r.conf] }); });
    cut('flow', { id: 'slop', kind: 'bluf', title: 'AI slop → human', cap: 'slop에서 human으로', hot: ['human'], stk: { b: 'AI·slop 반감', p: brief(d.aiSlop.text, 150) }, ev: d.aiSlop.src, fields: [['전문', d.aiSlop.text]] });
    R.cases.success.forEach(function (c, i) { cut('cases', { id: 'cs-' + i, kind: 'bluf', title: c.brand, cap: c.brand, hot: [], chips: [{ t: '성공 사례' }], conf: c.conf, stk: { b: '무슨 일이', p: brief(c.what, 120) }, ev: c.src, fields: [['내용', c.what]], tags: ['conf:' + c.conf] }); });
    R.cases.fail.forEach(function (c, i) { cut('cases', { id: 'cf-' + i, kind: 'bluf', title: c.brand, cap: c.brand, hot: [], chips: [{ t: '실패 사례' }], conf: c.conf, stk: { b: '무슨 일이', p: brief(c.what, 120) }, ev: c.src, fields: [['내용', c.what]], tags: ['conf:' + c.conf] }); });
    cut('cases', { id: 'lesson', kind: 'bluf', title: '사례 종합', cap: '속도와 맥락이 갈랐다', hot: ['맥락'], stk: { b: '종합', p: brief(R.cases.lesson, 150) }, ev: R.cases.lessonSrc, fields: [['전문', R.cases.lesson]] });
    R.frames.forEach(function (f, i) { cut('basis', { id: 'fr-' + i, kind: 'bluf', title: f.name, cap: f.name, hot: [], conf: f.conf, chips: [{ t: '참고 프레임' }], stk: { b: '키워드', p: brief(f.body, 130) }, ev: [f.src], fields: [['내용', f.body]], tags: ['conf:' + f.conf] }); });
    R.limits.forEach(function (l, i) { cut('basis', { id: 'lim-' + i, kind: 'bluf', title: '한계 ' + (i + 1), cap: '한계 ' + (i + 1), hot: [], stk: { b: '이 리포트의 한계', p: brief(l, 140) }, fields: [['전문', l]] }); });
    for (var k = 0; k < R.todo.length; k += 4) (function (s) { cut('basis', { id: 'todo-' + s, kind: 'rows', title: '추가 검증 할 일', cap: '다음에 확인할 것', hot: ['확인'], rows: R.todo.slice(s, s + 4).map(function (x) { return [brief(x, 62)]; }), fields: R.todo.slice(s, s + 4).map(function (x, i) { return ['할 일 ' + (s + i + 1), x]; }) }); })(k);
  }
  build();

  /* ───────── 상태 ───────── */
  var state = { k: 'cover', c: 'all', q: '' };
  var vis = [], idx = 0, playing = false, timer = null;
  function matches(t) {
    if (state.c !== 'all' && t.conf !== state.c) return false;
    if (state.q) {
      var hay = [t.name, t.hook, t.origin, t.summary, t.why, t.brand, t.platform, t.period].concat(t.ev.map(function (e) { return e.label; })).join(' ').toLowerCase();
      if (hay.indexOf(state.q.toLowerCase()) < 0) return false;
    }
    return true;
  }
  function refilter() {
    vis = cuts.filter(function (c) { return !c.trend || matches(c.trend); });
    var i = vis.findIndex(function (c) { return c.id === state.k; });
    if (i < 0) { var all = cuts.findIndex(function (c) { return c.id === state.k; }); i = 0; for (var j = 0; j < vis.length; j++) { if (cuts.indexOf(vis[j]) >= all) { i = j; break; } } }
    idx = i; state.k = vis[idx] ? vis[idx].id : 'cover';
  }
  function readHash() {
    var p = new URLSearchParams(location.hash.replace(/^#/, ''));
    state.k = (p.get('k') || 'cover').replace(/[^a-z0-9-]/gi, '');
    state.c = CONF[p.get('c')] ? p.get('c') : 'all';
    state.q = (p.get('q') || '').slice(0, 80);
  }
  function hashFor(st) {
    var p = new URLSearchParams();
    if (st.k && st.k !== 'cover') p.set('k', st.k);
    if (st.c && st.c !== 'all') p.set('c', st.c);
    if (st.q) p.set('q', st.q);
    var s = p.toString(); return s ? '#' + s : '';
  }
  function writeHash() { var hs = hashFor(state); try { history.replaceState(null, '', location.pathname + location.search + hs); } catch (e) { location.hash = hs; } }
  function shareUrl() { return location.href.split('#')[0] + hashFor(state); }

  /* ───────── 컷 렌더 ───────── */
  function hl(text, hot) {
    var parts = [text];
    (hot || []).forEach(function (w) {
      var next = [], done = false;
      parts.forEach(function (p) {
        if (done || typeof p !== 'string') { next.push(p); return; }
        var i = p.indexOf(w);
        if (i < 0) { next.push(p); return; }
        done = true; if (i > 0) next.push(p.slice(0, i)); next.push(h('mark', { text: w })); if (i + w.length < p.length) next.push(p.slice(i + w.length));
      });
      parts = next;
    });
    return parts;
  }
  function fs(len) { return len <= 9 ? 190 : len <= 15 ? 160 : len <= 22 ? 135 : len <= 32 ? 112 : 92; }
  function renderCut(c) {
    var ch = CHB[c.ch], el = h('div', { class: 'cut' + (ch.lt ? ' lt' : ''), style: '--bg:' + ch.bg });
    var zone = h('div', { class: 'zone' });
    var chips = (c.chips || []).map(function (x) {
      var st = x.g ? 'background:' + GENS[x.g].color + ';color:#fff' : '';
      return h('span', { class: 'pill' + (x.g ? ' g' : ''), style: st, text: x.t });
    });
    if (c.conf) chips.push(h('span', { class: 'pill ' + c.conf, text: CONF[c.conf] }));
    if (chips.length) zone.appendChild(h('div', { class: 'chips' }, chips));
    if (c.kind === 'kpi') {
      zone.appendChild(h('div', { class: 'bigno', style: 'font-size:' + (c.big.length <= 4 ? 300 : c.big.length <= 7 ? 210 : 130) + 'px' }, c.big));
    } else if (c.cap) {
      zone.appendChild(h('div', { class: 'cap', style: '--fs:' + fs(c.cap.length) + 'px' }, hl(c.cap, c.hot)));
    }
    if (c.rows) zone.appendChild(h('ul', { class: 'rows' }, c.rows.map(function (r) { return h('li', null, r[0], r[1] ? h('small', { text: r[1] }) : null); })));
    else if (c.stk) zone.appendChild(h('div', { class: 'stk' }, h('b', { text: c.stk.b }), h('p', { text: c.stk.p }), c.stk.s ? h('small', { text: c.stk.s }) : null));
    el.appendChild(zone);
    var lower = h('div', { class: 'lower' });
    if (c.ev && c.ev.length) lower.appendChild(h('span', { class: 'pill', text: '근거 ' + c.ev.length + '건' }));
    if (c.trend) lower.appendChild(h('span', { class: 'pill', text: c.trend.scope === 'KR' ? '한국' : '글로벌' }));
    el.appendChild(lower);
    return el;
  }
  var stage = $('#stage');
  function chapterCuts(chid) { return vis.filter(function (c) { return c.ch === chid; }); }
  function renderUI(c) {
    var ch = CHB[c.ch], list = chapterCuts(c.ch), pos = list.indexOf(c);
    var ui = h('div', { class: 'ui' + (ch.lt ? ' lt' : ''), style: c.gen ? '--gc:' + GENS[c.gen].color : '' });
    ui.appendChild(h('div', { class: 'pb' }, list.map(function (x, i) { return h('i', { class: i < pos ? 'd' : i === pos ? 'c' : '' }); })));
    ui.appendChild(h('div', { class: 'chn' }, h('i'), ch.name));
    ui.appendChild(h('div', { class: 'cn', text: (idx + 1) + ' / ' + vis.length }));
    ui.appendChild(h('button', { class: 'tapL', type: 'button', 'aria-label': '이전 컷', onclick: function () { if (!moved) go(-1); } }));
    ui.appendChild(h('button', { class: 'tapR', type: 'button', 'aria-label': '다음 컷', onclick: function () { if (!moved) go(1); } }));
    function rb(sym, label, fn, pressed) { return h('button', { type: 'button', 'aria-label': label, 'aria-pressed': pressed == null ? null : String(pressed), onclick: fn }, h('span', { text: sym }), label); }
    ui.appendChild(h('div', { class: 'rail' }, [
      rb('↗', '출처', function () { openDetail(); $('#detail').scrollTop = 0; }),
      rb('#', '링크', function () { copy(shareUrl(), '이 컷의 링크를 복사했습니다'); }),
      rb('≡', '목차', function () { openMenu(); }),
      rb(playing ? '■' : '▶', playing ? '정지' : '재생', togglePlay, playing),
      rb('☰', '목록', function () { showList(true); })
    ]));
    return ui;
  }
  function dur(c) {
    var n = (c.cap || '').length + (c.stk ? c.stk.p.length : 0) + (c.rows ? c.rows.join('').length : 0);
    return Math.max(4500, Math.min(9000, 3000 + n * 38));
  }
  function show() {
    var c = vis[idx]; if (!c) return;
    state.k = c.id; writeHash();
    stage.textContent = '';
    stage.appendChild(renderCut(c)); var ui = renderUI(c); stage.appendChild(ui);
    var cur = ui.querySelector('.pb i.c'); if (cur && playing) { cur.style.setProperty('--dur', dur(c) + 'ms'); cur.classList.add('run'); }
    renderMenu(); renderDetail(c);
    clearTimeout(timer);
    if (playing) timer = setTimeout(function () { if (idx < vis.length - 1) go(1); else { playing = false; show(); toast('끝까지 봤습니다'); } }, dur(c));
  }
  function go(d) {
    var n = idx + d;
    if (n < 0 || n >= vis.length) { toast(n < 0 ? '첫 컷입니다' : '마지막 컷입니다'); return; }
    idx = n; show();
  }
  function jump(id) { var i = vis.findIndex(function (c) { return c.id === id; }); if (i >= 0) { idx = i; show(); } }
  function togglePlay() { playing = !playing; show(); toast(playing ? '자동 재생' : '재생 정지'); }

  /* ───────── 메뉴 · 상세 · 목록 ───────── */
  function renderMenu() {
    var box = $('#chs'); box.textContent = '';
    var cur = vis[idx] && vis[idx].ch;
    CH.forEach(function (ch) {
      var l = chapterCuts(ch.id); if (!l.length) return;
      box.appendChild(h('button', { class: 'ch', type: 'button', 'aria-current': String(ch.id === cur), onclick: function () { closeAll(); jump(l[0].id); } }, h('i', { style: 'background:' + ch.dot }), ch.name, h('em', { text: l.length })));
    });
    var tr = vis.filter(function (c) { return c.trend; }).length;
    $('#cnt').textContent = '트렌드 ' + tr + '/' + R.trends.length + '개 · 컷 ' + vis.length + '개';
  }
  function evList(evs) {
    return h('div', { class: 'ev' }, evs.map(function (e) {
      return h('a', { href: safeUrl(e.url), target: '_blank', rel: 'noopener noreferrer' }, h('b', { class: e.t, text: TYPE[e.t] || '링크' }), e.label, e.note ? h('small', { text: e.note }) : null);
    }));
  }
  function detailNode(c, inList) {
    var box = h('div', null);
    box.appendChild(h('div', { class: 'kick', text: CHB[c.ch].name }));
    box.appendChild(h(inList ? 'h3' : 'h2', { text: c.title }));
    if (c.trend && c.trend.hook !== c.title) box.appendChild(h('div', { class: inList ? 'hook' : 'kick', text: '“' + c.trend.hook + '”' }));
    var tags = [];
    if (c.trend) { c.trend.gens.forEach(function (g) { tags.push(h('span', { class: 'tag', text: NSEC[g] })); }); tags.push(h('span', { class: 'tag', text: STATUS[c.trend.status] })); }
    if (c.conf) tags.push(h('span', { class: 'tag ' + c.conf, text: CONF[c.conf], title: R.meta.confLegend[c.conf] }));
    if (tags.length) box.appendChild(h('div', { class: 'tags' }, tags));
    var dl = h('dl'); c.fields.forEach(function (f) { if (f[1]) dl.appendChild(h('div', null, h('dt', { text: f[0] }), h('dd', { text: f[1] }))); });
    box.appendChild(dl);
    if (c.ev.length) { box.appendChild(h('div', { class: 'evh', text: '근거 링크 ' + c.ev.length + '건' })); box.appendChild(evList(c.ev)); }
    if (c.trend) {
      box.appendChild(h('div', { class: 'evh', text: '직접 찾아보기(실시간 검색)' }));
      box.appendChild(h('div', { class: 'live' }, liveLinks(c.trend).map(function (l) { return h('a', { href: l[1], target: '_blank', rel: 'noopener noreferrer', text: l[0] }); })));
    }
    if (!inList) box.appendChild(h('button', { class: 'btn copyb', type: 'button', onclick: function () { copy(shareUrl(), '이 컷의 링크를 복사했습니다'); } }, '이 컷 링크 복사'));
    return box;
  }
  function renderDetail(c) { var b = $('#detail-body'); b.textContent = ''; b.appendChild(detailNode(c, false)); }
  var app = $('#app');
  function openMenu() { app.classList.add('m-open'); app.classList.remove('d-open'); }
  function openDetail() { app.classList.add('d-open'); app.classList.remove('m-open'); }
  function closeAll() { app.classList.remove('m-open', 'd-open'); }
  function showList(on) {
    var l = $('#list'); l.hidden = !on;
    if (on) {
      $('#list-asof').textContent = R.meta.asOf + ' 기준';
      var body = $('#list-body'); body.textContent = '';
      CH.forEach(function (ch) {
        var l2 = chapterCuts(ch.id); if (!l2.length) return;
        body.appendChild(h('section', { class: 'list-sec', style: '--bg:' + ch.bg }, h('h2', { text: ch.name }), l2.map(function (c) { return h('article', { class: 'lcard' }, detailNode(c, true)); })));
      });
      clearTimeout(timer); playing = false;
    } else show();
  }

  /* ───────── 도구 ───────── */
  function summaryText() {
    var cur = vis[idx];
    return ['[' + R.meta.title + ' · ' + R.meta.asOf + ' 기준]', R.headline, ''].concat(R.bluf.map(function (b, i) { return (i + 1) + '. ' + b; }), ['', '지금 보던 컷: ' + shareUrl()]).join('\n');
  }
  function runExport(btn, fn, name) {
    if (!fn) { toast(name + ' 생성 모듈을 불러오지 못했습니다'); return; }
    var old = btn.textContent; btn.disabled = true; btn.textContent = name + ' 생성 중…';
    Promise.resolve().then(function () { return fn(); }).then(function () { toast(name + ' 파일을 만들었습니다. 내려받기가 시작되지 않으면 새 탭에서 열어 다시 시도하세요'); },
      function (err) { console.error(err); toast(name + ' 생성 실패: ' + (err && err.message || err)); }).then(function () { btn.disabled = false; btn.textContent = old; });
  }

  /* ───────── 스케일 · 입력 ───────── */
  var moved = false;
  function fit() {
    var cn = $('.center'), narrow = window.innerWidth <= 1100;
    var w = cn.clientWidth - (narrow ? 0 : 24), hh = cn.clientHeight - (narrow ? 0 : 52);
    var sc = Math.min(w / 1080, hh / 1920);
    var box = $('#stagebox'); box.style.width = Math.floor(1080 * sc) + 'px'; box.style.height = Math.floor(1920 * sc) + 'px';
    stage.style.transform = 'scale(' + sc + ')';
  }
  function bind() {
    var q = $('#q'), conf = $('#conf'), qt;
    conf.appendChild(h('option', { value: 'all', text: '신뢰도: 전체' }));
    Object.keys(CONF).forEach(function (k) { conf.appendChild(h('option', { value: k, text: '신뢰도: ' + CONF[k] })); });
    q.value = state.q; conf.value = state.c;
    q.addEventListener('input', function () { clearTimeout(qt); qt = setTimeout(function () { state.q = q.value.trim(); refilter(); show(); }, 200); });
    conf.addEventListener('change', function () { state.c = conf.value; refilter(); show(); });
    $('#b-link').addEventListener('click', function () { copy(shareUrl(), '이 컷의 링크를 복사했습니다'); });
    $('#b-sum').addEventListener('click', function () { copy(summaryText(), '요약을 복사했습니다'); });
    $('#b-ppt').addEventListener('click', function () { runExport(this, window.TDExport && window.TDExport.ppt, 'PPT'); });
    $('#b-xls').addEventListener('click', function () { runExport(this, window.TDExport && window.TDExport.xlsx, 'Excel'); });
    $('#b-list').addEventListener('click', function () { closeAll(); showList(true); });
    $('#list-back').addEventListener('click', function () { showList(false); });
    $('#list-print').addEventListener('click', function () { window.print(); });
    $('#menu-x').addEventListener('click', closeAll); $('#detail-x').addEventListener('click', closeAll); $('#scrim').addEventListener('click', closeAll);
    var sx = 0, sy = 0, st = 0;
    var sb = $('#stagebox');
    sb.addEventListener('pointerdown', function (e) { sx = e.clientX; sy = e.clientY; st = Date.now(); moved = false; });
    sb.addEventListener('pointerup', function (e) {
      var dx = e.clientX - sx, dy = e.clientY - sy;
      if (Math.max(Math.abs(dx), Math.abs(dy)) > 50 && Date.now() - st < 900) {
        moved = true; setTimeout(function () { moved = false; }, 80);
        if (Math.abs(dy) > Math.abs(dx)) go(dy < 0 ? 1 : -1); else go(dx < 0 ? 1 : -1);
      }
    });
    var wt = 0;
    sb.addEventListener('wheel', function (e) { if (Date.now() - wt < 520 || Math.abs(e.deltaY) < 8) return; wt = Date.now(); go(e.deltaY > 0 ? 1 : -1); e.preventDefault(); }, { passive: false });
    document.addEventListener('keydown', function (e) {
      var tg = e.target && e.target.tagName;
      if (tg === 'INPUT' || tg === 'SELECT' || tg === 'TEXTAREA') return;
      if (!$('#list').hidden) { if (e.key === 'Escape') showList(false); return; }
      if (e.key === 'Escape') { closeAll(); return; }
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown') { go(1); e.preventDefault(); }
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp') { go(-1); e.preventDefault(); }
      else if (e.key === ' ' && tg !== 'BUTTON') { togglePlay(); e.preventDefault(); }
      else if (e.key === 'Home') { idx = 0; show(); } else if (e.key === 'End') { idx = vis.length - 1; show(); }
    });
    window.addEventListener('resize', fit);
    window.addEventListener('hashchange', function () { readHash(); $('#q').value = state.q; conf.value = state.c; refilter(); show(); });
  }

  readHash();
  $('#asof').textContent = R.meta.asOf + ' 기준 · ' + R.trends.length + '개 트렌드';
  refilter(); bind(); fit(); show();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
})();
