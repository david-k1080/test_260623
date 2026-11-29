// 사용: node shoot.js <html> <outDir> [light|dark]  — 슬라이드별 PNG + 콘솔 에러 출력
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const [file, out, theme = 'light'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 800 }, deviceScaleFactor: 2, colorScheme: theme });
  const errs = [];
  p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1800);
  fs.mkdirSync(out, { recursive: true });
  for (const el of await p.$$('.wrap')) {
    const id = await el.getAttribute('id');
    await el.screenshot({ path: `${out}/${id}-${theme}.png` });
  }
  console.log('errors:', errs.filter(e => !/net::|ERR_/.test(e)));
  await b.close();
})();
