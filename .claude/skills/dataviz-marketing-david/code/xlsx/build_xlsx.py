"""차트 스펙(resolved) → XLSX (엑셀 네이티브 우선). 스펙 한 개가 HTML·PPT·엑셀을 모두 구동한다.
 - 라인(+구간 음영)/랭킹바/퍼널/도넛: 네이티브 차트 (데이터 수정 → 차트 즉시 반영)
 - 교차분석: 조건부 서식 컬러스케일 + 평균 수식
 - 트리맵·트리: xlsxwriter에 네이티브 트리맵이 없어 '그룹(개요) + 데이터 막대'로 대체
 - 지도: 17개 시도 타일 그리드 + 컬러스케일
 - 미지원 type(예: bubbles)은 건너뛰고 이유를 출력한다.
새 차트 유형 추가: x_<type> 함수를 만들고 RENDERERS에 등록한다.
실행: python3 build_xlsx.py [테마id] [--spec 해석된스펙.json] [--out 출력.xlsx]  (기본: cloud, data/charts.resolved.json)
"""
import math, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell as rc
from xlsxwriter.utility import xl_col_to_name as colname
import tokens as T

_argv = [a for a in sys.argv[1:]]
def _opt(name):
    if name in _argv: i = _argv.index(name); v = _argv[i + 1]; del _argv[i:i + 2]; return v
SPEC_PATH, OUT_PATH = _opt("--spec"), _opt("--out")
THEME = _argv[0] if _argv else "cloud"
T.use_theme(THEME)
SPEC = T.load_spec(SPEC_PATH); C = T.LIGHT
out = pathlib.Path(OUT_PATH) if OUT_PATH else pathlib.Path(__file__).resolve().parents[2] / "showcase" / "xlsx" / f"{THEME}.xlsx"; out.parent.mkdir(parents=True, exist_ok=True)
wb = xlsxwriter.Workbook(out)
FN = T.FONT
F = lambda **k: wb.add_format({"font_name": FN, "font_size": 11, "font_color": C["ink"], "valign": "vcenter", **k})
title_f, sub_f = F(bold=True, font_size=20), F(font_color=C["ink2"], font_size=12)
head_f = F(bold=True, font_color=C["ink2"], bottom=1, bottom_color=C["axis"], align="right"); head_l = F(bold=True, font_color=C["ink2"], bottom=1, bottom_color=C["axis"])
txt_f = F(); num_f = F(num_format="#,##0"); src_f = F(font_color=C["ink2"], font_size=10)
AXF = dict(name=FN, size=11, color=C["ink2"])
NF = lambda dg, u='': '#,##0' + ('.' + '0' * dg if dg else '') + (f'"{u}"' if u else '')
DG = lambda v: 0 if float(v).is_integer() else 1 if round(v, 1) == v else 2   # the decimals a value really has, up to 2: 1,200 / 99.5 / 3.45
STATUS = {"hold": "판정 보류", "lack": "데이터 부족"}                          # 속 빈 막대·점 (hold = 실선 테두리, lack = 점선·회색)


def hollow_pt(status, col):
    """판정 보류 = 속 빈 실선(col), 데이터 부족 = 속 빈 점선(회색). 막대·열의 points 서식."""
    return {"fill": {"none": True}, "border": {"color": C["mute"], "width": 1.75, "dash_type": "dash"} if status == "lack" else {"color": col, "width": 2}}


def err_custom(sn, r0, r1, plus_col, minus_col, color):
    """사용자 지정 오차 막대 = 표의 '수염 +'·'수염 −' 열을 가리킨다 (표의 하한·상한을 고치면 수염도 바뀐다)."""
    rng = lambda c: f"='{sn}'!${c}${r0 + 1}:${c}${r1 + 1}"
    return {"type": "custom", "plus_values": rng(plus_col), "minus_values": rng(minus_col), "end_style": 1, "line": {"color": color, "width": 1.25}}


nice_ticks = T.nice_ticks


def sheet(ch, hint=""):
    m = re.match(r"\s*(\w+)\s+(.*)", ch.get("eyebrow", "")); name = f"{m.group(1)}_{m.group(2)}" if m else ch["id"]
    name = re.sub(r"[\[\]:*?/\\]", "", name)[:31]
    ws = wb.add_worksheet(name); ws.hide_gridlines(2); ws.set_landscape(); ws.fit_to_pages(1, 1); ws.set_column("A:A", 2); ws.set_row(0, 34)
    ws.write("B1", ch["title"], title_f); ws.write("B2", ch.get("sub", "") + (f"  ·  {hint}" if hint else ""), sub_f); ws.write("B3", SPEC["meta"].get("source", ""), src_f)
    return ws, name


def style_chart(c, w=860, h=380):
    c.set_size({"width": w, "height": h}); c.set_chartarea({"border": {"none": True}, "fill": {"none": True}}); c.set_plotarea({"fill": {"none": True}}); c.set_title({"none": True})


# ---------- line ----------
def x_line(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); S = d["series"]; m = len(d["x"]); ns = len(S)
    ws, sn = sheet(ch, "표의 값을 바꾸면 차트가 갱신됩니다"); ws.set_column("B:B", 10); ws.set_column("C:H", 12)
    b = o.get("band"); heads = [o.get("x_label", "구분")] + [s["name"] for s in S] + (["구간"] if b else [])
    for j, h in enumerate(heads): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    allv = [v for s in S for v in s["values"] if v is not None] + [r["value"] for r in o.get("refs", [])]; lo, hi, step = nice_ticks(min(allv) * .8, max(allv) * 1.05)
    dec = any(v % 1 for v in allv); vf = F(num_format="#,##0.0#" if dec else "#,##0"); lab_nf = ('#,##0.0' if dec else '#,##0') + (f'"{u}"' if u else "")
    for i, x in enumerate(d["x"]):
        r = 5 + i; ws.write(r, 1, x, txt_f)
        for k, s in enumerate(S): ws.write(r, 2 + k, s["values"][i], vf)
        if b and b["from"] <= i <= b["to"]: ws.write(r, 2 + ns, hi, num_f)                    # 막대 높이 = 축 최댓값 → 구간 음영
    if ns == 2 and S[0]["values"][-1] is not None and S[1]["values"][-1] is not None: ws.write(5 + m, 1, "증감", txt_f); ws.write_formula(5 + m, 2, f"=C{5 + m}/D{5 + m}-1", F(num_format="+0.0%;-0.0%", bold=True, font_color=C["s"][0]), S[0]["values"][-1] / S[1]["values"][-1] - 1)
    cats = [sn, 5, 1, 4 + m, 1]
    ln = wb.add_chart({"type": "line"})
    refs = [r for r in o.get("refs", []) if r.get("kind") == "hline"]                                   # 기준선: 보조 열(상수) + 선 시리즈
    for q, r in enumerate(refs):
        cc = 3 + ns + (1 if b else 0) + q; ws.write(4, cc, r.get("label", "기준선"), head_f)
        for i in range(m): ws.write(5 + i, cc, r["value"], F(num_format="#,##0", font_color=C["ink2"]))
        ln.add_series({"name": r.get("label", "기준선"), "categories": cats, "values": [sn, 5, cc, 4 + m, cc], "line": {"color": C["ink2"], "width": 1.25}, "marker": {"type": "none"}})
    for k, s in enumerate(S):
        col = C["mute"] if s.get("muted") else C["s"][k]
        tr = o.get("trend")
        ln.add_series({"name": [sn, 4, 2 + k], "categories": cats, "values": [sn, 5, 2 + k, 4 + m, 2 + k], "line": {"color": col, "width": 2 if s.get("muted") else 2.75}, "marker": {"type": "none"},
                       **({"trendline": {"type": "moving_average", "period": tr["window"], "name": tr.get("label", f"{tr['window']}기간 이동평균"), "line": {"color": C["ink2"], "width": 1.5}}} if tr and tr.get("series", 0) == k else {}),
                       "data_labels": {"value": True, "position": "right", "num_format": lab_nf, "font": {"name": FN, "size": 13, "bold": True, "color": C["ink2"] if s.get("muted") else C["ink"]}, "custom": [({"delete": True} if i != max(j for j, v in enumerate(s["values"]) if v is not None) else {}) for i in range(m)]}})
    base = ln
    if b:
        band = wb.add_chart({"type": "column"}); band.add_series({"name": b["label"], "categories": cats, "values": [sn, 5, 2 + ns, 4 + m, 2 + ns], "fill": {"color": C["ink"], "transparency": 94}, "border": {"none": True}, "gap": 0})
        band.combine(ln); base = band
    style_chart(base)
    base.set_y_axis({"min": lo, "max": hi, "major_unit": step, "num_font": AXF, "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
    base.set_x_axis({"num_font": AXF, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
    base.set_legend({"position": "top", "font": AXF, **({"delete_series": [0]} if b else {})})
    ws.insert_chart(rc(4, 3 + ns + 1), base)


# ---------- heatmap ----------
def x_heatmap(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); dg = o.get("digits", 1); R, Cn = len(d["rows"]), len(d["cols"]); V = d["values"]
    ws, sn = sheet(ch, "색은 조건부 서식(컬러 스케일)이라 값을 바꾸면 자동 갱신"); ws.set_column("B:B", 10); ws.set_column("C:G", 13); ws.set_column("H:H", 3); ws.set_column("I:I", 11)
    nf = NF(dg, u)
    ws.write(4, 1, "", head_l)
    for j, c in enumerate(d["cols"]): ws.write(4, 2 + j, c, head_f)
    ws.write(4, 3 + Cn, "평균", head_f)
    cell_f = F(num_format=nf, bold=True, font_size=14, align="center"); avg_f = F(num_format=nf, font_color=C["ink2"], align="center"); avg_b = F(num_format=nf, bold=True, align="center")
    for i, rn in enumerate(d["rows"]):
        r = 5 + i; ws.set_row(r, 38); ws.write(r, 1, rn, F(bold=True))
        for j in range(Cn): ws.write(r, 2 + j, V[i][j], cell_f)
        ws.write_formula(r, 3 + Cn, f"=AVERAGE({rc(r, 2)}:{rc(r, 1 + Cn)})", avg_f, sum(V[i]) / Cn)
    ra = 5 + R; ws.write(ra, 1, "평균", F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"]))
    for j in range(Cn): ws.write_formula(ra, 2 + j, f"=AVERAGE({rc(5, 2 + j)}:{rc(4 + R, 2 + j)})", avg_f, sum(V[i][j] for i in range(R)) / R)
    ws.write_formula(ra, 3 + Cn, f"=AVERAGE({rc(5, 2)}:{rc(4 + R, 1 + Cn)})", avg_b, sum(sum(r_) for r_ in V) / (R * Cn))
    rng = f"{rc(5, 2)}:{rc(4 + R, 1 + Cn)}"; lo, hi = min(min(r) for r in V), max(max(r) for r in V)
    ws.conditional_format(rng, {"type": "3_color_scale", "min_color": T.SEQ[0], "mid_color": T.SEQ[7], "max_color": T.SEQ[12], "mid_type": "num", "mid_value": lo + (hi - lo) * .55})
    ws.conditional_format(rng, {"type": "cell", "criteria": ">=", "value": lo + (hi - lo) * .42, "format": wb.add_format({"font_color": "#FFFFFF"})})
    ws.conditional_format(rng, {"type": "top", "value": 1, "format": wb.add_format({"border": 1, "border_color": "#0B0B0B"})})
    ws.write(7 + R, 1, "※ 굵은 테두리 = 최고 셀 · 컬러 스케일은 최솟값→최댓값 (옅음→짙음)", src_f)


# ---------- bars ----------
def x_bars(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); dg = o.get("digits", 1); hl = o.get("highlight", 1); met = o.get("metric", "값"); ref = o.get("ref")
    items = sorted(d["items"], key=lambda r: -r[1]); n = len(items); nf = NF(dg, u); MT = d.get("meta", {}); mt = lambda nm: MT.get(nm, {})
    has = lambda f: any(mt(nm).get(f) is not None for nm, _ in items); ci, hs = has("lo"), any(mt(nm).get("status") in STATUS for nm, _ in items)
    ws, sn = sheet(ch, "엑셀 차트에는 기준선이 없어 표 아래 기준선 행으로 표시" if ref else ""); ws.set_column("B:B", 24 if ref else 14); ws.set_column("C:L", 11)
    kind = (ref or {}).get("kind"); dev = {"mean": "평균 대비", "median": "중앙값 대비"}.get(kind, "기준 대비")
    cols = ([("항목", "name"), (f"{met} ({u})" if u else met, "v")] + ([("하한", "lo"), ("상한", "hi")] if ci else []) + ([("확률", "p")] if has("p") else []) + ([("표본", "n")] if has("n") else [])
            + ([("상태", "status")] if hs else []) + ([(dev, "dev")] if ref else []) + ([("수염 +", "plus"), ("수염 −", "minus")] if ci else []))
    X = {k: 1 + j for j, (_, k) in enumerate(cols)}; L = lambda k: colname(X[k]); rr = 5 + n                     # rr = 요약(기준선·평균) 행
    for j, (h, _) in enumerate(cols): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    for i, (nm, v) in enumerate(items):
        r = 5 + i; R = r + 1; m = mt(nm); ws.write(r, 1, nm, txt_f); ws.write(r, X["v"], v, F(num_format=nf))
        if ci and m.get("lo") is not None:
            ws.write(r, X["lo"], m["lo"], F(num_format=nf)); ws.write(r, X["hi"], m["hi"], F(num_format=nf))
            ws.write_formula(r, X["plus"], f"={L('hi')}{R}-{L('v')}{R}", F(num_format="0.00##", font_color=C["ink2"]), m["hi"] - v)
            ws.write_formula(r, X["minus"], f"={L('v')}{R}-{L('lo')}{R}", F(num_format="0.00##", font_color=C["ink2"]), v - m["lo"])
        if "p" in X and m.get("p") is not None: ws.write(r, X["p"], m["p"], F(num_format="0.00"))
        if "n" in X and m.get("n") is not None: ws.write(r, X["n"], m["n"], F(num_format="#,##0"))
        if hs: ws.write(r, X["status"], STATUS.get(m.get("status"), ""), F(align="right", font_color=C["ink2"]))
        if ref: ws.write_formula(r, X["dev"], f"={L('v')}{R}/${L('v')}${rr + 1}-1", F(num_format="+0%;-0%;0%"), v / ref["value"] - 1 if ref["value"] else 0)
    sum_f = F(num_format=nf, bold=True, top=1, top_color=C["grid"]); lab_f = F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"])
    if kind == "value":                                                       # 숫자 기준선(예: 합계로 계산한 비율) — '비율의 평균'이 아니다
        ws.write(rr, 1, f"기준선 · {ref.get('label', '')}", lab_f); ws.write(rr, X["v"], ref["value"], sum_f)
    else:
        fn = "MEDIAN" if kind == "median" else "AVERAGE"; vals = [v for _, v in items]
        ws.write(rr, 1, {"mean": "평균(기준선)", "median": "중앙값(기준선)"}.get(kind, "평균"), lab_f)
        ws.write_formula(rr, X["v"], f"={fn}({L('v')}6:{L('v')}{5 + n})", sum_f, ref["value"] if ref else sum(vals) / n)
    pts, labs = [], []
    for i, (nm, v) in enumerate(items):
        col = C["s"][0] if ((v >= o["threshold"]["value"]) if o.get("threshold") else i < hl) else C["mute"]; st = mt(nm).get("status") if mt(nm).get("status") in STATUS else None
        pts.append(hollow_pt(st, col) if st else {"fill": {"color": col}})
        fnt = {"name": FN, "size": 12, "bold": True, "color": C["ink"] if (st or not ci) else T.ink_on(col)}
        labs.append({"value": f"{v:,.{dg}f}{u} · {STATUS[st]}", "font": {**fnt, "color": C["ink2"]}} if st else ({"position": "inside_base", "font": fnt} if ci else None))
    ser = {"name": met, "categories": [sn, 5, 1, 4 + n, 1], "values": [sn, 5, X["v"], 4 + n, X["v"]], "gap": 80, "points": pts,
           "data_labels": {"value": True, "num_format": nf, "position": "inside_base" if ci else "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}, **({"custom": labs} if (ci or hs) else {})}}
    if ci: ser["y_error_bars"] = err_custom(sn, 5, 4 + n, L("plus"), L("minus"), C["ink"])      # 값 축 방향 수염 (수염을 가리지 않게 값 라벨은 막대 안 시작점)
    bc = wb.add_chart({"type": "bar"}); bc.add_series(ser)
    style_chart(bc, 760, 400); bc.set_legend({"none": True})
    bc.set_y_axis({"reverse": True, "num_font": {"name": FN, "size": 12, "color": C["ink2"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})   # bar 차트: y_axis = 세로 범주축
    top = max([items[0][1]] + [mt(nm)["hi"] for nm, _ in items if mt(nm).get("hi") is not None] + ([ref["value"]] if ref else [])) * 1.15
    bc.set_x_axis({"visible": False, "min": 0, "max": math.ceil(top) if top >= 10 else top, "major_gridlines": {"visible": False}})
    ws.insert_chart(colname(len(cols) + 2) + "5", bc)


# ---------- funnel ----------
def x_funnel(ch):
    d, o = ch["data"], ch.get("options", {}); fs = d["stages"]; fk = len(fs); u = o.get("unit", "")
    ws, sn = sheet(ch, (o.get("lead", "") + "  ·  " if o.get("lead") else "") + "값을 바꾸면 차트·전환율이 갱신됩니다"); ws.set_column("B:B", 12); ws.set_column("C:G", 14)
    for j, h in enumerate(["단계", f"사용자 ({u})" if u else "값", "전 단계 대비", "첫 단계 대비", f"이탈 ({u})" if u else "이탈", "차트용 여백"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    vmax = max(v for _, v in fs)
    for i, (nm, v) in enumerate(fs):
        r_ = 5 + i; ws.write(r_, 1, nm, txt_f); ws.write(r_, 2, v, num_f)
        if i:
            ws.write_formula(r_, 3, f"=C{r_ + 1}/C{r_}", F(num_format="0.0%"), v / fs[i - 1][1]); ws.write_formula(r_, 5, f"=C{r_}-C{r_ + 1}", num_f, fs[i - 1][1] - v)
        else: ws.write(r_, 3, "—", F(align="right", font_color=C["ink2"])); ws.write(r_, 5, "—", F(align="right", font_color=C["ink2"]))
        ws.write_formula(r_, 4, f"=C{r_ + 1}/$C$6", F(num_format="0.0%"), v / fs[0][1])
        ws.write_formula(r_, 6, f"=(MAX($C$6:$C${5 + fk})-C{r_ + 1})/2", F(num_format="#,##0", font_color=C["ink2"]), (vmax - v) / 2)
    ws.conditional_format(f"D7:D{5 + fk}", {"type": "bottom", "value": 1, "format": wb.add_format({"bold": True, "font_color": C["surface"], "bg_color": C["ink"]})})
    ws.write(6 + fk, 1, "※ 진한 셀 = 최저 전환 단계(병목). '차트용 여백'은 막대를 가운데로 모으는 보조 열이며 차트에서 투명 처리됩니다.", src_f)
    fc = wb.add_chart({"type": "bar", "subtype": "stacked"})
    fc.add_series({"name": "여백", "categories": [sn, 5, 1, 4 + fk, 1], "values": [sn, 5, 6, 4 + fk, 6], "fill": {"none": True}, "border": {"none": True}, "gap": 40})
    fc.add_series({"name": "사용자", "categories": [sn, 5, 1, 4 + fk, 1], "values": [sn, 5, 2, 4 + fk, 2], "points": [{"fill": {"color": T.seq_color(.3 + .65 * i / (fk - 1))}} for i in range(fk)],
                   "data_labels": {"value": True, "num_format": "#,##0", "position": "inside_end", "font": {"name": FN, "size": 11, "bold": True, "color": "#FFFFFF"}, "custom": [({"delete": True} if v / vmax < .14 else {}) for _, v in fs]}})
    style_chart(fc, 760, 380); fc.set_legend({"none": True})
    fc.set_y_axis({"reverse": True, "num_font": {"name": FN, "size": 12, "color": C["ink2"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
    fc.set_x_axis({"visible": False, "min": 0, "max": vmax, "major_gridlines": {"visible": False}})
    ws.insert_chart("B" + str(9 + fk), fc)


# ---------- donut ----------
def x_donut(ch):
    d, o = ch["data"], ch.get("options", {}); it = d["items"]; k = len(it); u = o.get("unit", ""); tot = sum(v for _, v in it)
    ws, sn = sheet(ch); ws.set_column("B:B", 14); ws.set_column("C:D", 12)
    ws.write(4, 1, "구분", head_l); ws.write(4, 2, f"값 ({u})" if u else "값", head_f); ws.write(4, 3, "비중", head_f)
    for i, (nm, v) in enumerate(it): ws.write(5 + i, 1, nm, txt_f); ws.write(5 + i, 2, v, num_f); ws.write_formula(5 + i, 3, f"=C{6 + i}/SUM($C$6:$C${5 + k})", F(num_format="0%"), v / tot)
    ws.write(5 + k, 1, "합계", F(bold=True, top=1, top_color=C["grid"])); ws.write_formula(5 + k, 2, f"=SUM(C6:C{5 + k})", F(bold=True, num_format="#,##0", top=1, top_color=C["grid"]), tot)
    dc = wb.add_chart({"type": "doughnut"})
    dc.add_series({"name": "값", "categories": [sn, 5, 1, 4 + k, 1], "values": [sn, 5, 2, 4 + k, 2], "points": [{"fill": {"color": C["s"][i]}, "border": {"color": C["surface"], "width": 2.5}} for i in range(k)]})
    dc.set_hole_size(72); style_chart(dc, 560, 380); dc.set_legend({"position": "right", "font": {"name": FN, "size": 12, "color": C["ink"]}})
    ws.insert_chart("F5", dc)


# ---------- treemap (대체: 개요 + 데이터 막대) ----------
def x_treemap(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); G = d["groups"]
    ws, sn = sheet(ch, "(대체) 왼쪽 [-]/[+]로 접고 펼침, 막대 길이 = 값"); ws.set_column("B:B", 22); ws.set_column("C:D", 10); ws.set_column("E:E", 34)
    for j, h in enumerate(["그룹 / 항목", f"값 ({u})" if u else "값", "비중"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    gmax = max(c[1] for g in G for c in g["children"]) * 1.2; r = 5; grp_rows = []; flatv = {}
    for gi, g in enumerate(G):
        gr = r; kids = r + 1; ke = r + len(g["children"]); gs = sum(c[1] for c in g["children"]); flatv[gr] = gs; grp_rows.append(gr)
        ws.write(gr, 1, g["name"], F(bold=True)); ws.write_formula(gr, 2, f"=SUM(C{kids + 1}:C{ke + 1})", F(bold=True, num_format="#,##0"), gs)
        for ci, (nm, v) in enumerate(g["children"]):
            rr = kids + ci; ws.set_row(rr, None, None, {"level": 1}); ws.write(rr, 1, nm, F(indent=2, font_color=C["ink2"])); ws.write(rr, 2, v, num_f); flatv[rr] = v
        ws.conditional_format(kids, 2, ke, 2, {"type": "data_bar", "bar_solid": True, "bar_color": C["s"][gi], "bar_no_border": True, "min_type": "num", "min_value": 0, "max_type": "num", "max_value": gmax})
        r = ke + 1
    GT = sum(flatv[g] for g in grp_rows); tot_r = r; ws.write(tot_r, 1, "합계", F(bold=True, top=1, top_color=C["grid"]))
    ws.write_formula(tot_r, 2, "=" + "+".join(f"C{x + 1}" for x in grp_rows), F(bold=True, num_format="#,##0", top=1, top_color=C["grid"]), GT)
    for rr in range(5, tot_r): ws.write_formula(rr, 3, f"=C{rr + 1}/$C${tot_r + 1}", F(num_format="0%", font_color=C["ink2"]), flatv[rr] / GT)
    ws.outline_settings(True, False, False, False)
    ws.write(tot_r + 2, 1, "※ 엑셀 네이티브 트리맵은 xlsxwriter 미지원 → 개요(그룹) + 데이터 막대로 대체. 진짜 트리맵이 필요하면 PPT/HTML 버전 사용.", src_f)


# ---------- tree (대체: 개요 들여쓰기) ----------
def x_tree(ch):
    ws, sn = sheet(ch, "(대체) 개요(그룹)로 하위 요인을 접고 펼칩니다"); ws.set_column("B:B", 30); ws.set_column("C:C", 14); ws.write(4, 1, "지표", head_l); ws.write(4, 2, "값", head_f)
    row = [5]
    def put(nd, dep):
        r_ = row[0]; row[0] += 1; hl = nd.get("hl") or dep == 0
        ws.set_row(r_, None, None, {"level": dep} if dep else {}); ws.write(r_, 1, ("└ " if dep else "") + nd["name"], F(indent=dep * 2, bold=hl, font_color=C["ink"] if hl else C["ink2"]))
        ws.write(r_, 2, nd["value"], F(align="right", bold=True, font_color=C["s"][0] if hl and dep else C["ink"]))
        for k_ in nd.get("children", []): put(k_, dep + 1)
    put(ch["data"]["tree"], 0); ws.outline_settings(True, False, False, False)


# ---------- map (타일 그리드: 한국 시도) ----------
TILES = {"인천": (0, 1), "서울": (0, 2), "강원": (0, 3), "경기": (1, 2), "충북": (1, 3), "경북": (1, 4), "충남": (2, 1), "세종": (2, 2), "대전": (2, 3), "대구": (2, 4),
         "전북": (3, 2), "경남": (3, 3), "울산": (3, 4), "전남": (4, 1), "광주": (4, 2), "부산": (4, 4), "제주": (6, 1)}


def x_map(ch):
    if ch.get("geo") != "korea_provinces": print(f"[skip] {ch['id']}: xlsx 타일 지도는 korea_provinces만 지원"); return
    vals = ch["data"]["values"]; o = ch.get("options", {}); u = o.get("unit", ""); met = o.get("metric", "값")
    ws, sn = sheet(ch, "타일 지도(위치는 대략적) — 값을 바꾸면 색이 갱신됩니다"); ws.set_column("B:H", 12.5)
    order = sorted(vals.items(), key=lambda a: -a[1]); rank_row = {nm: 22 + i for i, (nm, _) in enumerate(order)}
    ws.write(20, 1, o.get("row_label", "지역"), head_l); ws.write(20, 2, f"{met} ({u})" if u else met, head_f)
    for nm, v in order: ws.write(rank_row[nm], 1, nm, txt_f); ws.write(rank_row[nm], 2, v, num_f)
    cells = []
    for nm, (tr, tc) in TILES.items():
        if nm not in vals: continue
        r_, c_ = 5 + tr * 2, 1 + tc; ws.set_row(r_, 30); ws.set_row(r_ + 1, 4)
        ws.write_formula(r_, c_, f"={rc(rank_row[nm], 2)}", F(num_format=f'"{nm}  "0"{u}"', bold=True, align="center", font_size=12), vals[nm]); cells.append(rc(r_, c_))
    rngs = " ".join(cells); mid = sorted(vals.values())[int(len(vals) * .55)]
    ws.conditional_format("B6:F17", {"type": "3_color_scale", "min_color": T.SEQ[0], "mid_color": T.SEQ[7], "max_color": T.SEQ[12], "mid_type": "percentile", "mid_value": 55, "multi_range": rngs})
    ws.conditional_format("B6:F17", {"type": "cell", "criteria": ">=", "value": mid, "format": wb.add_format({"font_color": "#FFFFFF"}), "multi_range": rngs})


# ---------- waterfall (네이티브 누적 막대: 기준(투명) + 증가 + 감소 + 합계, 수식으로 자동 계산) ----------
def x_waterfall(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); st = d["steps"]; k = len(st)
    ws, sn = sheet(ch, "증감 값을 바꾸면 누계·차트가 갱신됩니다"); ws.set_column("B:B", 12); ws.set_column("C:H", 11)
    for j, h in enumerate(["단계", f"값 ({u})" if u else "값", "누계", "기준(보조)", "증가", "감소", "합계"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    cum = 0; wdec = any(round(r[1] * 1e6) % 1000000 for r in st); num_f = F(num_format="#,##0.0" if wdec else "#,##0")
    for i, r in enumerate(st):
        r_ = 5 + i; tot = len(r) > 2; prev = cum; cum = r[1] if tot else cum + r[1]; ws.write(r_, 1, r[0], F(bold=tot)); ws.write(r_, 2, r[1], F(num_format="#,##0.0;−#,##0.0" if wdec else "#,##0;−#,##0", bold=tot))
        ws.write_formula(r_, 3, f"=C{r_ + 1}" if (tot or i == 0) else f"=D{r_}+C{r_ + 1}", num_f, cum)
        if tot: ws.write(r_, 4, 0, num_f); ws.write(r_, 5, None); ws.write(r_, 6, None); ws.write_formula(r_, 7, f"=C{r_ + 1}", num_f, r[1])
        else:
            ws.write_formula(r_, 4, f"=MIN(D{r_},D{r_ + 1})", num_f, min(prev, cum)); ws.write_formula(r_, 5, f"=IF(C{r_ + 1}>0,C{r_ + 1},NA())", num_f, r[1] if r[1] > 0 else "#N/A"); ws.write_formula(r_, 6, f"=IF(C{r_ + 1}<0,-C{r_ + 1},NA())", num_f, -r[1] if r[1] < 0 else "#N/A"); ws.write(r_, 7, None)
    ws.conditional_format(f"F6:G{5 + k}", {"type": "errors", "format": wb.add_format({"font_color": C["surface"]})})            # 보조 열의 #N/A는 숨김
    wc = wb.add_chart({"type": "column", "subtype": "stacked"}); cats = [sn, 5, 1, 4 + k, 1]
    wc.add_series({"name": "기준", "categories": cats, "values": [sn, 5, 4, 4 + k, 4], "fill": {"none": True}, "border": {"none": True}, "gap": 45})
    for nm, col, vc, fmt_ in (("증가", C["s"][0], 5, f'"+"#,##0{".0" if wdec else ""}'), ("감소", C["down"], 6, f'"−"#,##0{".0" if wdec else ""}'), ("합계", C["ink2"], 7, f'#,##0{".0" if wdec else ""}')):
        wc.add_series({"name": nm, "categories": cats, "values": [sn, 5, vc, 4 + k, vc], "fill": {"color": col}, "border": {"none": True}, "data_labels": {"value": True, "num_format": fmt_, "position": "inside_end", "font": {"name": FN, "size": 11, "bold": True, "color": "#FFFFFF"}}})
    style_chart(wc, 880, 400); wc.set_legend({"position": "top", "font": AXF, "delete_series": [0]})
    wc.set_x_axis({"num_font": AXF, "line": {"color": C["axis"]}, "major_tick_mark": "none"}); wc.set_y_axis({"num_font": AXF, "num_format": "#,##0", "line": {"none": True}, "min": 0, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
    ws.insert_chart("B" + str(8 + k), wc)


# ---------- wing (네이티브 클러스터 막대: 왼쪽은 보조 열(음수)) ----------
def x_wing(ch):
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); dg = o.get("digits", 1); R = len(d["rows"]); L, Rt = d["left"], d["right"]
    ws, sn = sheet(ch, "값을 바꾸면 차트가 갱신됩니다 (왼쪽 막대는 보조 열의 음수 값)"); ws.set_column("B:B", 10); ws.set_column("C:G", 12)
    nf = NF(dg, u)
    for j, h in enumerate([o.get("row_label", "구분"), L["name"], Rt["name"], "격차", f"{L['name']}(차트용 −)"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    for i, nm in enumerate(d["rows"]):
        r_ = 5 + i; ws.write(r_, 1, nm, F(bold=True)); ws.write(r_, 2, L["values"][i], F(num_format=nf)); ws.write(r_, 3, Rt["values"][i], F(num_format=nf))
        ws.write_formula(r_, 4, f"=D{r_ + 1}-C{r_ + 1}", F(num_format=f'+{NF(dg)};−{NF(dg)}', bold=True), Rt["values"][i] - L["values"][i]); ws.write_formula(r_, 5, f"=-C{r_ + 1}", F(num_format=nf, font_color=C["ink2"]), -L["values"][i])
    ws.conditional_format(f"E6:E{5 + R}", {"type": "formula", "criteria": f"=ABS(E6)=MAX(INDEX(ABS($E$6:$E${5 + R}),0))", "format": wb.add_format({"bold": True, "font_color": C["surface"], "bg_color": C["ink"]})})
    mx = max(max(L["values"]), max(Rt["values"])) * 1.45
    wc = wb.add_chart({"type": "bar"}); cats = [sn, 5, 1, 4 + R, 1]
    wc.add_series({"name": L["name"], "categories": cats, "values": [sn, 5, 5, 4 + R, 5], "fill": {"color": C["s"][0]}, "border": {"none": True}, "gap": 55, "overlap": 100, "data_labels": {"value": True, "num_format": f"{nf};{nf}", "position": "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}}})
    wc.add_series({"name": Rt["name"], "categories": cats, "values": [sn, 5, 3, 4 + R, 3], "fill": {"color": C["s"][1]}, "border": {"none": True}, "data_labels": {"value": True, "num_format": nf, "position": "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}}})
    style_chart(wc, 820, 380); wc.set_legend({"position": "top", "font": AXF})
    wc.set_y_axis({"reverse": True, "label_position": "low", "num_font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
    wc.set_x_axis({"visible": False, "min": -mx, "max": mx, "major_gridlines": {"visible": False}})
    ws.insert_chart("B" + str(8 + R), wc)


# ---------- quadrant (네이티브 산점도 + 기준선 시리즈. 버블 크기는 엑셀 미지원 → 표의 크기 열 참조) ----------
def x_quadrant(ch):
    d, o = ch["data"], ch.get("options", {}); P = d["points"]; Q = o.get("quadrants", {}); xr, yr = ch["derived"]["x_ref"], ch["derived"]["y_ref"]
    ws, sn = sheet(ch, "(대체) 버블 크기는 엑셀 차트 미지원 → '크기' 열 참고. 사분면은 수식으로 자동 판정"); ws.set_column("B:B", 12); ws.set_column("C:Q", 11)
    cls = lambda p: ("t" if p["y"] >= yr else "b") + ("l" if p["x"] < xr else "r")
    grp = lambda p: p["status"] if p.get("status") in STATUS else ("tl" if cls(p) == "tl" else "br" if cls(p) == "br" else "rest")      # 판정 보류·데이터 부족은 따로(속 빈 표식)
    order = {"tl": 0, "br": 1, "rest": 2, "hold": 3, "lack": 4}; P = sorted(P, key=lambda p: (order[grp(p)], -p["x"])); k = len(P)
    has = lambda f: any(p.get(f) is not None for p in P); yci, xci, hs = has("y_lo"), has("x_lo"), any(p.get("status") in STATUS for p in P)
    cols = ([("항목", "name"), (o.get("x_label", "x"), "x"), (o.get("y_label", "y"), "y"), (o.get("size_label", "크기"), "size"), ("사분면", "q")] + ([("y 하한", "y_lo"), ("y 상한", "y_hi")] if yci else [])
            + ([("x 하한", "x_lo"), ("x 상한", "x_hi")] if xci else []) + ([("확률", "p")] if has("p") else []) + ([("표본", "n")] if has("n") else []) + ([("상태", "status")] if hs else [])
            + ([("y 수염 +", "yp"), ("y 수염 −", "ym")] if yci else []) + ([("x 수염 +", "xp"), ("x 수염 −", "xm")] if xci else []))
    X = {kk: 1 + j for j, (_, kk) in enumerate(cols)}; L = lambda kk: colname(X[kk])
    for j, (h, _) in enumerate(cols): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    nf1 = F(num_format="#,##0.0"); refrow = 6 + k                                                           # 기준선 행 (엑셀 행 번호)
    def ref_cell(c, key, val):                                                                               # 평균·중앙값·숫자 기준을 스펙과 같게 (v1.0.5까지는 늘 AVERAGE)
        kind = o.get(key, "mean"); f_ = F(num_format="#,##0.0", bold=True, top=1, top_color=C["grid"])
        if kind in ("mean", "median"): ws.write_formula(5 + k, c, f"={'AVERAGE' if kind == 'mean' else 'MEDIAN'}({colname(c)}6:{colname(c)}{5 + k})", f_, val)
        else: ws.write(5 + k, c, val, f_)
    ws.write(5 + k, 1, "기준선", F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"])); ref_cell(X["x"], "x_ref", xr); ref_cell(X["y"], "y_ref", yr)
    for i, p in enumerate(P):
        r_ = 5 + i; R = r_ + 1; ws.write(r_, 1, p["name"], txt_f); ws.write(r_, X["x"], p["x"], nf1); ws.write(r_, X["y"], p["y"], nf1); ws.write(r_, X["size"], p.get("size", ""), nf1)
        xc, yc = L("x"), L("y")
        ws.write_formula(r_, X["q"], f'=IF({yc}{R}>=${yc}${refrow},IF({xc}{R}<${xc}${refrow},"{Q.get("tl", "tl")}","{Q.get("tr", "tr")}"),IF({xc}{R}<${xc}${refrow},"{Q.get("bl", "bl")}","{Q.get("br", "br")}"))', F(align="right"), Q.get(cls(p), cls(p)))
        for lo_k, hi_k, v_k, pk, mk in (("y_lo", "y_hi", "y", "yp", "ym"), ("x_lo", "x_hi", "x", "xp", "xm")):
            if lo_k in X and p.get(lo_k) is not None:
                ws.write(r_, X[lo_k], p[lo_k], nf1); ws.write(r_, X[hi_k], p[hi_k], nf1)
                ws.write_formula(r_, X[pk], f"={L(hi_k)}{R}-{L(v_k)}{R}", F(num_format="0.0#", font_color=C["ink2"]), p[hi_k] - p[v_k])
                ws.write_formula(r_, X[mk], f"={L(v_k)}{R}-{L(lo_k)}{R}", F(num_format="0.0#", font_color=C["ink2"]), p[v_k] - p[lo_k])
        if "p" in X and p.get("p") is not None: ws.write(r_, X["p"], p["p"], F(num_format="0.00"))
        if "n" in X and p.get("n") is not None: ws.write(r_, X["n"], p["n"], F(num_format="#,##0"))
        if hs: ws.write(r_, X["status"], STATUS.get(p.get("status"), ""), F(align="right", font_color=C["ink2"]))
    ymax = nice_ticks(0, max(max(p["y"], p.get("y_hi") or 0) for p in P) * 1.12, 5)[1]; xmax = nice_ticks(0, max(max(p["x"], p.get("x_hi") or 0) for p in P) * 1.1, 5)[1]
    hr = 8 + k; ws.write(hr, 1, "기준선(보조)", src_f); ws.write(hr, 2, xr); ws.write(hr, 3, 0); ws.write(hr + 1, 2, xr); ws.write(hr + 1, 3, ymax); ws.write(hr + 2, 2, 0); ws.write(hr + 2, 3, yr); ws.write(hr + 3, 2, xmax); ws.write(hr + 3, 3, yr)
    sc = wb.add_chart({"type": "scatter"}); ncls = 0
    for key, col, nm in (("tl", C["s"][0], Q.get("tl", "tl")), ("br", C["s"][1], Q.get("br", "br")), ("rest", C["mute"], "그 외"), ("hold", C["ink2"], STATUS["hold"]), ("lack", C["mute"], STATUS["lack"])):
        idx = [j for j, p in enumerate(P) if grp(p) == key]
        if not idx: continue
        ncls += 1; a, b = 5 + idx[0], 5 + idx[-1]
        mk = {"type": "circle", "size": 11, **({"fill": {"none": True}, "border": {"color": col, "width": 2, **({"dash_type": "dash"} if key == "lack" else {})}} if key in STATUS else {"fill": {"color": col}, "border": {"color": C["surface"], "width": 1.5}})}
        ser = {"name": nm, "categories": [sn, a, X["x"], b, X["x"]], "values": [sn, a, X["y"], b, X["y"]], "marker": mk,
               "data_labels": {"custom": [{"value": f"='{sn}'!$B${a + 1 + j}"} for j in range(b - a + 1)], "value": True, "position": "right", "font": {"name": FN, "size": 11, "bold": True, "color": C["ink"]}}}
        if yci: ser["y_error_bars"] = err_custom(sn, a, b, L("yp"), L("ym"), C["ink2"])
        if xci: ser["x_error_bars"] = err_custom(sn, a, b, L("xp"), L("xm"), C["ink2"])
        sc.add_series(ser)
    for a in (hr, hr + 2): sc.add_series({"name": "기준선", "categories": [sn, a, 2, a + 1, 2], "values": [sn, a, 3, a + 1, 3], "line": {"color": C["ink2"], "width": 1}, "marker": {"type": "none"}})
    style_chart(sc, 860, 420); sc.set_legend({"position": "top", "font": AXF, "delete_series": [ncls, ncls + 1]})
    sc.set_x_axis({"name": o.get("x_label", ""), "min": 0, "max": xmax, "num_font": AXF, "name_font": AXF, "line": {"color": C["axis"]}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
    sc.set_y_axis({"name": o.get("y_label", ""), "min": 0, "max": ymax, "num_font": AXF, "name_font": AXF, "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
    ws.insert_chart(colname(len(cols) + 2) + "5", sc)


# ---------- bullet (달성률 표 + 데이터 막대 + 네이티브 열 차트 + 100% 기준선) ----------
def x_bullet(ch):
    I = ch["data"]["items"]; k = len(I); ci = any(it.get("lo") is not None for it in I); hs = any(it.get("status") in STATUS for it in I)
    hp, hn = any(it.get("p") is not None for it in I), any(it.get("n") is not None for it in I)
    ws, sn = sheet(ch, "실적·목표를 바꾸면 달성률·상태·차트가 갱신됩니다" + (" (판정 보류·데이터 부족 행은 상태 고정)" if hs else "")); ws.set_column("B:B", 14); ws.set_column("C:P", 12)
    heads = ["항목", "실적", "목표", "낮을수록 좋음", "달성률", "상태", "기준(100%)"] + (["실적 하한", "실적 상한", "달성률 하한", "달성률 상한"] if ci else []) + (["확률"] if hp else []) + (["표본"] if hn else []) + (["수염 +", "수염 −"] if ci else [])
    for j, h in enumerate(heads): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
    X = {h: 1 + j for j, h in enumerate(heads)}; L = lambda h: colname(X[h])
    ach, pts, labs = [], [], []
    for i, it in enumerate(I):
        r_ = 5 + i; R = r_ + 1; a = (it["target"] / it["actual"]) if it.get("lower_is_better") else (it["actual"] / it["target"]); ach.append(a); u = it.get("unit", "")
        st = it.get("status") if it.get("status") in STATUS else None
        ws.write(r_, 1, it["name"], F(bold=True)); ws.write(r_, 2, it["actual"], F(num_format=NF(DG(it["actual"]), u))); ws.write(r_, 3, it["target"], F(num_format=NF(DG(it["target"]), u))); ws.write(r_, 4, "예" if it.get("lower_is_better") else "아니오", F(align="right", font_color=C["ink2"]))   # per cell: 99.5원 keeps its decimal, 1,200원 has no dot (v1.0.4 rounded 99.5 to 100)
        ws.write_formula(r_, 5, f'=IF(E{R}="예",D{R}/C{R},C{R}/D{R})', F(num_format="0%", bold=True), a)
        if st: ws.write(r_, 6, STATUS[st], F(align="right", bold=True))                                  # 판정 보류·데이터 부족은 달성·미달을 말하지 않는다
        else: ws.write_formula(r_, 6, f'=IF(F{R}>=1,"달성","미달")', F(align="right", bold=True), "달성" if a >= 1 else "미달")
        ws.write(r_, 7, 1, F(num_format="0%", font_color=C["ink2"]))
        if ci and it.get("lo") is not None:
            lo_c, hi_c, al, ah = L("실적 하한"), L("실적 상한"), L("달성률 하한"), L("달성률 상한")
            ws.write(r_, X["실적 하한"], it["lo"], F(num_format=NF(DG(it["lo"]), u))); ws.write(r_, X["실적 상한"], it["hi"], F(num_format=NF(DG(it["hi"]), u)))
            lo_a, hi_a = ((it["target"] / it["hi"], it["target"] / it["lo"]) if it.get("lower_is_better") else (it["lo"] / it["target"], it["hi"] / it["target"]))
            ws.write_formula(r_, X["달성률 하한"], f'=IF(E{R}="예",D{R}/{hi_c}{R},{lo_c}{R}/D{R})', F(num_format="0%"), lo_a)        # 낮을수록 좋은 지표는 실적 상한이 달성률 하한
            ws.write_formula(r_, X["달성률 상한"], f'=IF(E{R}="예",D{R}/{lo_c}{R},{hi_c}{R}/D{R})', F(num_format="0%"), hi_a)
            ws.write_formula(r_, X["수염 +"], f"={ah}{R}-F{R}", F(num_format="0.0%", font_color=C["ink2"]), hi_a - a); ws.write_formula(r_, X["수염 −"], f"=F{R}-{al}{R}", F(num_format="0.0%", font_color=C["ink2"]), a - lo_a)
        if hp and it.get("p") is not None: ws.write(r_, X["확률"], it["p"], F(num_format="0.00"))
        if hn and it.get("n") is not None: ws.write(r_, X["표본"], it["n"], F(num_format="#,##0"))
        col = C["s"][0] if a >= 1 else C["s"][1]
        pts.append(hollow_pt(st, C["ink2"]) if st else {"fill": {"color": col}})
        labs.append({"position": "inside_base", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"] if st else T.ink_on(col)}} if ci else None)
    ax_hi = max([1.3, max(ach) * 1.08] + ([(ws_hi) for ws_hi in [((it["target"] / it["lo"]) if it.get("lower_is_better") else (it["hi"] / it["target"])) * 1.04 for it in I if it.get("lo") is not None]] if ci else []))
    ws.conditional_format(f"F6:F{5 + k}", {"type": "data_bar", "bar_solid": True, "bar_color": C["s"][1], "bar_no_border": True, "min_type": "num", "min_value": 0, "max_type": "num", "max_value": ax_hi})
    ws.conditional_format(f"G6:G{5 + k}", {"type": "cell", "criteria": "==", "value": '"달성"', "format": wb.add_format({"font_color": C["surface"], "bg_color": C["s"][0]})})
    ws.conditional_format(f"G6:G{5 + k}", {"type": "cell", "criteria": "==", "value": '"미달"', "format": wb.add_format({"font_color": "#FFFFFF", "bg_color": C["s"][1]})})
    for v_ in STATUS.values(): ws.conditional_format(f"G6:G{5 + k}", {"type": "cell", "criteria": "==", "value": f'"{v_}"', "format": wb.add_format({"font_color": T.ink_on(C["mute"]), "bg_color": C["mute"]})})
    ser = {"name": "달성률", "categories": [sn, 5, 1, 4 + k, 1], "values": [sn, 5, 5, 4 + k, 5], "gap": 70, "points": pts,
           "data_labels": {"value": True, "num_format": "0%", "position": "inside_base" if ci else "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}, **({"custom": labs} if ci else {})}}
    if ci: ser["y_error_bars"] = err_custom(sn, 5, 4 + k, L("수염 +"), L("수염 −"), C["ink"])          # 달성률 구간 수염 (라벨은 막대 안 아래쪽)
    bc = wb.add_chart({"type": "column"}); bc.add_series(ser)
    ln = wb.add_chart({"type": "line"}); ln.add_series({"name": "목표(100%)", "categories": [sn, 5, 1, 4 + k, 1], "values": [sn, 5, 7, 4 + k, 7], "line": {"color": C["ink"], "width": 2.25}, "marker": {"type": "none"}})
    bc.combine(ln); style_chart(bc, 820, 360); bc.set_legend({"position": "top", "font": AXF})
    bc.set_y_axis({"min": 0, "max": max(1.4, math.ceil(ax_hi * 10) / 10), "num_format": "0%", "num_font": AXF, "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}}); bc.set_x_axis({"num_font": AXF, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
    ws.insert_chart("B" + str(8 + k), bc)


# ---------- bump (네이티브 라인: 순위 축 반전) ----------
def x_bump(ch):
    d, o = ch["data"], ch.get("options", {}); S = d["series"]; m = len(d["x"]); k = len(S); hl = o.get("highlight")
    ws, sn = sheet(ch, "순위를 바꾸면 차트가 갱신됩니다"); ws.set_column("B:B", 12); ws.set_column("C:H", 9)
    ws.write(4, 1, "항목", head_l)
    for j, x in enumerate(d["x"]): ws.write(4, 2 + j, x, head_f)
    for i, s_ in enumerate(S):
        ws.write(5 + i, 1, s_["name"], F(bold=s_["name"] == hl))
        for j, r in enumerate(s_["ranks"]): ws.write(5 + i, 2 + j, r, F(align="right", bold=s_["name"] == hl))
    lc = wb.add_chart({"type": "line"})
    for i, s_ in enumerate(S):
        h = s_["name"] == hl; col = C["s"][0] if h else C["mute"]
        lc.add_series({"name": [sn, 5 + i, 1], "categories": [sn, 4, 2, 4, 1 + m], "values": [sn, 5 + i, 2, 5 + i, 1 + m], "line": {"color": col, "width": 3.5 if h else 2},
                       "marker": {"type": "circle", "size": 14, "fill": {"color": col}, "border": {"color": C["surface"], "width": 1.5}}, "data_labels": {"value": True, "position": "center", "font": {"name": FN, "size": 11, "bold": True, "color": "#FFFFFF" if h else "#191919"}}})
    style_chart(lc, 820, 380); lc.set_legend({"position": "right", "font": AXF})
    lc.set_y_axis({"reverse": True, "min": .5, "max": k + .5, "major_unit": 1, "label_position": "none", "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
    lc.set_x_axis({"num_font": AXF, "line": {"color": C["axis"]}, "major_tick_mark": "none", "label_position": "low"})
    ws.insert_chart("B" + str(8 + k), lc)


# ---------- 등록 ----------
RENDERERS = {"line": x_line, "heatmap": x_heatmap, "bars": x_bars, "funnel": x_funnel, "donut": x_donut, "treemap": x_treemap, "tree": x_tree, "map": x_map, "bubbles": None, "waterfall": x_waterfall, "wing": x_wing, "quadrant": x_quadrant, "bullet": x_bullet, "bump": x_bump}

for ch in SPEC["charts"]:
    fn = RENDERERS.get(ch["type"])
    if fn is None: print(f"[skip] {ch['id']} ({ch['type']}): xlsx 미지원 형태"); continue
    fn(ch)
wb.close(); print(out)
