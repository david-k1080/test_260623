"""모든 테마 × 타깃 빌드. python3 build_all.py [--spec 내스펙.json]
 --themes: 테마를 앵커에서 다시 만들고 검증 (dataviz 스킬의 validate_palette.js 필요, 기본은 생략)
 순서: (선택) 테마 생성·검증 → 스펙 해석(검증·파생 지표·주장 검증) → HTML → PPTX(라이트·다크·소프트) · XLSX
 --spec: 직접 쓴 스펙(spec/charts.json과 같은 형식)을 사용. 주장 검증에 실패하면 빌드가 멈춘다."""
import subprocess, sys, pathlib, json
root = pathlib.Path(__file__).parent; args = sys.argv[1:]
src = args[args.index("--spec") + 1] if "--spec" in args else str(root / "spec" / "charts.json")
run = lambda *a, **k: subprocess.run([sys.executable, *map(str, a)], check=True, **k)
if "--themes" in args:                                   # 테마 재생성은 선택 (dataviz 스킬의 검증기 필요). 기본은 저장된 data/themes.json 사용
    run(root / "design" / "make_themes.py", stdout=subprocess.DEVNULL)
elif not (root / "data" / "themes.json").exists(): sys.exit("data/themes.json이 없습니다. --themes로 생성하세요 (dataviz 스킬의 검증기 필요).")
ids = ["classic"] + [t["id"] for t in json.loads((root / "data" / "themes.json").read_text(encoding="utf8"))]
run(root / "spec" / "resolve.py", src)
run(root / "html" / "build_html.py")
for t in ids:
    for flags in ([], ["dark"], ["soft"]): run(root / "pptx" / "build_pptx.py", t, *flags, stdout=subprocess.DEVNULL)
    run(root / "xlsx" / "build_xlsx.py", t, stdout=subprocess.DEVNULL)
print("built:", ids)
