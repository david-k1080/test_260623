/* 영수증 탐색 대시보드 — 데이터 가공, 필터, 화면, 상세 서랍. 외부 라이브러리·네트워크 없음. */
(function () {
  'use strict';
  const D = window.DATA, C = window.Charts, esc = C.esc, tip = C.tip;
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => [...(el || document).querySelectorAll(s)];
  const DAY = 86400000, WD = ['월', '화', '수', '목', '금', '토', '일'];
  const BLK = ['오전(~12시)', '점심(12~15)', '오후(15~18)', '저녁(18~21)', '야간(21시~)'];
  const blk = h => h < 12 ? 0 : h < 15 ? 1 : h < 18 ? 2 : h < 21 ? 3 : 4;

  /* ───────── 데이터 ───────── */
  const P = D.products.map((p, i) => ({ i, name: p[0], pk: p[1], its: [] }));
  const R = D.receipts.map((a, i) => {
    const d = new Date(a[0] + 'T' + a[1] + ':00');
    return { i, id: D.rids[i], date: a[0], time: a[1], ts: d.getTime(), y: +a[0].slice(0, 4), m: +a[0].slice(5, 7), ym: a[0].slice(0, 7), wd: (d.getDay() + 6) % 7, h: +a[1].slice(0, 2),
      chan: a[2], n: a[3], gross: a[4], idisc: a[5], coupon: a[6], net: a[7], pe: a[8], pt: a[9], flag: a[10], items: [] };
  });
  const I = D.items.map(a => {
    const rec = R[a[0]], it = { r: rec, p: P[a[1]], qty: a[2], unit: a[3], amount: a[4], disc: a[5], net: a[6], tf: a[7], ty: a[8], lb: D.labels[a[9]] };
    rec.items.push(it); it.p.its.push(it); return it;
  });
  const START = R[0].date, END = R[R.length - 1].date, endTs = new Date(END + 'T00:00:00').getTime();
  const YEARS = [...new Set(R.map(r => r.y))];

  /* ───────── 포맷·통계 ───────── */
  const p2 = n => String(n).padStart(2, '0');
  const f = {
    won: v => Math.round(v).toLocaleString('ko-KR') + '원',
    man: v => (v / 1e4).toLocaleString('ko-KR', { maximumFractionDigits: 1 }) + '만원',
    n: v => Math.round(v).toLocaleString('ko-KR'),
    pct: (v, d) => (v * 100).toFixed(d === undefined ? 1 : d) + '%',
    ax: v => v === 0 ? '0' : v >= 1e4 ? (v / 1e4).toLocaleString('ko-KR', { maximumFractionDigits: 1 }) + '만' : v.toLocaleString('ko-KR', { maximumFractionDigits: 1 }),
  };
  f.money = v => Math.abs(v) >= 1e4 ? f.man(v) : f.won(v);
  const sum = (a, fn) => a.reduce((s, x) => s + fn(x), 0);
  const median = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const ymd = ts => { const d = new Date(ts); return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()); };
  const dnum = s => Math.round(new Date(s + 'T00:00:00').getTime() / DAY);

  const W = { full: 980, half: 500 };   // 카드 폭에 맞춘 차트 크기(글자 크기가 일정하게 보이도록)
  const BIG = 300000;                    // 이 금액 이상 영수증은 '고액 단건'으로 본다

  /* ───────── 상태 ───────── */
  const VIEWS = [
    ['overview', '개요', '선택한 기간의 장보기를 한눈에 봐요'],
    ['spend', '소비 추이', '얼마나, 얼마나 자주, 무엇에 썼는지 시간 흐름으로 봐요'],
    ['items', '품목', '많이 산 것과 많이 쓴 것, 상품을 눌러 가격 이력을 확인해요'],
    ['prices', '가격·물가', '같은 상품의 정가와 내가 낸 가격이 어떻게 달라졌는지 봐요'],
    ['discounts', '할인·쿠폰', '어떤 할인을 얼마나 받았고, 기다릴 가치가 있는 건 뭔지 봐요'],
    ['visits', '방문 패턴', '언제, 얼마 간격으로, 어떤 계산대로 장을 봤는지 봐요'],
    ['points', '포인트', '포인트 잔액의 흐름과 적립률을 봐요'],
    ['receipts', '영수증', '영수증을 하나씩 열어서 품목과 할인을 확인해요'],
  ];
  const ICON = {
    overview: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    spend: '<path d="M4 19V9M10 19V5M16 19v-7M22 19H2"/>',
    items: '<path d="M6 7h15l-1.5 8.5a2 2 0 0 1-2 1.5H9a2 2 0 0 1-2-1.6L5 3H2"/><circle cx="10" cy="21" r="1.2"/><circle cx="18" cy="21" r="1.2"/>',
    prices: '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>',
    discounts: '<path d="M20 12l-8 8-9-9V3h8z"/><circle cx="7.5" cy="7.5" r="1.3"/>',
    visits: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    points: '<circle cx="12" cy="12" r="9"/><path d="M12 7v10M9.5 9.5h4a1.8 1.8 0 0 1 0 3.5h-3a1.8 1.8 0 0 0 0 3.5h4"/>',
    receipts: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
  };
  const S = { view: 'overview', preset: 'all', from: '', to: '', chan: 'all', theme: 'auto', big: true, custom: false,
    ui: { spendUnit: 'm', spendMetric: 'net', itemQ: '', itemTf: 'all', itemSort: 'spend', itemDir: -1, itemLimit: 40, itemRank: 'spend', discUnit: 'q', heatMetric: 'n', rcQ: '', rcFilter: 'all', rcSort: 'date', rcDir: -1, rcLimit: 60 } };
  try { const s = JSON.parse(localStorage.getItem('shop-dash') || 'null'); if (s) { S.theme = s.theme || 'auto'; S.preset = s.preset || 'all'; S.chan = s.chan || 'all'; S.big = s.big !== false; S.ui = Object.assign(S.ui, s.ui || {}); } } catch (e) { /* 저장소를 못 쓰는 환경 */ }
  const save = () => { try { localStorage.setItem('shop-dash', JSON.stringify({ theme: S.theme, preset: S.preset, chan: S.chan, big: S.big, ui: S.ui })); } catch (e) { /* 무시 */ } };
  try { const h = location.hash.slice(1); if (VIEWS.some(v => v[0] === h)) S.view = h; } catch (e) { /* 무시 */ }

  /* ───────── 필터 ───────── */
  function range() {
    if (S.preset === 'all') return [-Infinity, Infinity];
    if (S.preset === 'last12') return [endTs - 364 * DAY, endTs + DAY - 1];
    if (S.preset === 'custom') return [S.from ? new Date(S.from + 'T00:00:00').getTime() : -Infinity, S.to ? new Date(S.to + 'T23:59:59').getTime() : Infinity];
    const y = +S.preset; return [new Date(y, 0, 1).getTime(), new Date(y + 1, 0, 1).getTime() - 1];
  }
  function prevRange(r) {
    if (S.preset === 'all' || !isFinite(r[0])) return null;
    if (/^\d{4}$/.test(S.preset)) { const y = +S.preset - 1; return [new Date(y, 0, 1).getTime(), new Date(y + 1, 0, 1).getTime() - 1]; }
    const len = (isFinite(r[1]) ? r[1] : endTs + DAY) - r[0]; return [r[0] - len - 1, r[0] - 1];
  }
  const pick = r => R.filter(x => x.ts >= r[0] && x.ts <= r[1] && (S.chan === 'all' || String(x.chan) === S.chan) && (!S.big || x.net < BIG));
  function getF() {
    const r = range(), rs = pick(r), pr = prevRange(r), prs = pr ? pick(pr) : null;
    const rb = R.filter(x => x.ts >= r[0] && x.ts <= r[1] && (S.chan === 'all' || String(x.chan) === S.chan));   // 고액 제외를 적용하지 않은 목록(포인트 잔액용)
    return { Rb: rb, R: rs, I: rs.flatMap(x => x.items), prev: prs && prs.length ? { R: prs, I: prs.flatMap(x => x.items) } : null, range: r };
  }
  const presetLabel = () => S.preset === 'all' ? '전체 기간' : S.preset === 'last12' ? '최근 12개월' : S.preset === 'custom' ? '지정 기간' : S.preset + '년';

  function kpis(Rs) {
    const its = Rs.flatMap(r => r.items), pos = its.filter(i => i.amount > 0);
    const gross = sum(Rs, r => r.gross), disc = sum(Rs, r => r.idisc + r.coupon), net = sum(Rs, r => r.net);
    const gaps = []; for (let i = 1; i < Rs.length; i++) gaps.push(dnum(Rs[i].date) - dnum(Rs[i - 1].date));
    return { n: Rs.length, net, gross, disc, avg: Rs.length ? net / Rs.length : 0, rate: gross > 0 ? disc / gross : 0,
      regular: sum(pos, i => i.amount) > 0 ? sum(pos.filter(i => !i.disc), i => i.amount) / sum(pos, i => i.amount) : 0, gap: median(gaps), items: Rs.length ? sum(Rs, r => r.n) / Rs.length : 0 };
  }
  function pkey(r, u) { return u === 'y' ? String(r.y) : u === 'q' ? r.y + ' Q' + (Math.floor((r.m - 1) / 3) + 1) : r.ym; }
  function periods(Rs, u) {
    if (!Rs.length) return [];
    const keys = [], a = Rs[0], b = Rs[Rs.length - 1];
    if (u === 'y') for (let y = a.y; y <= b.y; y++) keys.push(String(y));
    else if (u === 'q') for (let y = a.y, q = Math.floor((a.m - 1) / 3) + 1; y < b.y || (y === b.y && q <= Math.floor((b.m - 1) / 3) + 1);) { keys.push(y + ' Q' + q); if (++q > 4) { q = 1; y++; } }
    else for (let y = a.y, m = a.m; y < b.y || (y === b.y && m <= b.m);) { keys.push(y + '-' + p2(m)); if (++m > 12) { m = 1; y++; } }
    const g = new Map(keys.map(k => [k, []])); Rs.forEach(r => g.get(pkey(r, u)).push(r)); return [...g.entries()];
  }
  const plabel = (k, u) => u === 'm' ? k : u === 'q' ? k.replace(/^(\d{4}) /, "'$1 ").replace("'20", "'") : k;

  /* ───────── 작은 UI 부품 ───────── */
  const card = (title, sub, body, act) => `<section class="card"><div class="card-h"><div><h2>${title}</h2>${sub ? `<p>${sub}</p>` : ''}</div>${act || ''}</div>${body}</section>`;
  const seg = (key, opts) => `<div class="seg" role="group">${opts.map(o => `<button data-seg="${key}" data-val="${o[0]}" aria-pressed="${S.ui[key] === o[0]}">${o[1]}</button>`).join('')}</div>`;
  const empty = msg => `<div class="empty">${msg || '선택한 조건에 해당하는 영수증이 없어요. 기간이나 계산대를 바꿔보세요.'}</div>`;
  function delta(cur, prev, o) {
    o = o || {}; if (cur === null || cur === undefined || prev === null || prev === undefined || !isFinite(prev) || prev === 0) return '';
    const d = (cur - prev) / Math.abs(prev), up = d >= 0, cls = o.good === undefined ? '' : (up === o.good ? 'good' : 'bad');
    return `<span class="delta ${cls}">${up ? '▲' : '▼'} ${Math.abs(d * 100).toFixed(1)}%</span><span>이전 기간 대비</span>`;
  }
  const kpi = (k, v, d, sp) => `<div class="kpi"><span class="k">${k}</span><span class="v">${v}</span><span class="d">${d || '&nbsp;'}</span>${sp ? `<div class="spark">${sp}</div>` : ''}</div>`;
  const rowOf = (p, extra) => `data-open-product="${p.i}"${extra || ''}`;

  const man2 = v => (v / 1e4).toLocaleString('ko-KR', { maximumFractionDigits: 1 }) + '<small>만원</small>';
  /* ───────── 화면: 개요 ───────── */
  function vOverview(F) {
    if (!F.R.length) return empty();
    const K = kpis(F.R), Kp = F.prev ? kpis(F.prev.R) : null, Ka = kpis(R);
    const mon = periods(F.R, 'm'), spk = mon.map(([, rs]) => sum(rs, r => r.net)), spv = mon.map(([, rs]) => rs.length);
    const kp = Kp || {};
    const sp = fn => C.spark(mon.map(([, rs]) => fn(rs)));
    const kpiRow = '<div class="kpis k6">' +
      kpi('영수증', `${f.n(K.n)}<small>장</small>`, delta(K.n, kp.n), spv.length > 1 ? C.spark(spv) : '') +
      kpi('총 결제', man2(K.net), delta(K.net, kp.net), C.spark(spk)) +
      kpi('회당 결제', man2(K.avg), delta(K.avg, kp.avg), sp(rs => kpis(rs).avg)) +
      kpi('정가 대비 할인율', f.pct(K.rate), delta(K.rate, kp.rate, { good: true }), sp(rs => kpis(rs).rate)) +
      kpi('정가로 산 금액 비중', f.pct(K.regular, 0), delta(K.regular, kp.regular, { good: false }), sp(rs => kpis(rs).regular)) +
      kpi('방문 간격(중앙값)', `${K.gap === null ? '-' : K.gap}<small>일</small>`, delta(K.gap, kp.gap)) + '</div>';
    const unit = mon.length > 30 ? 'q' : 'm', per = periods(F.R, unit);
    const bars = C.bars({ data: per.map(([k, rs]) => ({ key: k, label: plabel(k, unit), v: sum(rs, r => r.net), tip: `결제 ${f.money(sum(rs, r => r.net))}\n방문 ${rs.length}회` })), fmt: f.ax, h: 250, label: '기간별 결제액',
      xl: unit === 'm' ? (d, i) => d.key.endsWith('-01') ? d.key.slice(0, 4) : null : undefined });
    // 한 줄 요약
    const ins = [];
    const byH = {}, byW = {}; F.R.forEach(r => { byH[blk(r.h)] = (byH[blk(r.h)] || 0) + 1; byW[r.wd] = (byW[r.wd] || 0) + 1; });
    const topK = o => Object.entries(o).sort((a, b) => b[1] - a[1])[0];
    if (Kp) ins.push(`총 결제는 이전 기간보다 <b>${Math.abs((K.net / Kp.net - 1) * 100).toFixed(0)}% ${K.net >= Kp.net ? '늘었어요' : '줄었어요'}</b> (${f.man(Kp.net)} → ${f.man(K.net)}).`);
    ins.push(`방문은 <b>${WD[+topK(byW)[0]]}요일</b>, <b>${BLK[+topK(byH)[0]]}</b>에 가장 많았어요 (${Math.round(topK(byW)[1] / K.n * 100)}% · ${Math.round(topK(byH)[1] / K.n * 100)}%).`);
    ins.push(`정가 대비 할인율은 <b>${f.pct(K.rate)}</b>로 ${K.rate >= Ka.rate ? '전체 평균(' + f.pct(Ka.rate) + ')보다 높아요' : '전체 평균(' + f.pct(Ka.rate) + ')보다 낮아요'}.`);
    const big = F.R.reduce((a, b) => b.net > a.net ? b : a);
    ins.push(`가장 큰 영수증은 <b data-open-receipt="${big.i}" style="cursor:pointer;text-decoration:underline">${big.date} ${f.man(big.net)}</b>이에요.`);
    const fav = prodStats(F.I).filter(s => !s.p.name.includes('재사용 봉투')).sort((a, b) => b.cnt - a.cnt || b.spend - a.spend)[0];
    if (fav) ins.push(`가장 자주 산 품목은 <b data-open-product="${fav.p.i}" style="cursor:pointer;text-decoration:underline">${esc(fav.p.name)}</b>(${fav.cnt}번)이에요.`);
    const gp = []; for (let i = 1; i < F.R.length; i++) gp.push(dnum(F.R[i].date) - dnum(F.R[i - 1].date));
    if (gp.length) ins.push(`방문 간격 중앙값은 <b>${median(gp)}일</b>이고, 10번 중 ${Math.round(gp.filter(g => g <= 7).length / gp.length * 10)}번은 일주일 안에 다시 갔어요.`);
    const insHtml = '<div class="insights">' + ins.map(t => `<div class="insight"><i><svg viewBox="0 0 24 24">${ICON.spark}</svg></i><p>${t}</p></div>`).join('') + '</div>';
    // 상위 품목
    const st = prodStats(F.I), topSpend = [...st].sort((a, b) => b.spend - a.spend).slice(0, 6), topCnt = [...st].sort((a, b) => b.cnt - a.cnt || b.spend - a.spend).slice(0, 6);
    const hb1 = C.hbars(topSpend.map(s => ({ label: s.p.name, sub: `${s.cnt}번 구매`, v: s.spend, attr: rowOf(s.p) })), f.man), hb2 = C.hbars(topCnt.map(s => ({ label: s.p.name, sub: `총 ${f.man(s.spend)}`, v: s.cnt, attr: rowOf(s.p), color: '--s3' })), v => v + '번');
    return kpiRow +
      `<div class="g-main">${card('기간별 결제액', unit === 'q' ? '분기 단위' : '월 단위', bars)}${card('이 기간 한눈에', presetLabel() + ' · ' + (S.chan === 'all' ? '모든 계산대' : S.chan === '0' ? '유인 계산대' : '셀프 계산대'), insHtml)}</div>` +
      `<div class="g2">${card('지출이 큰 품목', '눌러서 가격 이력 보기', hb1)}${card('자주 산 품목', '그 상품이 담긴 영수증 수', hb2)}</div>`;
  }

  /* ───────── 품목 통계 ───────── */
  function prodStats(its) {
    const m = new Map();
    its.forEach(i => {
      let s = m.get(i.p.i); if (!s) m.set(i.p.i, s = { p: i.p, recs: new Set(), qty: 0, spend: 0, pos: 0, posNet: 0, disc: 0, last: '', first: '9999', lines: 0, tf: 0 });
      s.spend += i.net; s.lines++; s.tf += i.tf;
      if (i.qty > 0) { s.recs.add(i.r.i); s.qty += i.qty; s.posNet += i.net; s.pos++; if (i.disc > 0) s.disc++; if (i.r.date > s.last) s.last = i.r.date; if (i.r.date < s.first) s.first = i.r.date; }
    });
    return [...m.values()].filter(s => s.pos > 0).map(s => (s.cnt = s.recs.size, s.avg = s.posNet / s.qty, s.dshare = s.disc / s.pos, s.fresh = s.tf / s.lines > 0.5, s));
  }

  /* ───────── 화면: 소비 추이 ───────── */
  const monthsOf = y => y === START.slice(0, 4) ? 13 - +START.slice(5, 7) : y === END.slice(0, 4) ? +END.slice(5, 7) : 12;   // 데이터가 걸쳐 있는 개월 수
  function vSpend(F) {
    if (!F.R.length) return empty();
    const u = S.ui.spendUnit, m = S.ui.spendMetric, per = periods(F.R, u);
    const val = rs => m === 'net' ? sum(rs, r => r.net) : m === 'visits' ? rs.length : m === 'avg' ? (rs.length ? sum(rs, r => r.net) / rs.length : 0) : (rs.length ? sum(rs, r => r.n) / rs.length : 0);
    const fm = m === 'net' || m === 'avg' ? f.ax : v => (+v.toFixed(1)).toLocaleString('ko-KR');
    const lab = { net: '결제액', visits: '방문 수', avg: '회당 결제', items: '회당 품목 수' }[m];
    const main = C.bars({ data: per.map(([k, rs]) => { const v = val(rs); return { key: k, label: plabel(k, u), v, tip: `${lab}: ${m === 'net' || m === 'avg' ? f.money(v) : (+v.toFixed(1)) + (m === 'visits' ? '회' : '개')}\n영수증 ${rs.length}장` }; }), fmt: fm, h: 270, w: W.full, label: lab + ' 추이',
      xl: u === 'm' ? (d, i) => d.key.endsWith('-01') ? d.key.slice(0, 4) : null : undefined, bw: u === 'y' ? 56 : 34 });
    const ctl = seg('spendUnit', [['m', '월'], ['q', '분기'], ['y', '연']]) + ' ' + seg('spendMetric', [['net', '결제액'], ['visits', '방문 수'], ['avg', '회당 결제'], ['items', '품목 수']]);
    const sp_ = per.length > 36 ? periods(F.R, 'q') : per, su = per.length > 36 ? 'q' : u;
    const fr = C.stack({ cats: sp_.map(([k]) => plabel(k, su)), series: [
      { name: '신선(면세)', cls: 'c3', vals: sp_.map(([, rs]) => sum(rs.flatMap(r => r.items).filter(i => i.tf), i => i.net)) },
      { name: '가공·공산품', cls: '', vals: sp_.map(([, rs]) => sum(rs.flatMap(r => r.items).filter(i => !i.tf), i => i.net)) }], fmt: f.ax, h: 250, w: W.half, label: '신선과 가공 지출',
      xl: su === 'm' ? (c, i) => sp_[i][0].endsWith('-01') ? sp_[i][0].slice(0, 4) : null : undefined });
    const bins = [[0, 1e4, '1만 미만'], [1e4, 2e4, '1~2만'], [2e4, 3e4, '2~3만'], [3e4, 4e4, '3~4만'], [4e4, 5e4, '4~5만'], [5e4, 7e4, '5~7만'], [7e4, 1e5, '7~10만'], [1e5, 1e12, '10만 이상']];
    const hist = C.bars({ data: bins.map(([a, b, l]) => { const n = F.R.filter(r => r.net >= a && r.net < b).length; return { label: l, v: n, tip: `영수증 ${n}장 (${(n / F.R.length * 100).toFixed(0)}%)` }; }), fmt: v => v, h: 250, w: W.half, bw: 40, label: '결제 금액대별 영수증 수', labelAt: () => true });
    const yrs = periods(F.R, 'y').filter(([, rs]) => rs.length);
    const rows = yrs.map(([y, rs]) => { const k = kpis(rs), its = rs.flatMap(r => r.items), fr_ = sum(its.filter(i => i.tf), i => i.net) / (sum(its, i => i.net) || 1);
      return `<tr><td>${y}</td><td class="n">${rs.length}</td><td class="n">${f.man(k.net)}</td><td class="n">${f.man(k.net / monthsOf(y))}</td><td class="n">${f.man(k.avg)}</td><td class="n">${k.items.toFixed(1)}</td><td class="n">${f.pct(k.rate)}</td><td class="n">${f.pct(k.regular, 0)}</td><td class="n">${f.pct(fr_, 0)}</td></tr>`; }).join('');
    const tbl = `<div class="tw"><table><thead><tr><th>연도</th><th class="n">방문</th><th class="n">총 결제</th><th class="n">월평균</th><th class="n">회당 결제</th><th class="n">품목 수</th><th class="n">할인율</th><th class="n">정가 구매</th><th class="n">신선 비중</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    return card(lab + ' 추이', `${presetLabel()} · 막대 위에 올리면 자세히 나와요`, main, `<div style="display:flex;gap:8px;flex-wrap:wrap">${ctl}</div>`) +
      `<div class="g2">${card('신선과 가공의 지출', '면세(농·축·수산) 표시가 있는 품목을 신선으로 봤어요' + (su === 'q' ? ' · 분기 단위' : ''), fr)}${card('한 번에 얼마나 쓰나', '결제 금액대별 영수증 수', hist)}</div>` + card('연도별 요약', '월평균은 데이터가 걸쳐 있는 개월 수로 나눴어요(2020년 2개월, 2026년 10개월)', tbl);
  }

  /* ───────── 화면: 품목 ───────── */
  function itemRows(F) {
    const q = S.ui.itemQ.trim().toLowerCase();
    let st = prodStats(F.I);
    if (q) st = st.filter(s => s.p.name.toLowerCase().includes(q));
    if (S.ui.itemTf === 'fresh') st = st.filter(s => s.fresh); else if (S.ui.itemTf === 'proc') st = st.filter(s => !s.fresh);
    const k = S.ui.itemSort, d = S.ui.itemDir;
    const key = { name: s => s.p.name, cnt: s => s.cnt, qty: s => s.qty, spend: s => s.spend, avg: s => s.avg, dshare: s => s.dshare, last: s => s.last }[k];
    st.sort((a, b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * d || b.spend - a.spend; });
    return st;
  }
  function itemsTable(F) {
    const st = itemRows(F), lim = S.ui.itemLimit, shown = st.slice(0, lim);
    const th = (k, l, n) => `<th class="${n ? 'n' : ''}" data-sort="item:${k}" aria-sort="${S.ui.itemSort === k ? (S.ui.itemDir > 0 ? 'ascending' : 'descending') : 'none'}">${l}<span class="ar">${S.ui.itemSort === k ? (S.ui.itemDir > 0 ? '▲' : '▼') : ''}</span></th>`;
    const tot = { cnt: new Set(st.flatMap(s => [...s.recs])).size, qty: sum(st, s => s.qty), spend: sum(st, s => s.spend) };
    const body = shown.map(s => `<tr ${rowOf(s.p)} tabindex="0"><td><div class="nm">${esc(s.p.name)}</div></td><td class="n">${s.cnt}</td><td class="n">${s.qty}</td><td class="n">${f.won(s.spend)}</td><td class="n">${f.won(s.avg)}</td><td class="n">${f.pct(s.dshare, 0)}</td><td>${s.last}</td></tr>`).join('');
    return `<p class="muted" style="font-size:13px;margin:0 0 10px">${st.length}개 상품${S.ui.itemQ ? ` · 검색 결과 합계: 영수증 ${tot.cnt}장 · ${tot.qty}개 · ${f.won(tot.spend)}` : ''}</p>` +
      (st.length ? `<div class="tw"><table><thead><tr>${th('name', '상품')}${th('cnt', '구매 횟수', 1)}${th('qty', '수량', 1)}${th('spend', '총 지출', 1)}${th('avg', '평균 낸 가격', 1)}${th('dshare', '할인받은 비중', 1)}${th('last', '마지막 구매')}</tr></thead><tbody>${body}</tbody></table></div>` +
        (st.length > lim ? `<div class="more"><button class="btn" data-more="item">더 보기 (${Math.min(40, st.length - lim)}개)</button></div>` : '') : empty('검색 결과가 없어요.'));
  }
  function vItems(F) {
    if (!F.R.length) return empty();
    const st = prodStats(F.I), rk = S.ui.itemRank, top = [...st].sort((a, b) => rk === 'spend' ? b.spend - a.spend : b.cnt - a.cnt || b.spend - a.spend).slice(0, 10);
    const hb = C.hbars(top.map(s => ({ label: s.p.name, sub: rk === 'spend' ? `${s.cnt}번 구매` : `총 ${f.man(s.spend)}`, v: rk === 'spend' ? s.spend : s.cnt, attr: rowOf(s.p) })), rk === 'spend' ? f.man : v => v + '번');
    const tb = `<div class="toolbar"><label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><span class="sr">상품 검색</span><input data-search="itemQ" type="search" placeholder="상품 이름으로 검색 (예: 바지락)" value="${esc(S.ui.itemQ)}"></label>${seg('itemTf', [['all', '전체'], ['fresh', '신선'], ['proc', '가공·공산품']])}</div>`;
    return card('상위 10개 품목', '눌러서 가격 이력 보기', hb, seg('itemRank', [['spend', '지출 순'], ['cnt', '횟수 순']])) +
      card('품목 탐색', '열 제목을 누르면 정렬돼요. 같은 상품명은 한 상품으로 묶었어요.', tb + `<div id="itemsTbl">${itemsTable(F)}</div>`);
  }

  /* ───────── 화면: 가격·물가 ───────── */
  let _pidx = null;
  function priceIndex() {
    if (_pidx) return _pidx;
    const pl = new Map(), pn = new Map();
    I.forEach(it => { if (!it.p.pk || it.qty <= 0 || it.r.y < 2021 || !it.unit) return;
      const k = it.p.i; ((pl.get(k) || pl.set(k, new Map()).get(k)).get(it.r.y) || (pl.get(k).set(it.r.y, []), pl.get(k).get(it.r.y))).push(it.unit);
      ((pn.get(k) || pn.set(k, new Map()).get(k)).get(it.r.y) || (pn.get(k).set(it.r.y, []), pn.get(k).get(it.r.y))).push(it.net / it.qty); });
    const med = m => { const o = new Map(); m.forEach((ys, k) => { const z = new Map(); ys.forEach((a, y) => z.set(y, median(a))); o.set(k, z); }); return o; };
    const L = med(pl), N = med(pn), years = []; for (let y = 2021; y <= +END.slice(0, 4); y++) years.push(y);
    const chain = M => { const idx = { 2021: 100 }, nn = {}; for (let y = 2022; y <= years[years.length - 1]; y++) { const both = [...M.values()].filter(z => z.has(y - 1) && z.has(y)); nn[y] = both.length; if (both.length >= 8) idx[y] = idx[y - 1] * Math.exp(both.reduce((s, z) => s + Math.log(z.get(y) / z.get(y - 1)), 0) / both.length); else break; } return [idx, nn]; };
    const [il, nl] = chain(L), [in_, nn_] = chain(N);
    const rise = []; L.forEach((z, k) => { const ys = [...z.keys()].sort(); if (ys.length >= 2 && ys[ys.length - 1] - ys[0] >= 2) { const n = P[k].its.filter(i => i.qty > 0).length; if (n >= 3) rise.push({ p: P[k], y0: ys[0], y1: ys[ys.length - 1], a: z.get(ys[0]), b: z.get(ys[ys.length - 1]), n }); } });
    rise.forEach(r => r.d = r.b / r.a - 1);
    return _pidx = { years, il, in_, nl, rise: rise.sort((a, b) => b.d - a.d) };
  }
  function vPrices() {
    const X = priceIndex(), ys = Object.keys(X.il).map(Number);
    const ch = C.lines({ xs: ys, series: [{ name: '정가 기준', short: '정가', c: '--s2', v: ys.map(y => +X.il[y].toFixed(1)) }, { name: '내가 낸 가격', short: '낸 가격', c: '--s1', v: ys.map(y => X.in_[y] === undefined ? null : +X.in_[y].toFixed(1)) }],
      fmt: v => v.toFixed(1), ymin: 95, ymax: Math.ceil((Math.max(...Object.values(X.il)) + 4) / 5) * 5, h: 290, w: W.full, rm: 96, label: '내 장바구니 물가 지수' });
    const last = ys[ys.length - 1], gap = (X.il[last] - 100) - ((X.in_[last] || 100) - 100);
    const mk = r => `<tr ${rowOf(r.p)} tabindex="0"><td><div class="nm">${esc(r.p.name)}</div></td><td class="n">${f.won(r.a)} → ${f.won(r.b)}<br><span class="muted" style="font-size:11.5px">${r.y0} → ${r.y1}년 · ${r.n}번 구매</span></td><td class="n"><b>${r.d >= 0 ? '+' : ''}${(r.d * 100).toFixed(0)}%</b></td></tr>`;
    const tb = k => `<div class="tw"><table><thead><tr><th>상품</th><th class="n">정가 변화</th><th class="n">인상률</th></tr></thead><tbody>${k.map(mk).join('')}</tbody></table></div>`;
    const yoy = ys.slice(1).map(y => `<tr><td>${y - 1} → ${y}</td><td class="n">${((X.il[y] / X.il[y - 1] - 1) * 100).toFixed(1)}%</td><td class="n">${X.in_[y] === undefined || X.in_[y - 1] === undefined ? '-' : ((X.in_[y] / X.in_[y - 1] - 1) * 100).toFixed(1) + '%'}</td><td class="n">${X.nl[y]}개</td></tr>`).join('');
    return `<div class="kpis">${kpi('정가 물가(2021 = 100)', (X.il[last]).toFixed(1), `<span>${last}년 기준 · 연평균 +${((Math.pow(X.il[last] / 100, 1 / (last - 2021)) - 1) * 100).toFixed(1)}%</span>`)}${kpi('내가 낸 가격', (X.in_[last] || 100).toFixed(1), `<span>할인 반영 후</span>`)}${kpi('할인이 상쇄한 인상분', `${(gap / (X.il[last] - 100) * 100).toFixed(0)}<small>%</small>`, `<span>정가 인상분 중 덜 낸 몫</span>`)}</div>` +
      card('같은 상품의 가격 지수', `포장상품(바코드 88…) 중 이어서 비교할 수 있는 상품만 사용 · 상품명 기준이라 리포트(바코드 기준)와 소수점 차이가 있어요 · 연도별 비교 표본 ${Math.min(...Object.values(X.nl).filter(Boolean))}~${Math.max(...Object.values(X.nl))}개 · 기간 필터와 무관하게 전체 기간`, ch) +
      `<div class="g2">${card('정가가 많이 오른 상품', '구매 3회 이상, 2년 이상 간격 · 눌러서 이력 보기', tb(X.rise.slice(0, 8)))}${card('연도별 인상률', '정가와 내가 낸 가격', `<div class="tw"><table><thead><tr><th>기간</th><th class="n">정가</th><th class="n">낸 가격</th><th class="n">비교 상품</th></tr></thead><tbody>${yoy}</tbody></table></div>`)}</div>`;
  }

  /* ───────── 화면: 할인·쿠폰 ───────── */
  function waitValue(its) {
    const m = new Map();
    its.filter(i => i.qty > 0).forEach(i => { (m.get(i.p.i) || m.set(i.p.i, []).get(i.p.i)).push(i); });
    const out = [];
    m.forEach((ls, k) => { const d = ls.filter(i => i.disc > 0), n = ls.filter(i => !i.disc);
      if (ls.length >= 6 && d.length >= 2 && n.length >= 2) { const ad = sum(d, i => i.net) / sum(d, i => i.qty), an = sum(n, i => i.net) / sum(n, i => i.qty);
        out.push({ p: P[k], v: Math.max(0, an - ad) * sum(n, i => i.qty), an, ad, nn: n.length, nd: d.length }); } });
    return out.sort((a, b) => b.v - a.v);
  }
  function vDiscounts(F) {
    if (!F.R.length) return empty();
    const u = S.ui.discUnit, per = periods(F.R, u).filter(([, rs]) => rs.length);
    const ln = C.lines({ xs: per.map(([k]) => plabel(k, u)), series: [
      { name: '정가 대비 할인율', short: '할인율', c: '--s1', v: per.map(([, rs]) => +(kpis(rs).rate * 100).toFixed(1)) },
      { name: '정가로 산 금액 비중', short: '정가 구매', c: '--s3', v: per.map(([, rs]) => +(kpis(rs).regular * 100).toFixed(1)) }],
      fmt: v => v.toFixed(0) + '%', ymax: 100, h: 280, w: W.full, rm: 92, label: '할인 의존도 추이', extra: i => '영수증 ' + per[i][1].length + '장' });
    const T = D.types.map(() => ({ amt: 0, n: 0 }));
    F.I.filter(i => i.ty >= 0).forEach(i => { T[i.ty].amt += i.disc; T[i.ty].n++; });
    const rec = { amt: sum(F.R, r => r.coupon), n: F.R.filter(r => r.coupon > 0).length };
    const rows = D.types.map((t, i) => ({ label: t, amt: T[i].amt, n: T[i].n })).concat([{ label: '영수증 쿠폰', amt: rec.amt, n: rec.n }]).filter(r => r.n).sort((a, b) => b.amt - a.amt);
    const tot = sum(rows, r => r.amt);
    const hb = C.hbars(rows.map(r => ({ label: r.label, sub: `${r.n}건 · ${(r.amt / tot * 100).toFixed(0)}%`, v: r.amt })), f.man);
    const ext = rows.filter(r => r.label === '정부 지원' || r.label === '카드 행사').reduce((a, r) => a + r.amt, 0);
    const wv = waitValue(F.I).slice(0, 8);
    const hw = wv.length ? C.hbars(wv.map(w => ({ label: w.p.name, sub: `정가 ${w.nn}번(평균 ${f.won(w.an)}) · 할인 ${w.nd}번(${f.won(w.ad)})`, v: w.v, attr: rowOf(w.p), color: '--s2' })), f.man) : empty('비교할 만큼 반복해서 산 품목이 없어요.');
    const cb = [[0, 2e4, '2만 미만'], [2e4, 4e4, '2~4만'], [4e4, 6e4, '4~6만'], [6e4, 1e5, '6~10만'], [1e5, 1e12, '10만 이상']];
    const cp = C.bars({ data: cb.map(([a, b, l]) => { const rs = F.R.filter(r => r.gross >= a && r.gross < b), c = rs.filter(r => r.coupon > 0).length; return { label: l, v: rs.length ? c / rs.length * 100 : 0, tip: `쿠폰 사용 ${c}/${rs.length}장`, cls: 'alt' }; }), fmt: v => v.toFixed(0) + '%', ymax: 100, h: 240, w: 560, bw: 44, labelAt: () => true, label: '정가 합계 구간별 쿠폰 사용 비율' });
    const cw = F.R.filter(r => r.coupon > 0), cn = F.R.filter(r => !r.coupon);
    const mini = cw.length ? `<div class="mini" style="grid-template-columns:repeat(2,minmax(0,1fr))"><div><b>${cw.length}장</b><span>쿠폰 쓴 영수증</span></div><div><b>${f.won(sum(cw, r => r.coupon))}</b><span>쿠폰 합계</span></div><div><b>${f.won(sum(cw, r => r.coupon) / cw.length)}</b><span>평균 쿠폰액</span></div><div><b>${f.man(sum(cw, r => r.net) / cw.length)}</b><span>쓴 날 평균 결제${cn.length ? ` (안 쓴 날 ${f.man(sum(cn, r => r.net) / cn.length)})` : ''}</span></div></div><p class="muted" style="font-size:13px;margin-top:12px">쿠폰이 큰 장보기를 만든 건지, 큰 장보기에 쿠폰을 쓴 건지는 영수증만으로는 구분할 수 없어요. 영수증에는 쿠폰 조건도 나오지 않아요.</p>` : '';
    return card('할인 의존도', '정가 대비 할인율과 정가로 산 금액 비중 · 마지막 기간은 일부만 포함될 수 있어요', ln, seg('discUnit', [['m', '월'], ['q', '분기'], ['y', '연']])) +
      `<div class="g2">${card('어떤 할인이었나', `총 ${f.man(tot)} · 외부 재원(정부 지원+카드)은 ${tot ? (ext / tot * 100).toFixed(0) : 0}%`, hb)}${card('기다리면 싸지는 품목', '정가로 산 횟수 × (정가 구매가 − 할인 구매가) · 눌러서 이력 보기', hw)}</div>` +
      card('쿠폰', cw.length ? '정가 합계가 클수록 쿠폰을 더 자주 썼어요' : '이 기간에는 영수증 쿠폰을 쓰지 않았어요', cw.length ? `<div class="g-main"><div>${cp}</div><div>${mini}</div></div>` : '');
  }

  /* ───────── 화면: 방문 패턴 ───────── */
  function vVisits(F) {
    if (!F.R.length) return empty();
    const m = S.ui.heatMetric, cell = (w, b) => F.R.filter(r => r.wd === w && blk(r.h) === b);
    const val = rs => m === 'n' ? rs.length : !rs.length ? 0 : m === 'avg' ? sum(rs, r => r.net) / rs.length : (sum(rs, r => r.gross) ? (sum(rs, r => r.idisc + r.coupon) / sum(rs, r => r.gross)) * 100 : 0);
    const v = WD.map((_, w) => BLK.map((_, b) => { const rs = cell(w, b); return rs.length >= (m === 'n' ? 0 : 3) ? val(rs) : 0; }));
    const hm = C.heat({ rows: WD, cols: BLK, v, label: '요일과 시간대별 방문', tip: (i, j) => { const rs = cell(i, j); return `${WD[i]}요일 ${BLK[j]}\n방문 ${rs.length}회` + (rs.length ? `\n평균 결제 ${f.money(sum(rs, r => r.net) / rs.length)}\n할인율 ${(sum(rs, r => r.gross) ? (sum(rs, r => r.idisc + r.coupon) / sum(rs, r => r.gross)) * 100 : 0).toFixed(1)}%` : ''); } });
    const hmNote = m === 'n' ? '' : '<p class="muted" style="font-size:12.5px;margin-top:6px">표본이 3회 미만인 칸은 비워뒀어요.</p>';
    const by = {}; F.R.forEach(r => { const o = by[r.date] || (by[r.date] = { v: 0, n: 0 }); o.v += r.net; o.n++; });
    const vals = {}; Object.entries(by).forEach(([d, o]) => vals[d] = { v: o.v, tip: `${o.n}번 방문 · ${f.money(o.v)}` });
    const lvl = v => v <= 15000 ? 1 : v <= 30000 ? 2 : v <= 50000 ? 3 : v <= 80000 ? 4 : 5;
    const ys = [...new Set(F.R.map(r => r.y))];
    const cal = ys.map(y => C.calendar({ year: y, values: vals, level: lvl, min: START, max: END })).join('') + '<div class="legend scale"><span>적음</span>' + [1, 2, 3, 4, 5].map(k => `<i class="h${k}"></i>`).join('') + '<span>많음 (하루 결제액 1.5만 · 3만 · 5만 · 8만원 기준)</span></div>';
    const gaps = []; for (let i = 1; i < F.R.length; i++) gaps.push(dnum(F.R[i].date) - dnum(F.R[i - 1].date));
    const gb = [[0, 0, '당일'], [1, 1, '1'], [2, 2, '2'], [3, 3, '3'], [4, 4, '4'], [5, 6, '5~6'], [7, 9, '7~9'], [10, 14, '10~14'], [15, 29, '15~29'], [30, 1e6, '30+']];
    const gh = C.bars({ data: gb.map(([a, b, l]) => { const n = gaps.filter(g => g >= a && g <= b).length; return { label: l, v: n, tip: `${n}번 (${gaps.length ? (n / gaps.length * 100).toFixed(0) : 0}%)` }; }), fmt: v => v, h: 240, w: W.half, bw: 30, every: 1, label: '방문 간격 분포', labelAt: () => true });
    const yrs = periods(F.R, 'y').filter(([, rs]) => rs.length);
    const ch = C.stack({ cats: yrs.map(([y]) => y), series: [{ name: '유인 계산대', cls: '', vals: yrs.map(([, rs]) => rs.filter(r => !r.chan).length) }, { name: '셀프 계산대', cls: 'alt', vals: yrs.map(([, rs]) => rs.filter(r => r.chan).length) }], fmt: v => v, h: 250, w: 600, bw: 52, label: '계산대별 방문' });
    const cs = F.R.filter(r => r.chan), cu = F.R.filter(r => !r.chan);
    const hrs = [...Array(15)].map((_, k) => k + 9), hh = C.bars({ data: hrs.map(h => { const n = F.R.filter(r => r.h === h).length; return { label: h + '시', v: n, tip: `${h}시대 ${n}회` }; }), fmt: v => v, h: 240, w: W.half, bw: 20, label: '시각별 방문' });
    const gl = gaps.length ? gaps.filter(g => g <= 7).length / gaps.length : 0;
    const chBody = cs.length ? `<div class="g-main"><div>${ch}</div><div><div class="mini" style="grid-template-columns:repeat(2,minmax(0,1fr))"><div><b>${cs.length}회</b><span>셀프 계산대</span></div><div><b>${cu.length}회</b><span>유인 계산대</span></div><div><b>${f.man(sum(cs, r => r.net) / cs.length)}</b><span>셀프 평균 결제</span></div><div><b>${cu.length ? f.man(sum(cu, r => r.net) / cu.length) : '-'}</b><span>유인 평균 결제</span></div></div><p class="muted" style="font-size:13px;margin-top:12px">계산대 구분은 POS 기계번호 대역으로 추정한 값이에요.</p></div></div>` : '<p class="muted">이 조건에서는 셀프 계산대를 쓴 기록이 없어요.</p>';
    return card('요일과 시간대', presetLabel(), hm + hmNote, seg('heatMetric', [['n', '방문 수'], ['avg', '평균 결제'], ['rate', '할인율']])) +
      card('방문 달력', '하루에 두 번 간 날은 합쳐서 표시해요. 색이 진할수록 그날 결제액이 커요.', cal) +
      `<div class="g2">${card('방문 간격', `직전 방문과의 간격(일) · 일주일 안에 다시 간 비율 ${(gl * 100).toFixed(0)}%`, gh)}${card('시각별 방문', '9시~23시', hh)}</div>` +
      card('계산대', '연도별 방문 횟수', chBody);
  }

  /* ───────── 화면: 포인트 ───────── */
  function vPoints(F) {
    const rs = F.Rb.filter(r => r.pt >= 0);
    if (!rs.length) return empty('포인트 정보가 있는 영수증이 없어요.');
    const pts = rs.map(r => ({ t: r.ts, y: r.pt, tip: [r.date, `누계 ${f.n(r.pt)}P`, r.pe >= 0 ? `이번 적립 ${f.n(r.pe)}P` : ''] }));
    const drops = []; for (let i = 1; i < rs.length; i++) if (rs[i - 1].pt - rs[i].pt >= 2000) drops.push([rs[i].date, rs[i - 1].pt, rs[i].pt, rs[i].i]);
    const earned = sum(rs.filter(r => r.pe >= 0), r => r.pe), base = sum(rs.filter(r => r.pe >= 0), r => r.net);
    const vs = rs.map(r => r.pt).sort((a, b) => a - b), q95 = vs[Math.floor(vs.length * 0.95)], ymaxP = C.nice(Math.max(q95 * 1.4, 1500)), peak = rs.reduce((a, r) => r.pt > a.pt ? r : a);
    const ch = C.time({ series: [{ name: '누계 포인트', c: '--s1', pts, line: true, step: true, dots: rs.length < 60, r: 3.2 }], fmt: v => v >= 1e4 ? (v / 1e4) + '만' : v.toLocaleString('ko-KR'), h: 290, w: W.full, ymax: ymaxP, label: '누계 포인트 잔액' }) +
      (peak.pt > ymaxP ? `<p class="muted" style="font-size:12.5px;margin-top:6px">※ 최고 ${f.n(peak.pt)}P(${peak.date})는 눈금 범위를 넘어서 위쪽 끝에 붙여 그렸어요. 마우스를 올리면 실제 값이 나와요.</p>` : '');
    const tb = drops.length ? `<div class="tw"><table><thead><tr><th>날짜</th><th class="n">직전 잔액</th><th class="n">직후 잔액</th><th class="n">감소</th><th></th></tr></thead><tbody>${drops.map(d => `<tr data-open-receipt="${d[3]}" tabindex="0"><td>${d[0]}</td><td class="n">${f.n(d[1])}P</td><td class="n">${f.n(d[2])}P</td><td class="n">−${f.n(d[1] - d[2])}P</td><td class="muted">영수증 보기 ›</td></tr>`).join('')}</tbody></table></div>` : '<p class="muted">이 기간에는 2,000P 이상 줄어든 적이 없어요.</p>';
    return `<div class="kpis">${kpi('가장 최근 누계', f.n(rs[rs.length - 1].pt) + '<small>P</small>', `<span>${rs[rs.length - 1].date} 기준</span>`)}${kpi('적립한 포인트', f.n(earned) + '<small>P</small>', `<span>선택 기간 합계</span>`)}${kpi('적립률', f.pct(base ? earned / base : 0, 2), `<span>결제액 대비</span>`)}${kpi('크게 줄어든 횟수', drops.length + '<small>번</small>', `<span>2,000P 이상 감소</span>`)}</div>` +
      card('누계 포인트 잔액', '영수증에 찍힌 누계(가용 포함) 포인트 · 잔액 계산이 이어지도록 고액 영수증 제외 필터는 적용하지 않았어요', ch) + card('잔액이 크게 줄어든 때', '포인트나 e머니로 결제했을 가능성이 커요. 눌러서 그날 영수증을 볼 수 있어요.', tb);
  }

  /* ───────── 화면: 영수증 ───────── */
  function rcRows(F) {
    const q = S.ui.rcQ.trim().toLowerCase(); let rs = F.R.slice();
    if (S.ui.rcFilter === 'coupon') rs = rs.filter(r => r.coupon > 0); else if (S.ui.rcFilter === 'flag') rs = rs.filter(r => r.flag); else if (S.ui.rcFilter === 'ret') rs = rs.filter(r => r.items.some(i => i.qty < 0));
    if (q) rs = rs.filter(r => r.date.includes(q) || r.items.some(i => i.p.name.toLowerCase().includes(q)));
    const key = { date: r => r.ts, n: r => r.n, gross: r => r.gross, disc: r => r.idisc + r.coupon, net: r => r.net, rate: r => r.gross > 0 ? (r.idisc + r.coupon) / r.gross : 0 }[S.ui.rcSort], d = S.ui.rcDir;
    return rs.sort((a, b) => (key(a) - key(b)) * d);
  }
  function rcTable(F) {
    const rs = rcRows(F), lim = S.ui.rcLimit, th = (k, l, n) => `<th class="${n ? 'n' : ''}" data-sort="rc:${k}" aria-sort="${S.ui.rcSort === k ? (S.ui.rcDir > 0 ? 'ascending' : 'descending') : 'none'}">${l}<span class="ar">${S.ui.rcSort === k ? (S.ui.rcDir > 0 ? '▲' : '▼') : ''}</span></th>`;
    const body = rs.slice(0, lim).map(r => `<tr data-open-receipt="${r.i}" tabindex="0"><td>${r.date} <span class="muted">${r.time} · ${WD[r.wd]}</span></td><td>${r.chan ? '셀프' : '유인'}</td><td class="n">${r.n}</td><td class="n">${f.won(r.gross)}</td><td class="n">${r.idisc + r.coupon ? '−' + f.won(r.idisc + r.coupon) : '-'}</td><td class="n"><b>${f.won(r.net)}</b></td><td class="n">${r.gross > 0 ? f.pct((r.idisc + r.coupon) / r.gross, 0) : '-'}</td><td>${r.coupon ? '<span class="badge">쿠폰</span>' : ''}${r.flag ? '<span class="badge warn">자동 보정</span>' : ''}</td></tr>`).join('');
    return `<p class="muted" style="font-size:13px;margin:0 0 10px">${rs.length}장 · 합계 ${f.won(sum(rs, r => r.net))}</p>` + (rs.length ? `<div class="tw"><table><thead><tr>${th('date', '날짜')}<th>계산대</th>${th('n', '품목', 1)}${th('gross', '정가 합계', 1)}${th('disc', '할인', 1)}${th('net', '결제', 1)}${th('rate', '할인율', 1)}<th></th></tr></thead><tbody>${body}</tbody></table></div>` + (rs.length > lim ? `<div class="more"><button class="btn" data-more="rc">더 보기 (${Math.min(60, rs.length - lim)}장)</button></div>` : '') : empty('조건에 맞는 영수증이 없어요.'));
  }
  function vReceipts(F) {
    if (!F.R.length) return empty();
    const tb = `<div class="toolbar"><label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><span class="sr">영수증 검색</span><input data-search="rcQ" type="search" placeholder="날짜(2025-03) 또는 상품 이름" value="${esc(S.ui.rcQ)}"></label>${seg('rcFilter', [['all', '전체'], ['coupon', '쿠폰 사용'], ['ret', '반품 포함'], ['flag', '자동 보정 포함']])}</div>`;
    return card('영수증 목록', '한 줄을 누르면 영수증 내용이 열려요', tb + `<div id="rcTbl">${rcTable(F)}</div>`);
  }

  /* ───────── 상세 서랍 ───────── */
  const stack = []; let cur = null;
  function openDrawer(kind, id, push) {
    if (push && cur) stack.push(cur); cur = { kind, id };
    const el = $('#drawer'); el.innerHTML = kind === 'p' ? productDrawer(P[id]) : receiptDrawer(R[id]);
    document.body.classList.add('open'); el.setAttribute('aria-hidden', 'false'); $('.dr-b', el).scrollTop = 0; $('.x', el).focus({ preventScroll: true });
  }
  function closeDrawer() { document.body.classList.remove('open'); $('#drawer').setAttribute('aria-hidden', 'true'); stack.length = 0; cur = null; }
  const dh = (title, sub, back) => `<div class="dr-h"><div>${back ? '<button class="btn" data-back style="margin-bottom:8px">← 뒤로</button>' : ''}<h2 id="drTitle">${title}</h2><p>${sub}</p></div><button class="x" data-close aria-label="닫기">✕</button></div>`;
  function productDrawer(p) {
    const ls = p.its.filter(i => i.qty > 0).sort((a, b) => a.r.ts - b.r.ts), all = p.its;
    const cnt = new Set(ls.map(i => i.r.i)).size, qty = sum(ls, i => i.qty), spend = sum(all, i => i.net), avg = sum(ls, i => i.net) / qty;
    const unitNet = ls.map(i => i.net / i.qty), dis = ls.filter(i => i.disc > 0).length;
    const pts = ls.map(i => ({ t: i.r.ts, y: i.net / i.qty, alt: i.disc > 0 ? '--s2' : '--s1', tip: [i.r.date, `낸 가격 ${f.won(i.net / i.qty)}${i.qty > 1 ? ` (${i.qty}개)` : ''}`, i.unit ? `정가 ${f.won(i.unit)}` : '', i.disc > 0 ? `할인: ${i.lb || '라벨 불명'} −${f.won(i.disc)}` : '정가로 구매'] }));
    const lp = ls.filter(i => i.unit).map(i => ({ t: i.r.ts, y: i.unit }));
    const ch = C.time({ series: [{ name: '정가', c: '--t3', pts: lp, line: true, dots: false, step: true }, { name: '낸 가격', c: '--s1', pts, line: false }], legend: [{ name: '정가로 산 날', c: '--s1' }, { name: '할인받은 날', c: '--s2' }, { name: '정가 추이', c: '--t3' }], fmt: f.ax, h: 250, w: 560, label: p.name + ' 가격 이력', ymax: C.nice(Math.max(...lp.map(x => x.y), ...unitNet) * 1.1) });
    let season = '';
    if (ls.length >= 8) {
      const mm = [...Array(12)].map((_, k) => { const a = ls.filter(i => i.r.m === k + 1).map(i => i.net / i.qty); return { label: (k + 1) + '월', v: a.length ? median(a) : 0, tip: a.length ? `중앙 ${f.won(median(a))} · ${a.length}번` : '구매 없음' }; });
      season = `<section><h3 style="font-size:15px;margin:0 0 6px">월별 낸 가격(중앙값)</h3>${C.bars({ data: mm, fmt: f.ax, h: 190, w: 560, bw: 22, label: '월별 낸 가격' })}</section>`;
    }
    const recent = ls.slice(-10).reverse().map(i => `<tr data-open-receipt="${i.r.i}" tabindex="0"><td>${i.r.date}</td><td class="n">${i.qty}</td><td class="n">${f.won(i.net / i.qty)}</td><td>${i.disc > 0 ? esc(i.lb || '할인') + ' <span class="muted">−' + f.won(i.disc) + '</span>' : '<span class="muted">정가</span>'}</td></tr>`).join('');
    return dh(esc(p.name), `${ls[0].r.date} ~ ${ls[ls.length - 1].r.date} · 영수증 ${cnt}장`, stack.length) + `<div class="dr-b"><div class="mini"><div><b>${cnt}번</b><span>구매 횟수</span></div><div><b>${qty}개</b><span>총 수량</span></div><div><b>${f.won(spend)}</b><span>총 지출</span></div><div><b>${f.won(avg)}</b><span>평균 낸 가격</span></div><div><b>${f.won(Math.min(...unitNet))}</b><span>가장 싸게 산 가격</span></div><div><b>${f.pct(1 - dis / ls.length, 0)}</b><span>정가로 산 비중</span></div></div>` +
      `<section><h3 style="font-size:15px;margin:0 0 6px">가격 이력</h3>${ch}</section>${season}<section><h3 style="font-size:15px;margin:0 0 6px">최근 구매</h3><div class="tw"><table><thead><tr><th>날짜</th><th class="n">수량</th><th class="n">낸 가격(개당)</th><th>할인</th></tr></thead><tbody>${recent}</tbody></table></div></section></div>`;
  }
  function receiptDrawer(r) {
    const dsum = r.idisc + r.coupon;
    const rows = r.items.map(i => `<tr data-open-product="${i.p.i}" data-push="1" tabindex="0"><td><div class="nm">${esc(i.p.name)}${i.qty < 0 ? '<span class="badge warn">반품</span>' : ''}${i.tf ? '<span class="badge ok">신선</span>' : ''}</div></td><td class="n">${f.won(i.unit)}</td><td class="n">${i.qty}</td><td class="n">${f.won(i.amount)}</td></tr>` +
      (i.disc ? `<tr class="rc"><td class="disc" colspan="3">${esc(i.lb || '할인')}</td><td class="n neg">${i.disc > 0 ? '−' : '+'}${f.won(Math.abs(i.disc))}</td></tr>` : '')).join('');
    return dh(`${r.date} ${r.time}`, `${WD[r.wd]}요일 · ${r.chan ? '셀프 계산대' : '유인 계산대'}(추정) · 품목 ${r.n}개 ${r.flag ? '<span class="badge warn">자동 보정 포함</span>' : ''}`, stack.length) +
      `<div class="dr-b"><div class="mini"><div><b>${f.won(r.gross)}</b><span>정가 합계</span></div><div><b>${dsum ? '−' + f.won(dsum) : '없음'}</b><span>할인${r.coupon ? '(쿠폰 ' + f.won(r.coupon) + ' 포함)' : ''}</span></div><div><b>${f.won(r.net)}</b><span>결제</span></div></div>` +
      `<div class="tw"><table class="rc"><thead><tr><th>상품</th><th class="n">단가</th><th class="n">수량</th><th class="n">금액</th></tr></thead><tbody>${rows}</tbody></table></div><p class="muted" style="font-size:12.5px">영수증 번호 ${esc(r.id)} · 상품명은 영수증 인쇄 글자를 OCR로 읽은 것이라 일부가 다를 수 있어요.</p></div>`;
  }

  /* ───────── 렌더 ───────── */
  const VIEWFN = { overview: vOverview, spend: vSpend, items: vItems, prices: vPrices, discounts: vDiscounts, visits: vVisits, points: vPoints, receipts: vReceipts };
  let curF = null;
  function renderFilters() {
    const chips = [['all', '전체'], ['last12', '최근 12개월'], ...YEARS.map(y => [String(y), y + '년'])];
    const showC = S.custom || S.preset === 'custom', nb = R.filter(r => r.net >= BIG).length;
    $('#filters').innerHTML = `<div class="chips" role="group" aria-label="기간">${chips.map(c => `<button class="chip" data-preset="${c[0]}" aria-pressed="${S.preset === c[0]}">${c[1]}</button>`).join('')}<button class="chip ghost" data-toggle="custom" aria-pressed="${showC}">직접 지정</button></div>` +
      (showC ? `<label class="field"><input type="date" id="from" min="${START}" max="${END}" value="${S.from}" aria-label="시작일"> ~ <input type="date" id="to" min="${START}" max="${END}" value="${S.to}" aria-label="종료일"></label>` : '') +
      `<div class="faux"><label class="field">계산대<select id="chan" aria-label="계산대"><option value="all">전체</option><option value="0">유인</option><option value="1">셀프</option></select></label>` +
      `<button class="chip" data-toggle="big" aria-pressed="${S.big}" title="30만원 이상 영수증 ${nb}장(가전 등)은 막대 축을 왜곡해서 기본으로 뺐어요">${S.big ? '✓ ' : ''}고액(30만원↑) 제외</button></div>`;
    $('#chan').value = S.chan;
  }
  function render(keepScroll) {
    const v = VIEWS.find(x => x[0] === S.view) || VIEWS[0];
    $('#nav').innerHTML = VIEWS.map(x => `<button data-nav="${x[0]}" ${x[0] === S.view ? 'aria-current="page"' : ''}><svg viewBox="0 0 24 24">${ICON[x[0]]}</svg>${x[1]}</button>`).join('');
    $('#title').textContent = v[1]; $('#lead').textContent = v[2];
    renderFilters(); curF = getF();
    $('#view').innerHTML = VIEWFN[S.view](curF);
    const nf = R.filter(r => r.flag).length;
    $('#foot').textContent = `영수증 ${R.length}장 · ${START} ~ ${END} · 선택한 조건 ${curF.R.length}장${S.big ? ` · 30만원 이상 영수증 ${R.filter(r => r.net >= BIG).length}장 제외 중` : ''} · 합계가 맞는 영수증만 사용(자동 보정 ${nf}장 포함) · 계산대 구분은 POS 번호 대역으로 추정`;
    $('#sideFoot').innerHTML = (HOST ? '' : `<div class="theme" role="group" aria-label="화면 테마">${[['auto', '자동'], ['light', '라이트'], ['dark', '다크']].map(t => `<button data-theme="${t[0]}" aria-pressed="${S.theme === t[0]}">${t[1]}</button>`).join('')}</div>`) + `<div>데이터 ${D.built} 생성<br>개인 구매 기록 · 비공개</div>`;
    if (!keepScroll) window.scrollTo({ top: 0 });
  }
  const HOST = !!window.HOST_THEME;   // 아티팩트처럼 호스트가 테마를 정하는 환경
  const applyTheme = () => { if (HOST) return; if (S.theme === 'auto') document.documentElement.removeAttribute('data-theme'); else document.documentElement.setAttribute('data-theme', S.theme); };

  /* ───────── 이벤트 ───────── */
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-nav],[data-toggle],[data-preset],[data-seg],[data-open-product],[data-open-receipt],[data-sort],[data-more],[data-theme],[data-close],[data-back],#scrim');
    if (!t) return;
    if (t.dataset.nav) { S.view = t.dataset.nav; try { location.hash = S.view; } catch (e) { /* 일부 환경에서는 주소 변경이 막혀 있음 */ } render(); }
    else if (t.dataset.toggle === 'big') { S.big = !S.big; save(); render(true); }
    else if (t.dataset.toggle === 'custom') { S.custom = !(S.custom || S.preset === 'custom'); if (!S.custom && S.preset === 'custom') { S.preset = 'all'; S.from = S.to = ''; } render(true); }
    else if (t.dataset.preset) { S.preset = t.dataset.preset; S.from = S.to = ''; S.custom = false; save(); render(true); }
    else if (t.dataset.seg) { S.ui[t.dataset.seg] = isNaN(t.dataset.val) || t.dataset.val === '' ? t.dataset.val : t.dataset.val; save(); render(true); }
    else if (t.dataset.openProduct !== undefined) { openDrawer('p', +t.dataset.openProduct, !!t.closest('#drawer')); }
    else if (t.dataset.openReceipt !== undefined) { openDrawer('r', +t.dataset.openReceipt, !!t.closest('#drawer')); }
    else if (t.dataset.sort) { const [k, col] = t.dataset.sort.split(':'); const a = k === 'item' ? 'itemSort' : 'rcSort', d = k === 'item' ? 'itemDir' : 'rcDir'; if (S.ui[a] === col) S.ui[d] *= -1; else { S.ui[a] = col; S.ui[d] = col === 'name' ? 1 : -1; } save(); partial(k); }
    else if (t.dataset.more) { if (t.dataset.more === 'item') S.ui.itemLimit += 40; else S.ui.rcLimit += 60; partial(t.dataset.more); }
    else if (t.dataset.theme) { S.theme = t.dataset.theme; save(); applyTheme(); render(true); }
    else if (t.dataset.back !== undefined) { const prev = stack.pop(); if (prev) openDrawer(prev.kind, prev.id, false); }
    else if (t.dataset.close !== undefined || t.id === 'scrim') closeDrawer();
  });
  function partial(k) { if (k === 'item') $('#itemsTbl').innerHTML = itemsTable(curF); else $('#rcTbl').innerHTML = rcTable(curF); }
  document.addEventListener('input', e => {
    const t = e.target; if (t.dataset && t.dataset.search) { S.ui[t.dataset.search] = t.value; if (t.dataset.search === 'itemQ') { S.ui.itemLimit = 40; partial('item'); } else { S.ui.rcLimit = 60; partial('rc'); } }
  });
  document.addEventListener('change', e => {
    const t = e.target;
    if (t.id === 'chan') { S.chan = t.value; save(); render(true); }
    else if (t.id === 'from' || t.id === 'to') { S.preset = 'custom'; S.from = $('#from').value; S.to = $('#to').value; render(true); }
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && document.body.classList.contains('open')) closeDrawer();
    if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('tr[tabindex]')) { e.preventDefault(); e.target.click(); }
  });
  const tt = $('#tt');
  document.addEventListener('pointermove', e => {
    const t = e.target.closest && e.target.closest('[data-tip]'); if (!t) { tt.style.display = 'none'; return; }
    tt.textContent = t.getAttribute('data-tip'); tt.style.display = 'block'; const r = tt.getBoundingClientRect();
    tt.style.left = Math.min(e.clientX + 14, innerWidth - r.width - 8) + 'px'; tt.style.top = Math.max(8, e.clientY - r.height - 12) + 'px';
  });
  document.addEventListener('pointerleave', () => tt.style.display = 'none');
  window.addEventListener('hashchange', () => { let h = ''; try { h = location.hash.slice(1); } catch (e) { return; } if (VIEWS.some(v => v[0] === h) && h !== S.view) { S.view = h; render(); } });

  applyTheme(); render();
})();
