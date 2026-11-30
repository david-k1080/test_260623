"""모든 테마 × 타깃 빌드. python3 build_all.py [--spec 내스펙.json]
 순서: 테마 생성·검증 → 스펙 해석(검증·파생 지표·주장 검증) → HTML → PPTX(라이트·다크·소프트) · XLSX
 --spec: 직접 쓴 스펙(spec/charts.json과 같은 형식)을 사용. 주장 검증에 실패하면 빌드가 멈춘다."""
import subprocess, sys, pathlib, json
root = pathlib.Path(__file__).parent; args = sys.argv[1:]
src = args[args.index("--spec") + 1] if "--spec" in args else str(root / "spec" / "charts.json")
run = lambda *a, **k: subprocess.run([sys.executable, *map(str, a)], check=True, **k)
run(root / "design" / "make_themes.py", stdout=subprocess.DEVNULL)
ids = ["classic"] + [t["id"] for t in json.loads((root / "data" / "themes.json").read_text(encoding="utf8"))]
run(root / "spec" / "resolve.py", src)
run(root / "html" / "build_html.py")
for t in ids:
    for flags in ([], ["dark"], ["soft"]): run(root / "pptx" / "build_pptx.py", t, *flags, stdout=subprocess.DEVNULL)
    run(root / "xlsx" / "build_xlsx.py", t, stdout=subprocess.DEVNULL)
print("built:", ids)
