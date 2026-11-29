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
    allv = [v for s in S for v in s["values"]]; lo, hi, step = nice_ticks(min(allv) * .8, max(allv) * 1.05)
    for i, x in enumerate(d["x"]):
        r = 5 + i; ws.write(r, 1, x, txt_f)
        for k, s in enumerate(S): ws.write(r, 2 + k, s["values"][i], num_f)
        if b and b["from"] <= i <= b["to"]: ws.write(r, 2 + ns, hi, num_f)                    # 막대 높이 = 축 최댓값 → 구간 음영
    if ns == 2: ws.write(5 + m, 1, "증감", txt_f); ws.write_formula(5 + m, 2, f"=C{5 + m}/D{5 + m}-1", F(num_format="+0.0%;-0.0%", bold=True, font_color=C["s"][0]), S[0]["values"][-1] / S[1]["values"][-1] - 1)
    cats = [sn, 5, 1, 4 + m, 1]
    ln = wb.add_chart({"type": "line"})
    for k, s in enumerate(S):
        col = C["mute"] if s.get("muted") else C["s"][k]
        ln.add_series({"name": [sn, 4, 2 + k], "categories": cats, "values": [sn, 5, 2 + k, 4 + m, 2 + k], "line": {"color": col, "width": 2 if s.get("muted") else 2.75}, "marker": {"type": "none"},
                       "data_labels": {"value": True, "position": "right", "num_format": f'0"{u}"' if u else "0", "font": {"name": FN, "size": 13, "bold": True, "color": C["ink2"] if s.get("muted") else C["ink"]}, "custom": [{"delete": True}] * (m - 1)}})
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
    nf = f'0.{"0" * dg}"{u}"' if dg else f'0"{u}"'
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
    d, o = ch["data"], ch.get("options", {}); u = o.get("unit", ""); dg = o.get("digits", 1); hl = o.get("highlight", 1); met = o.get("metric", "값")
    items = sorted(d["items"], key=lambda r: -r[1]); n = len(items); nf = f'0.{"0" * dg}"{u}"'
    ws, sn = sheet(ch); ws.set_column("B:C", 12)
    ws.write(4, 1, "항목", head_l); ws.write(4, 2, f"{met} ({u})" if u else met, head_f)
    for i, (nm, v) in enumerate(items): ws.write(5 + i, 1, nm, txt_f); ws.write(5 + i, 2, v, F(num_format=nf))
    ws.write(5 + n, 1, "평균", F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"])); ws.write_formula(5 + n, 2, f"=AVERAGE(C6:C{5 + n})", F(num_format=nf, bold=True, top=1, top_color=C["grid"]), sum(v for _, v in items) / n)
    bc = wb.add_chart({"type": "bar"})
    bc.add_series({"name": met, "categories": [sn, 5, 1, 4 + n, 1], "values": [sn, 5, 2, 4 + n, 2], "gap": 80, "points": [{"fill": {"color": C["s"][0] if i < hl else C["mute"]}} for i in range(n)],
                   "data_labels": {"value": True, "num_format": nf, "position": "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}}})
    style_chart(bc, 760, 400); bc.set_legend({"none": True})
    bc.set_y_axis({"reverse": True, "num_font": {"name": FN, "size": 12, "color": C["ink2"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})   # bar 차트: y_axis = 세로 범주축
    bc.set_x_axis({"visible": False, "min": 0, "max": math.ceil(items[0][1] * 1.15), "major_gridlines": {"visible": False}})
    ws.insert_chart("E5", bc)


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


# ---------- 등록 ----------
RENDERERS = {"line": x_line, "heatmap": x_heatmap, "bars": x_bars, "funnel": x_funnel, "donut": x_donut, "treemap": x_treemap, "tree": x_tree, "map": x_map, "bubbles": None}

for ch in SPEC["charts"]:
    fn = RENDERERS.get(ch["type"])
    if fn is None: print(f"[skip] {ch['id']} ({ch['type']}): xlsx 미지원 형태"); continue
    fn(ch)
wb.close(); print(out)
