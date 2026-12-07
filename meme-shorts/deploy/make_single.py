#!/usr/bin/env python3
"""단일 HTML 파일 2종 생성 (게시 서버가 HTML 한 파일만 받을 때).
 - meme-trend-report.html       : CSS·데이터·앱 인라인 + PPT/Excel 라이브러리는 cdnjs 에서 로드 (작음, 서버 CSP: 스크립트는 cdnjs 허용)
 - meme-trend-report-full.html : 라이브러리까지 전부 인라인 (cdnjs 접근 불가·미등록 대비, 약 3MB)
외부 이미지·폰트·분석 스크립트 없음. 파비콘은 data: URI.
"""
import re, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
out = root / 'dist' / 'single'; out.mkdir(parents=True, exist_ok=True)
rd = lambda p: (root / p).read_text(encoding='utf-8')
def js(s):  # 인라인 <script> 안에서 종료 태그로 오인되지 않도록
    return re.sub(r'</(script)', r'<\\/\1', s, flags=re.I)
html = rd('index.html')
import base64
css = rd('assets/style.css')
def _font(m):
    b = (root / 'assets' / 'fonts' / m.group(1)).read_bytes()
    return 'url(data:font/woff2;base64,' + base64.b64encode(b).decode() + ')'
css = re.sub(r'url\(fonts/([A-Za-z0-9-]+\.woff2)\)', _font, css)
html = html.replace('<link rel="stylesheet" href="assets/style.css">', '<style>\n' + css + '\n</style>')
html = re.sub(r'\s*<script src="assets/data\.js"></script>\s*<script src="assets/app\.js"></script>\s*<script src="assets/vendor/pptxgen\.bundle\.js" defer></script>\s*<script src="assets/vendor/exceljs\.min\.js" defer></script>\s*<script src="assets/export\.js" defer></script>', '@@SCRIPTS@@', html)
assert '@@SCRIPTS@@' in html, 'script 태그 치환 실패'
CDN = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/pptxgenjs/3.12.0/pptxgen.bundle.js" defer crossorigin="anonymous" referrerpolicy="no-referrer"></script>\n'
       '<script src="https://cdnjs.cloudflare.com/ajax/libs/exceljs/4.4.0/exceljs.min.js" defer crossorigin="anonymous" referrerpolicy="no-referrer"></script>\n')
app = ''.join('<script>\n' + js(rd(p)) + '\n</script>\n' for p in ('assets/data.js', 'assets/app.js', 'assets/export.js'))
lite = html.replace('@@SCRIPTS@@', '\n' + app + CDN)
full = html.replace('@@SCRIPTS@@', '\n' + ''.join('<script>\n' + js(rd(p)) + '\n</script>\n' for p in ('assets/vendor/pptxgen.bundle.js', 'assets/vendor/exceljs.min.js', 'assets/data.js', 'assets/app.js', 'assets/export.js')))
lite = lite.replace('<meta name="robots" content="noindex">', '<meta name="robots" content="noindex">')
(out / 'meme-trend-report.html').write_text(lite, encoding='utf-8')
(out / 'meme-trend-report-full.html').write_text(full, encoding='utf-8')
for n in ('meme-trend-report.html', 'meme-trend-report-full.html'):
    p = out / n; t = p.read_text(encoding='utf-8')
    ext = sorted(set(re.findall(r'(?:src|href)="(https?://[^"]+)"', t)) - set(re.findall(r'<a [^>]*href="(https?://[^"]+)"', t)))
    print(f'{n}: {p.stat().st_size/1024:.0f} KB, 외부 로드 리소스: {ext}')
