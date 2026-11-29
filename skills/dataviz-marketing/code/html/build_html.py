"""vizkit.js + 데이터를 한 파일로 묶어 showcase.html 생성 (오프라인 단독 실행 가능)."""
import json, pathlib
here = pathlib.Path(__file__).parent
data = here.parent / 'data'
t = (here / 'showcase.template.html').read_text(encoding='utf8')
t = t.replace('__VIZKIT__', (here / 'vizkit.js').read_text(encoding='utf8'))
t = t.replace('__DATA__', json.dumps(json.loads((data / 'sample.json').read_text(encoding='utf8')), ensure_ascii=False))
t = t.replace('__THEMES__', (data / 'themes.json').read_text(encoding='utf8'))
t = t.replace('__GEO__', (data / 'korea_provinces.json').read_text(encoding='utf8'))
out = here.parent.parent / 'showcase' / 'showcase.html'
out.write_text(t, encoding='utf8'); print(out, len(t) // 1024, 'KB')
