"""vizkit.js + 해석된 스펙을 한 파일로 묶어 showcase.html 생성 (오프라인 단독 실행 가능).
python3 build_html.py [--spec 해석된스펙.json] [--out 출력.html]"""
import json, pathlib, sys
here = pathlib.Path(__file__).parent; data = here.parent / "data"
args = sys.argv[1:]
def opt(n):
    if n in args: i = args.index(n); return args[i + 1]
spec_path = pathlib.Path(opt("--spec")) if opt("--spec") else data / "charts.resolved.json"
out = pathlib.Path(opt("--out")) if opt("--out") else here.parent.parent / "showcase" / "showcase.html"
spec = json.loads(spec_path.read_text(encoding="utf8"))
t = (here / "showcase.template.html").read_text(encoding="utf8")
t = t.replace("__VIZKIT__", (here / "vizkit.js").read_text(encoding="utf8"))
t = t.replace("__SPEC__", json.dumps(spec, ensure_ascii=False))
t = t.replace("__THEMES__", (data / "themes.json").read_text(encoding="utf8"))
t = t.replace("__GEO__", (data / "korea_provinces.json").read_text(encoding="utf8"))
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(t, encoding="utf8"); print(out, len(t) // 1024, "KB")
