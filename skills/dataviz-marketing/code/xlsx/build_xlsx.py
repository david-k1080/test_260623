"""마케팅 차트 7종 → XLSX (엑셀 네이티브 우선).
 - 라인(+캠페인 구간 음영)/랭킹바/도넛: 네이티브 차트 (데이터 수정 → 차트 즉시 반영)
 - 교차분석: 조건부 서식 컬러스케일 + 평균 수식
 - 트리맵·트리: xlsxwriter에 네이티브 트리맵이 없어 '그룹(개요) + 데이터 막대'로 대체
 - 지도: 17개 시도 타일 그리드 + 컬러스케일 (셀 값이 곧 데이터)
실행: python3 build_xlsx.py [테마id]  →  ../../showcase/xlsx/<테마id>.xlsx  (기본 cloud)
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell as rc
import tokens as T

THEME = sys.argv[1] if len(sys.argv) > 1 else 'cloud'
T.use_theme(THEME)
D, _ = T.load(); C = T.LIGHT
out = pathlib.Path(__file__).resolve().parents[2] / "showcase" / "xlsx" / f"{THEME}.xlsx"; out.parent.mkdir(exist_ok=True)
wb = xlsxwriter.Workbook(out)
FN = T.FONT
F = lambda **k: wb.add_format({"font_name": FN, "font_size": 11, "font_color": C["ink"], "valign": "vcenter", **k})
title_f, sub_f = F(bold=True, font_size=20), F(font_color=C["ink2"], font_size=12)
head_f = F(bold=True, font_color=C["ink2"], bottom=1, bottom_color=C["axis"], align="right"); head_l = F(bold=True, font_color=C["ink2"], bottom=1, bottom_color=C["axis"])
txt_f = F(); num_f = F(num_format="#,##0"); src_f = F(font_color=C["ink2"], font_size=10)
AX = dict(font=dict(name=FN, size=11, color=C["ink2"]))


def sheet(name, title, sub):
    ws = wb.add_worksheet(name); ws.hide_gridlines(2); ws.set_landscape(); ws.fit_to_pages(1, 1); ws.set_column("A:A", 2); ws.set_row(0, 34)
    ws.write("B1", title, title_f); ws.write("B2", sub, sub_f); ws.write("B3", "출처: 샘플 데이터 (가상)", src_f); return ws


def style_chart(ch, w=860, h=380):
    ch.set_size({"width": w, "height": h}); ch.set_chartarea({"border": {"none": True}, "fill": {"none": True}}); ch.set_plotarea({"fill": {"none": True}})
    ch.set_title({"none": True})


# ---------- 1. 시계열 ----------
ws = sheet("01_시계열", "7월 여름 캠페인을 기점으로 매출이 전년 대비 격차를 벌렸다 — 11월 현재 +36%", "월별 매출 (억 원), 2026 vs 2025  ·  표의 값을 바꾸면 차트가 갱신됩니다")
ws.set_column("B:B", 8); ws.set_column("C:F", 12)
for j, h in enumerate(["월", "2026", "2025", "캠페인 구간"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
b = D["campaign"]; m = len(D["months"])
for i, mo in enumerate(D["months"]):
    r = 5 + i; ws.write(r, 1, mo, txt_f); ws.write(r, 2, D["revenue"]["2026"][i], num_f); ws.write(r, 3, D["revenue"]["2025"][i], num_f)
    if b["from"] <= i <= b["to"]: ws.write(r, 4, 100, num_f)                 # 막대 높이 = 축 최댓값 → 구간 음영
ws.write(5 + m, 1, "전년 대비", txt_f); ws.write_formula(5 + m, 2, f"=C{5 + m}/D{5 + m}-1", F(num_format="+0.0%;-0.0%", bold=True, font_color=C["s"][0]), D["revenue"]["2026"][-1] / D["revenue"]["2025"][-1] - 1)
band = wb.add_chart({"type": "column"}); band.add_series({"name": "캠페인 구간", "categories": ["01_시계열", 5, 1, 4 + m, 1], "values": ["01_시계열", 5, 4, 4 + m, 4],
                                                             "fill": {"color": C["ink"], "transparency": 94}, "border": {"none": True}, "gap": 0})
ln = wb.add_chart({"type": "line"})
for col, nm, color, w in ((2, "2026", C["s"][0], 2.75), (3, "2025", C["mute"], 2)):
    ln.add_series({"name": nm, "categories": ["01_시계열", 5, 1, 4 + m, 1], "values": ["01_시계열", 5, col, 4 + m, col], "line": {"color": color, "width": w}, "marker": {"type": "none"},
                   "data_labels": {"value": True, "position": "right", "num_format": '0"억"', "font": {"name": FN, "size": 13, "bold": True, "color": C["ink"] if col == 2 else C["ink2"]},
                                   "custom": [{"delete": True}] * (m - 1)}})
band.combine(ln); style_chart(band)
band.set_y_axis({"min": 20, "max": 100, "major_unit": 20, "num_font": AX["font"], "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": C["grid"], "width": .75}}})
band.set_x_axis({"num_font": AX["font"], "line": {"color": C["axis"]}, "major_tick_mark": "none"})
band.set_legend({"position": "top", "font": AX["font"], "delete_series": [0]})
ws.insert_chart("G5", band)

# ---------- 2. 교차분석 ----------
X = D["crosstab"]; R, Cn = len(X["rows"]), len(X["cols"])
ws = sheet("02_교차분석", "전환은 20대 × SNS에서 가장 높고, 연령이 오를수록 오프라인으로 무게가 옮겨 간다", "연령대 × 채널 구매 전환율 (%)  ·  색은 조건부 서식(컬러 스케일)이라 값을 바꾸면 자동 갱신")
ws.set_column("B:B", 10); ws.set_column("C:G", 13); ws.set_column("H:H", 3); ws.set_column("I:I", 11)
ws.write(4, 1, "", head_l)
for j, c in enumerate(X["cols"]): ws.write(4, 2 + j, c, head_f)
ws.write(4, 3 + Cn, "평균", head_f)
cell_f = F(num_format='0.0"%"', bold=True, font_size=14, align="center"); avg_f = F(num_format='0.0"%"', font_color=C["ink2"], align="center"); avg_b = F(num_format='0.0"%"', bold=True, align="center")
for i, rname in enumerate(X["rows"]):
    r = 5 + i; ws.set_row(r, 38); ws.write(r, 1, rname, F(bold=True))
    for j in range(Cn): ws.write(r, 2 + j, X["values"][i][j], cell_f)
    ws.write_formula(r, 3 + Cn, f"=AVERAGE({rc(r, 2)}:{rc(r, 1 + Cn)})", avg_f, sum(X["values"][i]) / Cn)
ra = 5 + R; ws.write(ra, 1, "평균", F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"]))
for j in range(Cn): ws.write_formula(ra, 2 + j, f"=AVERAGE({rc(5, 2 + j)}:{rc(4 + R, 2 + j)})", avg_f, sum(X["values"][i][j] for i in range(R)) / R)
ws.write_formula(ra, 3 + Cn, f"=AVERAGE({rc(5, 2)}:{rc(4 + R, 1 + Cn)})", avg_b, sum(sum(r_) for r_ in X["values"]) / (R * Cn))
rng = f"{rc(5, 2)}:{rc(4 + R, 1 + Cn)}"; lo, hi = min(min(r) for r in X["values"]), max(max(r) for r in X["values"])
ws.conditional_format(rng, {"type": "3_color_scale", "min_color": T.SEQ[0], "mid_color": T.SEQ[7], "max_color": T.SEQ[12], "mid_type": "num", "mid_value": lo + (hi - lo) * .55})
ws.conditional_format(rng, {"type": "cell", "criteria": ">=", "value": lo + (hi - lo) * .42, "format": wb.add_format({"font_color": "#FFFFFF"})})   # 짙은 셀은 흰 글자
ws.conditional_format(rng, {"type": "top", "value": 1, "format": wb.add_format({"border": 1, "border_color": "#0B0B0B"})})
ws.write(7 + R, 1, "※ 굵은 테두리 = 최고 셀 · 컬러 스케일은 최솟값→최댓값 (옅음→짙음)", src_f)

# ---------- 3. 효율 비교 ----------
ws = sheet("03_효율비교", "검색·커머스가 평균의 1.5배 이상 효율 — 하위 3개 채널은 예산 재배분 후보", "채널별 ROAS (광고비 1원당 매출, 배)")
ws.set_column("B:B", 12); ws.set_column("C:C", 12)
items = sorted(D["roas"], key=lambda r: -r[1]); n = len(items)
ws.write(4, 1, "채널", head_l); ws.write(4, 2, "ROAS (x)", head_f)
for i, (nm, v) in enumerate(items): ws.write(5 + i, 1, nm, txt_f); ws.write(5 + i, 2, v, F(num_format='0.0"x"'))
ws.write(5 + n, 1, "평균", F(bold=True, font_color=C["ink2"], top=1, top_color=C["grid"])); ws.write_formula(5 + n, 2, f"=AVERAGE(C6:C{5 + n})", F(num_format='0.0"x"', bold=True, top=1, top_color=C["grid"]), sum(v for _, v in items) / n)
bc = wb.add_chart({"type": "bar"})
bc.add_series({"name": "ROAS", "categories": ["03_효율비교", 5, 1, 4 + n, 1], "values": ["03_효율비교", 5, 2, 4 + n, 2], "gap": 80,
               "points": [{"fill": {"color": C["s"][0] if i < 2 else C["mute"]}} for i in range(n)],
               "data_labels": {"value": True, "num_format": '0.0"x"', "position": "outside_end", "font": {"name": FN, "size": 12, "bold": True, "color": C["ink"]}}})
style_chart(bc, 760, 400); bc.set_legend({"none": True})
# 막대(bar) 차트는 xlsxwriter에서 축이 뒤바뀐다: y_axis = 세로 범주축, x_axis = 가로 값축
bc.set_y_axis({"reverse": True, "num_font": {"name": FN, "size": 12, "color": C["ink2"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
bc.set_x_axis({"visible": False, "min": 0, "max": 6, "major_gridlines": {"visible": False}})
ws.insert_chart("E5", bc)

# ---------- 3b. 퍼널 (네이티브: 보이지 않는 여백 + 값 누적 막대로 중앙 정렬) ----------
F_ = D["funnel"]; fs_ = F_["stages"]; fk = len(fs_)
ws = sheet("03b_퍼널", "가장 큰 이탈은 장바구니 이후 — 담은 10명 중 7명이 구매하지 않았다 (이탈 71.8%)", "단계별 사용자 수 (명), 클릭 이후  ·  " + F_["lead"] + "  ·  값을 바꾸면 차트·전환율이 갱신됩니다")
ws.set_column("B:B", 12); ws.set_column("C:G", 14)
for j, h in enumerate(["단계", "사용자 (명)", "전 단계 대비", "첫 단계 대비", "이탈 (명)", "차트용 여백"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
vmax = max(v for _, v in fs_)
for i, (nm, v) in enumerate(fs_):
    r_ = 5 + i; ws.write(r_, 1, nm, txt_f); ws.write(r_, 2, v, num_f)
    if i:
        ws.write_formula(r_, 3, f"=C{r_ + 1}/C{r_}", F(num_format="0.0%"), v / fs_[i - 1][1]); ws.write_formula(r_, 5, f"=C{r_}-C{r_ + 1}", num_f, fs_[i - 1][1] - v)
    else:
        ws.write(r_, 3, "—", F(align="right", font_color=C["ink2"])); ws.write(r_, 5, "—", F(align="right", font_color=C["ink2"]))
    ws.write_formula(r_, 4, f"=C{r_ + 1}/$C$6", F(num_format="0.0%"), v / fs_[0][1])
    ws.write_formula(r_, 6, f"=(MAX($C$6:$C${5 + fk})-C{r_ + 1})/2", F(num_format="#,##0", font_color=C["ink2"]), (vmax - v) / 2)
ws.conditional_format(f"D7:D{5 + fk}", {"type": "bottom", "value": 1, "format": wb.add_format({"bold": True, "font_color": C["surface"], "bg_color": C["ink"]})})   # 최저 전환 = 병목
ws.write(6 + fk, 1, "※ 진한 셀 = 최저 전환 단계(병목). '차트용 여백'은 막대를 가운데로 모으는 보조 열이며 차트에서 투명 처리됩니다.", src_f)
fc = wb.add_chart({"type": "bar", "subtype": "stacked"})
fc.add_series({"name": "여백", "categories": ["03b_퍼널", 5, 1, 4 + fk, 1], "values": ["03b_퍼널", 5, 6, 4 + fk, 6], "fill": {"none": True}, "border": {"none": True}, "gap": 40})
fc.add_series({"name": "사용자", "categories": ["03b_퍼널", 5, 1, 4 + fk, 1], "values": ["03b_퍼널", 5, 2, 4 + fk, 2],
               "points": [{"fill": {"color": T.seq_color(.3 + .65 * i / (fk - 1))}} for i in range(fk)],
               "data_labels": {"value": True, "num_format": "#,##0", "position": "inside_end", "font": {"name": FN, "size": 11, "bold": True, "color": "#FFFFFF"},
                               "custom": [({"delete": True} if v / vmax < .14 else {}) for _, v in fs_]}})   # 좁은 막대는 라벨 생략(표가 값을 보유) — 측정 후 라벨 원칙
style_chart(fc, 760, 380); fc.set_legend({"none": True})
fc.set_y_axis({"reverse": True, "num_font": {"name": FN, "size": 12, "color": C["ink2"]}, "line": {"color": C["axis"]}, "major_tick_mark": "none"})
fc.set_x_axis({"visible": False, "min": 0, "max": vmax, "major_gridlines": {"visible": False}})
ws.insert_chart("B" + str(9 + fk), fc)

# ---------- 4. 구성 비율 ----------
ws = sheet("04_구성비", "예산의 65%가 디지털 영상·검색·커머스 두 축에 쏠려 있다", "2026 매체군별 집행 예산 (억 원, 합계 100억)")
ws.set_column("B:B", 14); ws.set_column("C:D", 12)
ws.write(4, 1, "매체군", head_l); ws.write(4, 2, "예산 (억)", head_f); ws.write(4, 3, "비중", head_f); k = len(D["budget"])
for i, (nm, v) in enumerate(D["budget"]):
    ws.write(5 + i, 1, nm, txt_f); ws.write(5 + i, 2, v, num_f); ws.write_formula(5 + i, 3, f"=C{6 + i}/SUM($C$6:$C${5 + k})", F(num_format="0%"), v / sum(b_[1] for b_ in D["budget"]))
ws.write(5 + k, 1, "합계", F(bold=True, top=1, top_color=C["grid"])); ws.write_formula(5 + k, 2, f"=SUM(C6:C{5 + k})", F(bold=True, num_format="#,##0", top=1, top_color=C["grid"]), sum(b_[1] for b_ in D["budget"]))
dc = wb.add_chart({"type": "doughnut"})
dc.add_series({"name": "예산", "categories": ["04_구성비", 5, 1, 4 + k, 1], "values": ["04_구성비", 5, 2, 4 + k, 2],
               "points": [{"fill": {"color": C["s"][i]}, "border": {"color": "#FFFFFF", "width": 2.5}} for i in range(k)]})
dc.set_hole_size(72); style_chart(dc, 560, 380); dc.set_legend({"position": "right", "font": {"name": FN, "size": 12, "color": C["ink"]}})
ws.insert_chart("F5", dc)

# ---------- 5. 트리맵(대체): 그룹 + 데이터 막대 ----------
ws = sheet("05_트리맵(대체)", "유튜브 한 매체가 전체의 20% — 상위 3개 매체가 절반에 육박한다 (46%)", "매체군 › 매체별 집행 예산 (억 원)  ·  왼쪽 [-]/[+]로 접고 펼침, 막대 길이 = 예산")
ws.set_column("B:B", 22); ws.set_column("C:C", 10); ws.set_column("D:D", 10); ws.set_column("E:E", 34)
for j, h in enumerate(["매체군 / 매체", "예산 (억)", "비중"]): ws.write(4, 1 + j, h, head_l if j == 0 else head_f)
r = 5; first_total_row = None; grp_rows = []
for gi, g in enumerate(D["treemap"]):
    gr = r; kids = r + 1; ke = r + len(g["children"]); ws.write(gr, 1, g["name"], F(bold=True)); ws.write_formula(gr, 2, f"=SUM(C{kids + 1}:C{ke + 1})", F(bold=True, num_format="#,##0"), sum(c_[1] for c_ in g["children"])); grp_rows.append(gr)
    for ci, (nm, v) in enumerate(g["children"]):
        rr = kids + ci; ws.set_row(rr, None, None, {"level": 1}); ws.write(rr, 1, nm, F(indent=2, font_color=C["ink2"])); ws.write(rr, 2, v, num_f)
    ws.conditional_format(kids, 2, ke, 2, {"type": "data_bar", "bar_solid": True, "bar_color": C["s"][gi], "bar_no_border": True, "bar_only": False, "min_type": "num", "min_value": 0, "max_type": "num", "max_value": 24})
    r = ke + 1
tot_r = r; ws.write(tot_r, 1, "합계", F(bold=True, top=1, top_color=C["grid"])); GT = sum(c_[1] for g_ in D["treemap"] for c_ in g_["children"])
ws.write_formula(tot_r, 2, "=" + "+".join(f"C{x + 1}" for x in grp_rows), F(bold=True, num_format="#,##0", top=1, top_color=C["grid"]), GT)
flatv = {}; rr_ = 5
for g_ in D["treemap"]:
    flatv[rr_] = sum(c_[1] for c_ in g_["children"]); rr_ += 1
    for c_ in g_["children"]: flatv[rr_] = c_[1]; rr_ += 1
for rr in range(5, tot_r):
    ws.write_formula(rr, 3, f"=C{rr + 1}/$C${tot_r + 1}", F(num_format="0%", font_color=C["ink2"]), flatv[rr] / GT)
ws.outline_settings(True, False, False, False)
ws.write(tot_r + 2, 1, "※ 엑셀 네이티브 트리맵은 xlsxwriter 미지원 → 개요(그룹) + 데이터 막대로 대체. 진짜 트리맵이 필요하면 PPT/HTML 버전 사용.", src_f)

# ---------- 6. KPI 트리(대체): 개요 들여쓰기 ----------
ws = sheet("06_KPI트리", "매출 95억의 가장 큰 레버는 유료 검색 유입 — 방문자 축이 성장을 이끈다", "매출 = 방문자 × 구매전환율 × 객단가  ·  개요(그룹)로 하위 요인을 접고 펼칩니다")
ws.set_column("B:B", 30); ws.set_column("C:C", 14); ws.write(4, 1, "지표", head_l); ws.write(4, 2, "값", head_f)
row = [5]
def put(nd, d):
    r_ = row[0]; row[0] += 1; hl = nd.get("hl") or d == 0
    ws.set_row(r_, None, None, {"level": d} if d else {}); ws.write(r_, 1, ("└ " if d else "") + nd["name"], F(indent=d * 2, bold=hl, font_color=C["ink"] if hl else C["ink2"]))
    ws.write(r_, 2, nd["value"], F(align="right", bold=True, font_color=C["s"][0] if hl and d else C["ink"]))
    for k_ in nd.get("children", []): put(k_, d + 1)
put(D["tree"], 0); ws.outline_settings(True, False, False, False)

# ---------- 7. 지도(타일 그리드) ----------
ws = sheet("07_지도", "브랜드 인지도는 수도권이 앞서고 전남·전북·제주가 가장 낮다", "시도별 브랜드 인지도 (%)  ·  타일 지도(위치는 대략적) — 값을 바꾸면 색이 갱신됩니다")
ws.set_column("B:H", 12.5)
TILES = {"인천": (0, 1), "서울": (0, 2), "강원": (0, 3), "경기": (1, 2), "충북": (1, 3), "경북": (1, 4), "충남": (2, 1), "세종": (2, 2), "대전": (2, 3), "대구": (2, 4),
         "전북": (3, 2), "경남": (3, 3), "울산": (3, 4), "전남": (4, 1), "광주": (4, 2), "부산": (4, 4), "제주": (6, 1)}
order = sorted(D["map"].items(), key=lambda a: -a[1]); rank_row = {nm: 22 + i for i, (nm, _) in enumerate(order)}
ws.write(20, 1, "시도", head_l); ws.write(20, 2, "인지도 (%)", head_f)                  # 데이터 표: 타일 아래 (행 높이 충돌 방지)
for nm, v in order: ws.write(rank_row[nm], 1, nm, txt_f); ws.write(rank_row[nm], 2, v, num_f)
cells = []
for nm, (tr, tc) in TILES.items():
    r_, c_ = 5 + tr * 2, 1 + tc; ws.set_row(r_, 30); ws.set_row(r_ + 1, 4)
    ws.write_formula(r_, c_, f"={rc(rank_row[nm], 2)}", F(num_format=f'"{nm}  "0"%"', bold=True, align="center", font_size=12), D["map"][nm]); cells.append(rc(r_, c_))
rngs = " ".join(cells)
ws.conditional_format("B6:F17", {"type": "3_color_scale", "min_color": T.SEQ[0], "mid_color": T.SEQ[7], "max_color": T.SEQ[12], "mid_type": "percentile", "mid_value": 55, "multi_range": rngs})
ws.conditional_format("B6:F17", {"type": "cell", "criteria": ">=", "value": 50, "format": wb.add_format({"font_color": "#FFFFFF"}), "multi_range": rngs})

wb.close(); print(out)
