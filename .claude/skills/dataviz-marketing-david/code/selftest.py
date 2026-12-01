"""스킬 자체 점검 — 수정·업데이트 후 이것 하나만 돌리면 깨진 곳을 알려 준다.

  python3 code/selftest.py            # 전체 (약 1~2분)
  python3 code/selftest.py --quick    # 브라우저 테스트 생략 (약 20초)

점검 항목
  1. 스펙 해석: 기본 스펙·예시 스펙이 --strict(경고도 실패)로 통과하는가
  2. 부정 테스트: 틀린 스펙(주장 불일치·없는 키·퍼널 단조 위반·워터폴 합계 불일치·범프 순위 오류)이 빌드를 멈추는가
  3. 결측(null) 스펙이 해석되고 세 타깃으로 빌드되는가
  4. 세 타깃 빌드: HTML·PPTX·XLSX가 생성되고 다시 열리는가 (슬라이드·시트 수)
  4b. 불확실성 표현(v1.1): 통계 checks 5종이 맞으면 통과·틀리면 멈추는가, 구간 수염(네이티브 오차 막대)·속 빈 표식·숫자 기준선이 PPT·엑셀에 들어가는가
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
    for name in ("charts.json", "example_campaign_review.json", "example_minimal.json", "example_uncertainty.json"):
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

    print("4b. 불확실성 표현 (v1.1: 통계 checks·구간 수염·속 빈 표식·숫자 기준선)")
    unc = load(ROOT / "spec" / "example_uncertainty.json")
    def umut(fn, label, expect_fail=True):
        c = json.loads(json.dumps(unc)); fn({x["id"]: x for x in c["charts"]}); p = tmp / "unc_mut.json"; p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf8")
        ok, out = run(ROOT / "spec" / "resolve.py", p, tmp / "unc_mut.out.json", ok_codes=(2,) if expect_fail else (0,)); check(f"{label} → {'빌드 중단' if expect_fail else '통과'}", ok, out[-140:])
    def rank_flip(m): s_ = m["rank"]["data"]["series"]; s_[0]["ranks"] = [1, 2, 1]; s_[2]["ranks"] = [3, 1, 3]
    def defs(confirmed):
        def f(m):
            for mm in m["ctr"]["data"]["meta"].values(): mm["def"] = "클릭 ÷ 노출"
            if not confirmed: m["ctr"]["data"]["meta"]["동영상"]["def"] = {"key": "클릭 ÷ 노출", "confirmed": False}
            m["ctr"]["checks"].append({"kind": "same_definition"})
        return f
    umut(lambda m: m["cpa"]["checks"].append({"kind": "prob_at_least", "name": "SNS 피드", "min": .8}), "prob_at_least: 최저 확률 0.37 < 0.8")
    umut(lambda m: m["cpa"]["checks"].append({"kind": "ci_excludes_ref", "name": "디스플레이"}), "ci_excludes_ref: 구간이 목표를 걸침")
    umut(lambda m: m["cpa"]["checks"].append({"kind": "min_volume", "names": ["동영상"], "min": 30}), "min_volume: 전환 6건 < 30")
    umut(lambda m: m["ctr"]["checks"].append({"kind": "robust_top_is", "name": "검색 광고"}), "robust_top_is(막대): 구간이 안 겹치는 1위", expect_fail=False)
    umut(lambda m: (m["ctr"]["data"]["meta"]["SNS 스토리"].update(hi=3.5), m["ctr"]["checks"].append({"kind": "robust_top_is", "name": "검색 광고"})), "robust_top_is(막대): 2위 구간과 겹침")
    umut(rank_flip, "robust_top_is(범프): 한 기준에서 2위")
    umut(defs(True), "same_definition: 정의가 같고 확인됨", expect_fail=False)
    umut(defs(False), "same_definition: 미확인 정의 포함")
    umut(lambda m: m["map"]["checks"].append({"kind": "quadrant_is", "quadrant": "br", "name": "A·봄 컷"}), "quadrant_is: '·'가 든 이름도 대조")
    umut(lambda m: m["map"]["data"]["points"][0].update(y_lo=170), "구간 하한 > 상한")
    umut(lambda m: m["map"]["data"]["points"][0].update(status="maybe"), "알 수 없는 status")
    us = tmp / "unc.resolved.json"; run(ROOT / "spec" / "resolve.py", ROOT / "spec" / "example_uncertainty.json", us)
    for tgt, script, extra in (("html", "html/build_html.py", []), ("pptx", "pptx/build_pptx.py", ["cloud"]), ("xlsx", "xlsx/build_xlsx.py", ["cloud"])):
        ok, out = run(ROOT / script, *extra, "--spec", us, "--out", tmp / f"unc.{tgt}"); check(f"불확실성 덱 {tgt.upper()}", ok, out[-160:])
    try:
        import zipfile, re as re_, openpyxl
        def charts_of(path, pre): z = zipfile.ZipFile(path); return [z.read(n).decode("utf8") for n in sorted(z.namelist()) if n.startswith(pre) and n.endswith(".xml") and "/_rels/" not in n]
        eb = lambda x: len(re_.findall(r"<c:errBars[ >]", x))
        pc = charts_of(tmp / "unc.pptx", "ppt/charts/chart"); bar = [x for x in pc if "<c:barChart>" in x][0]; bub = [x for x in pc if "<c:bubbleChart>" in x][0]
        check("PPTX: 막대·사분면에 네이티브 오차 막대", eb(bar) == 1 and eb(bub) == 1, f"막대 {eb(bar)}, 사분면 {eb(bub)}")
        check("PPTX: 막대 값 라벨이 모든 점에 (점 하나만 바꾸면 나머지가 사라지던 문제)", len(re_.findall(r"<c:dLbl>", bar)) == len(unc["charts"][0]["data"]["items"]), str(len(re_.findall(r"<c:dLbl>", bar))))
        check("PPTX: 속 빈 표식(채움 없음)", "<a:noFill/>" in bar and bub.count("<a:noFill/>") >= 4, "")
        xc = charts_of(tmp / "unc.xlsx", "xl/charts/chart"); xbar = [x for x in xc if "<c:barDir val=\"bar\"/>" in x][0]; xsc = [x for x in xc if "<c:scatterChart>" in x][0]
        check("XLSX: 막대·사분면 오차 막대 (표의 수염 열 참조)", eb(xbar) == 1 and eb(xsc) >= 1 and "<c:plus><c:numRef>" in xbar and "<c:plus><c:numRef>" in xsc, f"막대 {eb(xbar)}, 사분면 {eb(xsc)}")
        wbx = openpyxl.load_workbook(tmp / "unc.xlsx"); ref_v = [c for c in load(us)["charts"] if c["id"] == "ctr"][0]["options"]["ref"]["value"]
        wsb = [w for w in wbx.worksheets if w.cell(5, 2).value == "항목" and "기준 대비" in [c.value for c in w[5]]][0]; n_ = len(unc["charts"][0]["data"]["items"])
        check("XLSX 막대: 숫자 기준선 행(평균 아님)", str(wsb.cell(6 + n_, 2).value).startswith("기준선 ·") and wsb.cell(6 + n_, 3).value == ref_v, f"{wsb.cell(6 + n_, 2).value} = {wsb.cell(6 + n_, 3).value}")
        wsq = [w for w in wbx.worksheets if "사분면" in [c.value for c in w[5]]][0]; k_ = len(unc["charts"][2]["data"]["points"])
        check("XLSX 사분면: 기준선 = 중앙값(MEDIAN)·숫자(100)", str(wsq.cell(6 + k_, 3).value).startswith("=MEDIAN(") and wsq.cell(6 + k_, 4).value == 100, f"{wsq.cell(6 + k_, 3).value}, {wsq.cell(6 + k_, 4).value}")
        from pptx import Presentation
        check("불확실성 덱 슬라이드·시트 수", len(Presentation(str(tmp / "unc.pptx")).slides) == 4 and len(wbx.sheetnames) == 4, "")
    except Exception as e: check("불확실성 덱 PPTX/XLSX 점검", False, repr(e))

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
