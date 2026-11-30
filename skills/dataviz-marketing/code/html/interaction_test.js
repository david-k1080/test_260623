// 사용: node interaction_test.js <html>
// 검증: ① 범례 클릭 강조 ② 드래그 확대·더블클릭 복원 ③ 십자선 동기화 ④ LTTB 다운샘플링 ⑤ 결측 끊김 ⑥ 페이지 오류 없음
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [file] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 1500 } });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(800);
  await p.evaluate(() => {
    document.body.innerHTML = '';
    const mk = id => { const w = document.createElement('div'); w.className = 'viz-root'; w.style.cssText = 'width:1000px;height:360px;margin:10px;background:#fff'; w.id = id; document.body.appendChild(w); return w; };
    const x = Array.from({ length: 24 }, (_, i) => `${i + 1}월`);
    const A = x.map((_, i) => 10 + i * .5 + Math.sin(i) * 2), B = x.map((_, i) => 8 + i * .3);
    const spec = (sync, extra = {}) => Object.assign({ type: 'line', title: 't', data: { x, series: [{ name: 'A', values: A }, { name: 'B', values: B, muted: true }] }, options: Object.assign({ unit: '억', sync, zoom: true }, extra) }, {});
    Viz.render(mk('c1'), spec('g1')); Viz.render(mk('c2'), spec('g1'));
    const N = 3000, big = Array.from({ length: N }, (_, i) => Math.sin(i / 40) * 10 + (i % 97) * .05);
    Viz.render(mk('c3'), { type: 'line', title: 't', data: { x: big.map((_, i) => 'p' + i), series: [{ name: 'S', values: big }] }, options: { maxPoints: 400 } });
    const gap = A.slice(); gap[8] = null; gap[9] = null;
    Viz.render(mk('c4'), { type: 'line', title: 't', data: { x, series: [{ name: 'A', values: gap }] }, options: {} });
  });
  await p.waitForTimeout(1500);
  const out = {};
  // ① 범례 클릭
  out.legend = await p.evaluate(() => {
    const host = document.getElementById('c1'), g = [...host.querySelectorAll('g[role=button]')][0]; g.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    const dimmed = [...host.querySelectorAll('path')].filter(e => e.style.opacity === '0.15').length; g.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    const restored = [...host.querySelectorAll('path')].filter(e => e.style.opacity === '0.15').length; return { dimmed: dimmed > 0, restored: restored === 0 };
  });
  // ② 드래그 확대
  const box = await (await p.$('#c1 svg')).boundingBox();
  await p.mouse.move(box.x + 300, box.y + 200); await p.mouse.down(); await p.mouse.move(box.x + 520, box.y + 200, { steps: 6 }); await p.mouse.up(); await p.waitForTimeout(300);
  out.zoomed = await p.evaluate(() => /확대:/.test(document.getElementById('c1').textContent));
  await p.mouse.dblclick(box.x + 400, box.y + 200); await p.waitForTimeout(300);
  out.zoomReset = await p.evaluate(() => !/확대:/.test(document.getElementById('c1').textContent) && /드래그로 확대/.test(document.getElementById('c1').textContent));
  // ③ 십자선 동기화
  await p.mouse.move(box.x + 500, box.y + 150); await p.waitForTimeout(200);
  out.sync = await p.evaluate(() => [...document.getElementById('c2').querySelectorAll('line')].some(l => l.getAttribute('opacity') === '0.5'));
  // ④ LTTB, ⑤ 결측
  out.lttb = await p.evaluate(() => { const d = [...document.getElementById('c3').querySelectorAll('path')].map(e => e.getAttribute('d') || '').filter(s => s.startsWith('M')).sort((a, b) => b.length - a.length)[0] || ''; return (d.match(/[ML]/g) || []).length; });
  out.gapRuns = await p.evaluate(() => [...document.getElementById('c4').querySelectorAll('path')].filter(e => (e.getAttribute('stroke') || '').length > 0 && e.getAttribute('fill') === 'none' && (e.getAttribute('d') || '').startsWith('M') && e.getAttribute('stroke-width') === '2.5').length);
  console.log(JSON.stringify(out), '| pageerrors:', errs);
  const ok = out.legend.dimmed && out.legend.restored && out.zoomed && out.zoomReset && out.sync && out.lttb > 0 && out.lttb < 600 && out.gapRuns === 2 && errs.length === 0;
  console.log(ok ? 'INTERACTION OK' : 'INTERACTION FAIL');
  await b.close();
  process.exit(ok ? 0 : 1);
})();
