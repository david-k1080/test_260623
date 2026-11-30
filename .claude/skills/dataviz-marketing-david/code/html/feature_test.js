// 사용: node feature_test.js <html> <출력폴더>
// 검증: ① CSV·SVG·PNG 내보내기가 실제 Blob을 만드는지 ② 접근성 패턴 토글이 SVG에 pattern을 만드는지 ③ 페이지 오류가 없는지
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const [file, out] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 800 }, deviceScaleFactor: 1 });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('dialog', d => { errs.push('dialog:' + d.message()); d.dismiss(); });
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1200);
  const res = await p.evaluate(async () => {
    const r = {};
    const first = SLIDES[0], c = SPEC.charts.find(x => x.id === first.id);
    for (const k of ['csv', 'svg', 'png']) { const blob = await buildExport(k, first, c); r[k] = { size: blob.size, type: blob.type }; }
    r.csvHead = csvOf(c).slice(0, 60).replace(/\r?\n/g, '⏎');
    return r;
  });
  console.log('export:', JSON.stringify(res));
  await p.click('#pat button[data-p="on"]');
  await p.waitForTimeout(800);
  const pats = await p.evaluate(() => [...document.querySelectorAll('.chart')].map(h => h.querySelectorAll('pattern').length));
  console.log('pattern counts per chart:', pats.join(','));
  const els = await p.$$('.wrap');
  for (const id of ['bar', 'funnel', 'donut']) { const el = await p.$('#' + id); if (el) await el.screenshot({ path: `${out}/pattern-${id}.png` }); }
  console.log('pageerrors:', errs);
  await b.close();
})();
