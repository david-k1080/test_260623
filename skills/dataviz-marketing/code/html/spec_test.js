// 사용: node spec_test.js <html> [슬라이드 스크린샷 경로]
// 검증: ① 스펙으로 슬라이드가 생성되는지 ② Viz.register로 새 차트 유형을 등록·렌더할 수 있는지 ③ 미등록 type은 명확한 오류를 내는지
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [file, shot] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 800 } });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1200);
  const slides = await p.evaluate(() => document.querySelectorAll('.wrap').length);
  const res = await p.evaluate(() => {
    Viz.register('kpi', (host, c) => { host.textContent = 'KPI:' + c.data.value; });
    const h = document.createElement('div'); document.body.appendChild(h);
    Viz.render(h, { type: 'kpi', data: { value: 42 } });
    let msg = '';
    try { Viz.render(h, { type: 'nope', data: {} }); } catch (e) { msg = e.message; }
    return { registered: h.textContent, unknown: msg };
  });
  console.log('slides:', slides, '| register ->', res.registered, '| unknown-type error ->', res.unknown.slice(0, 70), '| pageerrors:', errs);
  if (shot) { const els = await p.$$('.wrap'); await els[0].screenshot({ path: shot }); }
  await b.close();
})();
