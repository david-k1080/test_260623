// 사용: node shoot.js <html> <outDir> [light|dark] [테마id=cloud] [슬라이드id|''] [crisp|soft]  — 슬라이드별 PNG + 콘솔 에러 출력
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const [file, out, theme = 'light', pal = 'cloud', only = '', style = 'crisp'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1320, height: 800 }, deviceScaleFactor: 2, colorScheme: theme });
  const errs = [];
  p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1200);
  if (theme === 'dark') await p.click('#theme button[data-t="dark"]');          // 다크는 선택해서 변경
  if (style === 'soft') await p.click('#style button[data-s="soft"]');
  const sel = `#themes button[data-id="${pal}"]`;
  if (await p.isEnabled(sel)) await p.click(sel);          // 다크 모드에서는 기본 팔레트만 활성 → 클릭 생략
  await p.waitForTimeout(1600);
  fs.mkdirSync(out, { recursive: true });
  for (const el of await p.$$('.wrap')) {
    const id = await el.getAttribute('id'); if (only && id !== only) continue;
    await el.screenshot({ path: `${out}/${id}-${theme}${pal === 'cloud' ? '' : '-' + pal}${style === 'soft' ? '-soft' : ''}.png` });
  }
  console.log('errors:', errs.filter(e => !/net::|ERR_/.test(e)));
  await b.close();
})();
