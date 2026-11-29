// 사용: node shoot.js <html> <outDir> [light|dark] [테마id=cloud] [슬라이드id]  — 슬라이드별 PNG + 콘솔 에러 출력
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const [file, out, theme = 'light', pal = 'cloud', only = ''] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 800 }, deviceScaleFactor: 2, colorScheme: theme });
  const errs = [];
  p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1200);
  const sel = `#themes button[data-id="${pal}"]`;
  if (await p.isEnabled(sel)) await p.click(sel);          // 다크 모드에서는 기본 팔레트만 활성 → 클릭 생략
  await p.waitForTimeout(1600);
  fs.mkdirSync(out, { recursive: true });
  for (const el of await p.$$('.wrap')) {
    const id = await el.getAttribute('id'); if (only && id !== only) continue;
    await el.screenshot({ path: `${out}/${id}-${theme}${pal === 'cloud' ? '' : '-' + pal}.png` });
  }
  console.log('errors:', errs.filter(e => !/net::|ERR_/.test(e)));
  await b.close();
})();
