"""모든 테마 × 타깃 빌드. python3 build_all.py
 - HTML: 단일 파일(상단에서 테마·스타일·라이트/다크 전환)
 - PPTX: 테마별 기본(라이트·크리스프) + dark + soft 변형
 - XLSX: 테마별 라이트 (다크 시트 배경은 미지원)"""
import subprocess, sys, pathlib, json
root = pathlib.Path(__file__).parent
ids = ["classic"] + [t["id"] for t in json.loads((root / "data" / "themes.json").read_text(encoding="utf8"))]
subprocess.run([sys.executable, str(root / "design" / "make_themes.py")], check=True, stdout=subprocess.DEVNULL)
ids = ["classic"] + [t["id"] for t in json.loads((root / "data" / "themes.json").read_text(encoding="utf8"))]
subprocess.run([sys.executable, str(root / "html" / "build_html.py")], check=True)
run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, stdout=subprocess.DEVNULL)
for t in ids:
    for flags in ([], ["dark"], ["soft"]): run(root / "pptx" / "build_pptx.py", t, *flags)
    run(root / "xlsx" / "build_xlsx.py", t)
print("built:", ids)
