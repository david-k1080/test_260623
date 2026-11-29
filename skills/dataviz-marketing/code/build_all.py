"""모든 테마 × 모든 타깃 빌드. python3 build_all.py"""
import subprocess, sys, pathlib, json
root = pathlib.Path(__file__).parent
ids = ["classic"] + [t["id"] for t in json.loads((root / "data" / "themes.json").read_text(encoding="utf8"))]
subprocess.run([sys.executable, str(root / "design" / "make_themes.py")], check=True)
subprocess.run([sys.executable, str(root / "html" / "build_html.py")], check=True)
for t in ids:
    for b in ("pptx/build_pptx.py", "xlsx/build_xlsx.py"):
        subprocess.run([sys.executable, str(root / b), t], check=True, stdout=subprocess.DEVNULL)
print("built:", ids)
