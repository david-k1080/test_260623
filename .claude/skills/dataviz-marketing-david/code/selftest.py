"""스킬 자체 점검 — 수정·업데이트 후 이것 하나만 돌리면 깨진 곳을 알려 준다.

  python3 code/selftest.py            # 전체 (약 1~2분)
  python3 code/selftest.py --quick    # 브라우저 테스트 생략 (약 20초)

점검 항목
  1. 스펙 해석: 기본 스펙·예시 스펙이 --strict(경고도 실패)로 통과하는가
  2. 부정 테스트: 틀린 스펙(주장 불일치·없는 키·퍼널 단조 위반·워터폴 합계 불일치·범프 순위 오류)이 빌드를 멈추는가
  3. 결측(null) 스펙이 해석되고 세 타깃으로 빌드되는가
  4. 세 타깃 빌드: HTML·PPTX·XLSX가 생성되고 다시 열리는가 (슬라이드·시트 수)
  5. 테마: 모든 테마가 라이트·다크에서 데이터색 4슬롯 이상 검증을 통과하는가
  6. 브라우저(선택): 슬라이드 생성, Viz.register, 내보내기(CSV/SVG/PNG), 접근성 패턴, 범례 강조·드래그 확대·동기화·다운샘플링·결측, 페이지 오류 없음
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile

if os.name == "nt" and not sys.flags.utf8_mode:   # Windows 한글 콘솔(cp949)에서는 출력·git 경로가 깨져 멈추므로 UTF-8 모드로 다시 실행 (하위 빌드 스크립트까지)
    sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONUTF8": "1"}))

ROOT = pathlib.Path(__file__).resolve().parent
PY = sys.executable
QUICK = "--quick" in sys.argv
results = []


def run(*args, ok_codes=(0,)):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode in ok_codes, (r.stdout + r.stderr).strip()


def check(name, ok, detail=""):
    results.append((name, ok, detail)); print(("  ✅ " if ok else "  ❌ ") + name + (f"  — {detail}" if detail and not ok else ""))


def load(p): return json.loads(pathlib.Path(p).read_text(encoding="utf8"))


SKILL = ROOT.parent
ver = (SKILL / "VERSION").read_text(encoding="utf8").strip() if (SKILL / "VERSION").exists() else "(VERSION 없음)"
print(f"dataviz-marketing-david {ver}")
tmp = pathlib.Path(tempfile.mkdtemp(prefix="dvm_selftest_"))
try:
    print("0. 버전·업데이트")
    import re
    top = re.search(r"^## v(\S+)", (SKILL / "CHANGELOG.md").read_text(encoding="utf8"), re.M)
    check("VERSION과 CHANGELOG 최신 항목 일치", bool(top) and top.group(1) == ver, f"VERSION={ver}, CHANGELOG={top.group(1) if top else None}")
    check("update.sh·update.ps1 존재", (SKILL / "update.sh").exists() and (SKILL / "update.ps1").exists())
    top_git = subprocess.run(["git", "-C", str(SKILL), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    br = subprocess.run(["git", "-C", str(SKILL), "branch", "--show-current"], capture_output=True, text=True).stdout.strip() if top_git.returncode == 0 else ""
    committed = top_git.returncode == 0 and subprocess.run(["git", "-C", top_git.stdout.strip(), "cat-file", "-e", "HEAD:.claude/skills/dataviz-marketing-david/update.sh"], capture_output=True).returncode == 0
    if shutil.which("bash") and br and committed:
        tgt = tmp / "installed" / "dataviz-marketing-david"; env = dict(__import__("os").environ, HOME=str(tmp))                        # 홈을 임시 폴더로 바꿔 실제 환경을 건드리지 않는다
        def upd(*a): return subprocess.run(["bash", str(SKILL / "update.sh"), "--repo", top_git.stdout.strip(), "--ref", br, "--target", str(tgt), *a], capture_output=True, text=True, env=env)
        r1 = upd(); check("update.sh 최초 설치", r1.returncode == 0 and (tgt / "SKILL.md").exists(), (r1.stdout + r1.stderr)[-200:])
        r2 = upd("--check"); check("update.sh --check: 이미 최신", "이미 최신" in r2.stdout, (r2.stdout + r2.stderr)[-200:])
        (tgt / "VERSION").write_text("0.0.1\n", encoding="utf8"); r3 = upd("--check"); check("update.sh --check: 옛 버전 감지", "업데이트가 있습니다" in r3.stdout, (r3.stdout + r3.stderr)[-200:])
        r4 = upd(); bk = list((tmp / ".claude" / "skill-backups").glob("dataviz-marketing-david-0.0.1-*")) if (tmp / ".claude" / "skill-backups").exists() else []
        check("update.sh 교체 + 백업(스킬 폴더 밖)", r4.returncode == 0 and len(bk) == 1 and (tgt / "VERSION").read_text(encoding="utf8").strip() == ver, (r4.stdout + r4.stderr)[-200:])
        legacy = tgt.parent / "dataviz-marketing"; legacy.mkdir(parents=True, exist_ok=True); (legacy / "SKILL.md").write_text("옛 이름", encoding="utf8")
        r5 = upd("--check"); check("update.sh --check: 옛 이름 폴더 감지", "옛 이름 폴더가 있습니다" in r5.stdout, (r5.stdout + r5.stderr)[-200:])
        r6 = upd(); lb = list((tmp / ".claude" / "skill-backups").glob("dataviz-marketing-legacy-*"))
        check("update.sh 옛 이름 폴더를 백업으로 이동(중복 로드 방지)", r6.returncode == 0 and not legacy.exists() and len(lb) == 1, (r6.stdout + r6.stderr)[-200:])
    else: print("  ⚠️  update.sh 동작 테스트는 건너뜀 (git 저장소·커밋·bash 필요)")

    print("1. 스펙 해석 (--strict)")
    for name in ("charts.json", "example_campaign_review.json", "example_minimal.json"):
        ok, out = run(ROOT / "spec" / "resolve.py", ROOT / "spec" / name, tmp / f"{name}.resolved.json", "--strict"); check(f"{name} 해석", ok, out[-160:])

    print("2. 부정 테스트 (실패해야 통과)")
    base = load(ROOT / "spec" / "charts.json")
    def mutate(fn, label):
        c = json.loads(json.dumps(base)); fn({x["id"]: x for x in c["charts"]}); p = tmp / "bad.json"; p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf8")
        ok, out = run(ROOT / "spec" / "resolve.py", p, tmp / "bad.out.json", ok_codes=(2,)); check(f"{label} → 빌드 중단", ok, out[-120:])
    mutate(lambda m: m["xt"]["checks"][0].update(col="검색"), "주장이 데이터와 어긋남")
    mutate(lambda m: m["donut"].update(title="예산의 {{top3_share:pct0}}가 쏠림"), "없는 자리표시자 키")
    mutate(lambda m: m["funnel"]["data"]["stages"][2].__setitem__(1, 9999999), "퍼널 값이 앞 단계보다 큼")
    mutate(lambda m: m["wf"]["data"]["steps"][-1].__setitem__(1, 999), "워터폴 합계 불일치")
    mutate(lambda m: m["bump"]["data"]["series"][0]["ranks"].__setitem__(0, 5), "범프 순위가 순열이 아님")

    print("3. 결측(null) 스펙")
    ex = load(ROOT / "spec" / "example_campaign_review.json"); w = [x for x in ex["charts"] if x["id"] == "weekly"][0]
    w["data"]["series"][0]["values"][4] = None; w["checks"] = []; w["title"] = "결측이 있어도 {{growth_total:spct0}} 성장"
    (tmp / "null.json").write_text(json.dumps({"version": 1, "meta": ex["meta"], "charts": [w]}, ensure_ascii=False), encoding="utf8")
    ok, out = run(ROOT / "spec" / "resolve.py", tmp / "null.json", tmp / "null.resolved.json", "--strict"); check("결측 스펙 해석", ok, out[-160:])

    print("4. 세 타깃 빌드")
    spec = tmp / "demo.resolved.json"; run(ROOT / "spec" / "resolve.py", ROOT / "spec" / "example_campaign_review.json", spec)
    for label, sp in (("예시 덱", spec), ("결측 덱", tmp / "null.resolved.json")):
        ok, out = run(ROOT / "html" / "build_html.py", "--spec", sp, "--out", tmp / f"{label}.html"); check(f"{label} HTML", ok, out[-160:])
        ok, out = run(ROOT / "pptx" / "build_pptx.py", "cloud", "--spec", sp, "--out", tmp / f"{label}.pptx"); check(f"{label} PPTX", ok, out[-160:])
        ok, out = run(ROOT / "xlsx" / "build_xlsx.py", "cloud", "--spec", sp, "--out", tmp / f"{label}.xlsx"); check(f"{label} XLSX", ok, out[-160:])
    try:
        from pptx import Presentation; import openpyxl
        n_sl = len(Presentation(str(tmp / "예시 덱.pptx")).slides); n_sh = len(openpyxl.load_workbook(tmp / "예시 덱.xlsx").sheetnames)
        check("PPTX 재열기·슬라이드 수", n_sl == 6, f"{n_sl}장"); check("XLSX 재열기·시트 수", n_sh == 6, f"{n_sh}개")
        # 엑셀 불렛 표: 수식을 엑셀처럼 다시 계산해 달성률이 스펙과 같은지 (v1.0.5: '낮을수록 좋음' 열이 비면 단가 달성률이 뒤집힘), 소수 값은 소수 서식인지 (99.5원 → '100원' 방지)
        items = [c for c in load(spec)["charts"] if c["type"] == "bullet"][0]["data"]["items"]
        ws = [w for w in openpyxl.load_workbook(tmp / "예시 덱.xlsx").worksheets if w.cell(5, 5).value == "낮을수록 좋음"][0]
        bad = []
        for i, it in enumerate(items):
            c, d, e = (ws.cell(6 + i, j) for j in (3, 4, 5)); lb = e.value == "예"
            want = it["target"] / it["actual"] if it.get("lower_is_better") else it["actual"] / it["target"]
            if lb != bool(it.get("lower_is_better")) or abs((d.value / c.value if lb else c.value / d.value) - want) > 1e-9: bad.append(f"{it['name']} 달성률")
            bad += [f"{it['name']} 소수 서식" for x in (c, d) if not float(x.value).is_integer() and "." not in x.number_format]
        check("XLSX 불렛: 재계산 달성률·소수 서식", not bad, ", ".join(bad))
    except Exception as e: check("PPTX/XLSX 재열기", False, str(e))
    ok, out = run(ROOT / "pptx" / "build_pptx.py", "viva", "dark", "soft", "--spec", spec, "--out", tmp / "ds.pptx"); check("PPTX 다크+소프트 변형", ok, out[-120:])

    print("5. 테마 검증")
    sys.path.insert(0, str(ROOT / "design")); import oklch
    if oklch.find_validator():
        ok, out = run(ROOT / "design" / "make_themes.py"); check("make_themes 실행(검증기 사용)", ok, out[-160:])
    else: print("  ⚠️  팔레트 검증기를 찾지 못해 테마 재생성은 건너뜀 (저장된 themes.json만 점검)")
    for t in load(ROOT / "data" / "themes.json"):
        check(f"테마 {t['id']} 라이트 ≥4슬롯", t["validated_slots"] >= 4, str(t["validated_slots"])); check(f"테마 {t['id']} 다크 ≥4슬롯", t["dark"]["validated_slots"] >= 4, str(t["dark"]["validated_slots"]))

    if QUICK or not shutil.which("node"):
        print("6. 브라우저 테스트 생략" + (" (--quick)" if QUICK else " (node 없음)"))
    else:
        print("6. 브라우저 테스트")
        r = subprocess.run(["node", str(ROOT / "html" / "spec_test.js"), str(tmp / "예시 덱.html")], capture_output=True, text=True, cwd=ROOT / "html"); out = r.stdout + r.stderr
        check("슬라이드 생성·Viz.register·미등록 type 오류", r.returncode == 0 and "slides: 6" in out and "KPI:42" in out and "pageerrors: []" in out, out[-200:])
        r = subprocess.run(["node", str(ROOT / "html" / "feature_test.js"), str(tmp / "예시 덱.html"), str(tmp / "feat")], capture_output=True, text=True, cwd=ROOT / "html"); out = r.stdout + r.stderr
        check("내보내기(CSV/SVG/PNG)·패턴·페이지 오류 없음", r.returncode == 0 and '"png":{"size"' in out and "pageerrors: []" in out, out[-200:])
        r = subprocess.run(["node", str(ROOT / "html" / "interaction_test.js"), str(tmp / "예시 덱.html")], capture_output=True, text=True, cwd=ROOT / "html"); out = r.stdout + r.stderr
        check("범례 강조·드래그 확대·십자선 동기화·다운샘플링·결측 끊김", r.returncode == 0 and "INTERACTION OK" in out, out[-240:])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [r for r in results if not r[1]]
print(f"\n{'✅ 모두 통과' if not bad else '❌ 실패 ' + str(len(bad)) + '건'}  ({len(results) - len(bad)}/{len(results)})")
sys.exit(1 if bad else 0)
