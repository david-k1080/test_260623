"""마케팅 차트 7종 → PPTX (네이티브 차트 우선, 불가능한 형태는 '편집 가능한 도형'으로).
 - 라인/랭킹바/도넛: PowerPoint 네이티브 차트 (데이터 편집 가능)
 - 히트맵/트리맵/트리/지도: 도형 (텍스트·색 편집 가능, 데이터 연동은 없음)
실행: python3 build_pptx.py [테마id] [dark] [soft]  →  ../../showcase/pptx/<테마id>[-dark][-soft].pptx  (기본: cloud, 라이트, 크리스프)
"""
import sys, pathlib, copy
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_TICK_MARK, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
import tokens as T

THEME = sys.argv[1] if len(sys.argv) > 1 else 'cloud'
DARK = 'dark' in sys.argv[2:]                     # 다크는 선택 (기본 라이트)
SOFT = 'soft' in sys.argv[2:]                     # 소프트(곡선·글로우)는 선택 (기본 크리스프)
T.use_theme(THEME, dark=DARK)
D, GEO = T.load()
C = T.LIGHT
RGB = lambda h: RGBColor.from_string(h.lstrip("#").upper())
SW, SH = 13.333, 7.5
CX, CY, CW, CH = 0.67, 2.25, 12.0, 4.55          # 차트 영역 (inch)

prs = Presentation(); prs.slide_width = Inches(SW); prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def style_run(r, size, bold=False, color=C["ink"]):
    f = r.font; f.size = Pt(size); f.bold = bold; f.color.rgb = RGB(color); f.name = T.FONT
    rPr = r._r.get_or_add_rPr()                      # 한글 글꼴(ea) 지정 — latin만 지정하면 한글이 기본체로 떨어진다
    for tag in ("a:ea", "a:cs"):
        e = rPr.find(qn(tag))
        if e is None: e = etree.SubElement(rPr, qn(tag))
        e.set("typeface", T.FONT)


def tbox(sl, x, y, w, h, s, size=14, bold=False, color=C["ink"], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        txt, sz, b, col = (ln if isinstance(ln, tuple) else (ln, size, bold, color))
        r = p.add_run(); r.text = txt; style_run(r, sz, b, col)
    if name: tb.name = name
    return tb


def rect(sl, x, y, w, h, fill, radius=None, shape=None, name=None, line=None):
    sp = sl.shapes.add_shape(shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE), Inches(x), Inches(y), Inches(w), Inches(h))
    if radius and sp.adjustments: sp.adjustments[0] = min(.5, radius / min(w, h))
    sp.fill.solid(); sp.fill.fore_color.rgb = RGB(fill)
    if line: sp.line.color.rgb = RGB(line[0]); sp.line.width = Pt(line[1])
    else: sp.line.fill.background()
    sp.shadow.inherit = False
    if name: sp.name = name
    return sp


def alpha(sp, pct):
    clr = sp.fill._xPr.find(qn("a:solidFill"))[0]; etree.SubElement(clr, qn("a:alpha")).set("val", str(int(pct * 1000)))


def glow(sl, x, y, w, h, color, center_alpha, name):
    """방사형 투명 그라데이션 타원 — 중심 불투명도 → 가장자리 0 (HTML의 radial-gradient 글로우와 같은 느낌)."""
    sp = rect(sl, x, y, w, h, color, shape=MSO_SHAPE.OVAL, name=name)
    spPr = sp._element.spPr; old = spPr.find(qn("a:solidFill")); idx = list(spPr).index(old); spPr.remove(old)
    xml = (f'<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" rotWithShape="1"><a:gsLst>'
           f'<a:gs pos="0"><a:srgbClr val="{color.lstrip("#").upper()}"><a:alpha val="{int(center_alpha * 1000)}"/></a:srgbClr></a:gs>'
           f'<a:gs pos="100000"><a:srgbClr val="{color.lstrip("#").upper()}"><a:alpha val="0"/></a:srgbClr></a:gs></a:gsLst>'
           f'<a:path path="circle"><a:fillToRect l="50000" t="50000" r="50000" b="50000"/></a:path></a:gradFill>')
    spPr.insert(idx, etree.fromstring(xml)); return sp


def frame(eyebrow, title, sub, n):
    sl = prs.slides.add_slide(BLANK)
    sl.background.fill.solid(); sl.background.fill.fore_color.rgb = RGB(C["surface"])
    if SOFT:                                                                                                         # 소프트: 모서리 타원 글로우 + 알약 칩
        glow(sl, SW - 5.4, -2.6, 8.4, 5.4, C["decor"][0], 22, "glow_1")
        glow(sl, -3.6, SH - 2.7, 8.0, 5.2, C["decor"][1], 18, "glow_2")
        w = .42 + .105 * len(eyebrow)
        chip = rect(sl, .6, .42, w, .34, C["s"][0], radius=.17, name="eyebrow_chip"); alpha(chip, 12)
        rect(sl, .74, .55, .08, .08, C["s"][0], shape=MSO_SHAPE.OVAL, name="eyebrow_dot")
        tbox(sl, .93, .485, w, .25, eyebrow, 11, True, C["ink"], name="eyebrow")
    else:                                                                                                            # 크리스프(기본): 짧은 강조 막대 + 텍스트
        rect(sl, .67, .62, .32, .055, C["s"][0], radius=.03, name="eyebrow_bar")
        tbox(sl, 1.1, .54, 6, .25, eyebrow, 11, True, C["ink2"], name="eyebrow")
    tbox(sl, .67, 1.0, 12, .85, title, 26 if len(title) <= 40 else 23, True, C["ink"], name="title")        # 긴 제목은 한 줄에 맞게 축소
    tbox(sl, .67, 1.86, 12, .3, sub, 14, False, C["ink2"], name="subtitle")
    ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(.67), Inches(6.95), Inches(SW - .67), Inches(6.95)); ln.line.color.rgb = RGB(C["grid"]); ln.line.width = Pt(.75)
    tbox(sl, .67, 7.03, 9, .25, "출처: 샘플 데이터 (가상)", 10, False, C["ink2"], name="source")
    tbox(sl, SW - 1.67, 7.03, 1, .25, str(n), 10, False, C["ink2"], PP_ALIGN.RIGHT, name="page")
    return sl


def plot_layout(chart, x, y, w, h):
    """플롯 영역을 비율로 고정 → 도형 오버레이(구간 음영·콜아웃)를 정확히 맞출 수 있다."""
    pa = chart._chartSpace.find(".//" + qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    if old is not None: pa.remove(old)
    lay = etree.SubElement(pa, qn("c:layout")); pa.remove(lay); pa.insert(0, lay)
    ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, val in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"), ("x", x), ("y", y), ("w", w), ("h", h)):
        etree.SubElement(ml, qn("c:" + tag)).set("val", str(val))


def base_chart_style(ch, size=12):
    ch.has_title = False                              # 제목은 슬라이드 액션 타이틀이 담당 (자동 제목 방지)
    ch.font.name = T.FONT; ch.font.size = Pt(size); ch.font.color.rgb = RGB(C["ink2"])
    rPr = ch.font._element
    for d in rPr.iter(qn("a:defRPr")):
        for tag in ("a:ea", "a:cs"):
            e = d.find(qn(tag))
            if e is None: e = etree.SubElement(d, qn(tag))
            e.set("typeface", T.FONT)


def hairline(axis, color):
    axis.format.line.color.rgb = RGB(color); axis.format.line.width = Pt(.75)


# ---------- 1. 시계열 (네이티브 라인) ----------
def s_line(n):
    sl = frame("01  시계열 분석", "7월 여름 캠페인을 기점으로 매출이 전년 대비 격차를 벌렸다 — 11월 현재 +36%", "월별 매출 (억 원), 2026 vs 2025", n)
    m = len(D["months"]); PX, PY, PW, PH = .06, .12, .84, .76
    gx, gy, gw, gh = CX + CW * PX, CY + CH * PY, CW * PW, CH * PH
    b = D["campaign"]                                                      # 캠페인 구간 음영 (차트 뒤)
    rect(sl, gx + gw * b["from"] / m, gy, gw * (b["to"] - b["from"] + 1) / m, gh, C["ink"], radius=.06, name="campaign_band").fill.fore_color.brightness = 0
    band = sl.shapes[-1]; sf = band.fill._xPr.find(qn("a:solidFill"))[0]; etree.SubElement(sf, qn("a:alpha")).set("val", "5000")
    tbox(sl, gx + gw * b["from"] / m + .1, gy + .08, 2, .25, b["label"], 11, True, C["ink2"])
    cd = CategoryChartData(); cd.categories = D["months"]
    cd.add_series("2026", D["revenue"]["2026"]); cd.add_series("2025", D["revenue"]["2025"])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = "chart_revenue"
    base_chart_style(ch); plot_layout(ch, PX, PY, PW, PH)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(12)
    va, ca = ch.value_axis, ch.category_axis
    va.minimum_scale, va.maximum_scale, va.major_unit = 20, 100, 20
    va.major_gridlines.format.line.color.rgb = RGB(C["grid"]); va.major_gridlines.format.line.width = Pt(.75); va.format.line.fill.background()
    va.major_tick_mark = XL_TICK_MARK.NONE; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"])
    for s, col, w in ((ch.plots[0].series[0], C["s"][0], 2.75), (ch.plots[0].series[1], C["mute"], 2)):
        s.smooth = False; s.format.line.color.rgb = RGB(col); s.format.line.width = Pt(w); s.marker.style = XL_MARKER_STYLE.NONE
        last = s.points[m - 1]; last.marker.style = XL_MARKER_STYLE.CIRCLE; last.marker.size = 9
        last.marker.format.fill.solid(); last.marker.format.fill.fore_color.rgb = RGB(col); last.marker.format.line.color.rgb = RGB(C["surface"]); last.marker.format.line.width = Pt(2)
        dl = last.data_label; dl.position = XL_LABEL_POSITION.RIGHT; tf = dl.text_frame; tf.text = f"{s.values[-1]:.0f}억"
        r = tf.paragraphs[0].runs[0]; style_run(r, 15, True, C["ink"] if col == C["s"][0] else C["ink2"])
    px = gx + gw * (m - .5) / m                                              # 콜아웃 알약
    pill = rect(sl, px - .8, CY - .02, 1.6, .3, C["ink"], radius=.15, name="callout")
    tf = pill.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = "전년 대비 +36%"; style_run(r, 12, True, C["surface"])
    return sl


# ---------- 2. 교차분석 히트맵 (도형) ----------
def s_heat(n):
    sl = frame("02  교차분석", "전환은 20대 × SNS에서 가장 높고, 연령이 오를수록 오프라인으로 무게가 옮겨 간다", "연령대 × 채널 구매 전환율 (%)", n)
    X = D["crosstab"]; rows, cols, v = X["rows"], X["cols"], X["values"]; R, Cn = len(rows), len(cols)
    flat = [a for r in v for a in r]; mn, mx = min(flat), max(flat)
    lx, tx, ty, tot = CX + .9, CY + .15, CY + .55, .95; cw = (CW - .9 - tot - .15) / Cn; ch_ = (CH - .55 - .85) / R
    best = max(((i, j) for i in range(R) for j in range(Cn)), key=lambda t: v[t[0]][t[1]])
    for j, c in enumerate(cols): tbox(sl, lx + j * cw, tx + .05, cw, .3, c, 14, True, C["ink"], PP_ALIGN.CENTER)
    tbox(sl, lx + Cn * cw + .15, tx + .05, tot, .3, "평균", 13, True, C["ink2"], PP_ALIGN.CENTER)
    for i, r in enumerate(rows):
        tbox(sl, CX, ty + i * ch_, .75, ch_, r, 14, True, C["ink"], PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        for j in range(Cn):
            val = v[i][j]; fill = T.seq_color((val - mn) / (mx - mn))
            sp = rect(sl, lx + j * cw + .02, ty + i * ch_ + .02, cw - .04, ch_ - .04, fill, radius=(.16 if SOFT else .04), name=f"cell_{r}_{cols[j]}")
            if (i, j) == best: sp.line.color.rgb = RGB(T.ink_on(fill)); sp.line.width = Pt(2)
            tf = sp.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            rr = p.add_run(); rr.text = f"{val:.1f}%"; style_run(rr, 18, True, T.ink_on(fill))
        tbox(sl, lx + Cn * cw + .15, ty + i * ch_, tot, ch_, f"{sum(v[i]) / Cn:.1f}%", 15, False, C["ink2"], PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    yb = ty + R * ch_ + .12
    ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(lx), Inches(yb - .06), Inches(CX + CW), Inches(yb - .06)); ln.line.color.rgb = RGB(C["grid"]); ln.line.width = Pt(.75)
    tbox(sl, CX, yb, .75, .3, "평균", 13, True, C["ink2"], PP_ALIGN.RIGHT)
    for j in range(Cn): tbox(sl, lx + j * cw, yb, cw, .3, f"{sum(v[i][j] for i in range(R)) / R:.1f}%", 15, False, C["ink2"], PP_ALIGN.CENTER)
    tbox(sl, lx + Cn * cw + .15, yb, tot, .3, f"{sum(flat) / len(flat):.1f}%", 15, True, C["ink"], PP_ALIGN.CENTER)
    gl = lx; gyy = CY + CH - .15                                                # 스케일 범례
    tbox(sl, gl, gyy - .02, .5, .22, f"{mn:.1f}%", 11, False, C["ink2"])
    for k in range(20): rect(sl, gl + .55 + k * .09, gyy + .02, .09, .09, T.seq_color(k / 19), name="legend")
    tbox(sl, gl + .55 + 20 * .09 + .08, gyy - .02, .5, .22, f"{mx:.1f}%", 11, False, C["ink2"])
    tbox(sl, gl + 3.6, gyy - .02, 3, .22, "※ 테두리 = 최고 셀", 11, False, C["ink2"])


# ---------- 3. 효율 비교 (네이티브 막대) ----------
def s_bar(n):
    avg = sum(r[1] for r in D["roas"]) / len(D["roas"])
    sl = frame("03  효율 비교", "검색·커머스가 평균의 1.5배 이상 효율 — 하위 3개 채널은 예산 재배분 후보", "채널별 ROAS (광고비 1원당 매출, 배)", n)
    items = sorted(D["roas"], key=lambda r: -r[1])
    cd = CategoryChartData(); cd.categories = [r[0] for r in items]; cd.add_series("ROAS", [r[1] for r in items])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(CX), Inches(CY + .2), Inches(CW), Inches(CH - .2), cd); ch = gf.chart; gf.name = "chart_roas"
    base_chart_style(ch, 14); ch.has_legend = False
    PX, PY, PW, PH = .08, .02, .84, .96; plot_layout(ch, PX, PY, PW, PH)
    pl = ch.plots[0]; pl.gap_width = 90; pl.vary_by_categories = False
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order = True; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"]); ca.tick_labels.font.size = Pt(14); ca.tick_labels.font.color.rgb = RGB(C["ink2"])
    va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0; va.maximum_scale = 6
    s = pl.series[0]
    for i in range(len(items)):
        pt = s.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGB(C["s"][0] if i < 2 else C["mute"])
    pl.has_data_labels = True; dls = pl.data_labels; dls.number_format = '0.0"x"'; dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
    dls.font.size = Pt(14); dls.font.bold = True; dls.font.color.rgb = RGB(C["ink"]); dls.font.name = T.FONT
    gx, gw = CX + CW * PX, CW * PW; rx = gx + gw * avg / 6                      # 평균 기준선
    ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(rx), Inches(CY + .2 + (CH - .2) * PY), Inches(rx), Inches(CY + .2 + (CH - .2) * (PY + PH))); ln.line.color.rgb = RGB(C["ink2"]); ln.line.width = Pt(1); ln.name = "avg_line"
    tbox(sl, rx - .8, CY - .02, 1.6, .22, f"평균 {avg:.1f}x", 12, True, C["ink2"], PP_ALIGN.CENTER)


# ---------- 3b. 퍼널 (도형: 막대 + 리본 + 전환 칩) ----------
def s_funnel(n):
    F = D["funnel"]; st = F["stages"]; k = len(st); v0 = st[0][1]
    sl = frame("03b  퍼널 전환", "가장 큰 이탈은 장바구니 이후 — 담은 10명 중 7명이 구매하지 않았다 (이탈 71.8%)", "단계별 사용자 수 (명), 클릭 이후 · 막대 너비 = 사용자 수", n)
    colL, colR = 2.3, 2.9; cx = CX + colL + (CW - colL - colR) / 2; fullW = CW - colL - colR - .1; top = CY + .3; pitch = (CH - .35) / k; th = .26
    conv = [None] + [st[i][1] / st[i - 1][1] for i in range(1, k)]; worst = min(range(2, k), key=lambda i: conv[i]) if k > 2 else 1
    col = lambda i: T.seq_color(.3 + .65 * (i / (k - 1)))
    yT = lambda i: top + i * pitch + (pitch - th) / 2; wOf = lambda i: max(.1, fullW * st[i][1] / v0)
    tbox(sl, CX, CY, 6, .25, F["lead"], 12, False, C["ink2"], name="lead")
    tbox(sl, CX + CW - colR + .15, CY, 2.7, .25, "전 단계 대비 전환", 11, False, C["ink2"], name="chip_header")
    for i in range(k - 1):                                                                       # 리본: 막대 뒤
        ya, yb = yT(i) + th, yT(i + 1); L1, R1, L2, R2 = cx - wOf(i) / 2, cx + wOf(i) / 2, cx - wOf(i + 1) / 2, cx + wOf(i + 1) / 2
        fb = sl.shapes.build_freeform(Inches(L1), Inches(ya), scale=1.0); fb.add_line_segments([(Inches(L2), Inches(yb)), (Inches(R2), Inches(yb)), (Inches(R1), Inches(ya))], close=True)
        rb = fb.convert_to_shape(); rb.name = f"ribbon_{i + 1}"; rb.fill.solid(); rb.fill.fore_color.rgb = RGB(col(i + 1)); rb.line.fill.background(); rb.shadow.inherit = False
        alpha(rb, 34 if i + 1 == worst else 15)
    for i, (name, v) in enumerate(st):
        yc = yT(i) + th / 2; w = wOf(i)
        rect(sl, cx - w / 2, yT(i), w, th, col(i), radius=(th / 2 if SOFT else .04), name=f"bar_{name}")
        chipc = rect(sl, CX, yc - .13, .26, .26, col(i), shape=MSO_SHAPE.OVAL, name=f"ordinal_{i + 1}")                # 서수 칩
        tf = chipc.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER; rr = pp.add_run(); rr.text = str(i + 1); style_run(rr, 11, True, T.ink_on(col(i)))
        tbox(sl, CX + .38, yc - .27, 1.9, .26, name, 14, True, C["ink"], name=f"stage_{name}")
        tbox(sl, CX + .38, yc - .02, 1.9, .26, f"{v:,}{F['unit']}", 14, True, C["ink"], name=f"count_{name}")
        if i:
            ym = (yT(i - 1) + th + yT(i)) / 2; isW = i == worst; txt = f"{conv[i] * 100:.1f}%"; cw = .22 + .1 * len(txt); chipX = CX + CW - colR + .15
            edge = cx + (wOf(i - 1) + wOf(i)) / 4 + .06
            ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(edge), Inches(ym), Inches(chipX - .06), Inches(ym)); ln.line.color.rgb = RGB(C["axis"]); ln.line.width = Pt(.75); ln.name = f"leader_{i}"
            rect(sl, edge - .035, ym - .035, .07, .07, col(i), shape=MSO_SHAPE.OVAL, name=f"leader_dot_{i}")
            ch = rect(sl, chipX, ym - .15, cw, .3, C["ink"] if isW else C["grid"], radius=(.15 if SOFT else .06), name=f"conv_chip_{i}")
            tf = ch.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER; rr = pp.add_run(); rr.text = txt; style_run(rr, 13, True, C["surface"] if isW else C["ink"])
            tbox(sl, chipX + cw + .1, ym - .11, 1.7, .22, f"이탈 {st[i - 1][1] - v:,}" + (" · 병목" if isW else ""), 11, isW, C["ink"] if isW else C["ink2"], name=f"leak_{i}")


# ---------- 4. 도넛 (네이티브) ----------
def s_donut(n):
    sl = frame("04  구성 비율", "예산의 65%가 디지털 영상·검색·커머스 두 축에 쏠려 있다", "2026 매체군별 집행 예산 (억 원, 합계 100억)", n)
    cd = CategoryChartData(); cd.categories = [r[0] for r in D["budget"]]; cd.add_series("예산", [r[1] for r in D["budget"]])
    size = 4.5; gf = sl.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(CX + .1), Inches(CY + .1), Inches(size), Inches(size), cd); ch = gf.chart; gf.name = "chart_budget"
    base_chart_style(ch); ch.has_legend = False; plot_layout(ch, .03, .03, .94, .94)
    pl = ch.plots[0]; pl.vary_by_categories = True
    dn = pl._element; hs = dn.find(qn("c:holeSize"))
    if hs is None: hs = etree.SubElement(dn, qn("c:holeSize"))
    hs.set("val", "74")
    for i in range(len(D["budget"])):
        pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGB(C["s"][i]); pt.format.line.color.rgb = RGB(C["surface"]); pt.format.line.width = Pt(2.5)
    cxm = CX + .1 + size / 2
    tbox(sl, cxm - 1.2, CY + .1 + size / 2 - .55, 2.4, .3, "총 집행", 14, False, C["ink2"], PP_ALIGN.CENTER)
    tbox(sl, cxm - 1.5, CY + .1 + size / 2 - .28, 3, .8, "100억", 44, True, C["ink"], PP_ALIGN.CENTER)
    lx, ly = 7.2, CY + .75
    for i, (name, v) in enumerate(D["budget"]):
        y = ly + i * .72
        rect(sl, lx, y + .06, .17, .17, C["s"][i], radius=.04, name=f"swatch_{name}")
        tbox(sl, lx + .35, y, 2.6, .3, name, 15, False, C["ink"]); tbox(sl, lx + 3.0, y, 1.0, .3, f"{v}억", 15, True, C["ink"], PP_ALIGN.RIGHT); tbox(sl, lx + 4.1, y, .8, .3, f"{v}%", 14, False, C["ink2"], PP_ALIGN.RIGHT)
        ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(lx), Inches(y + .5), Inches(lx + 4.9), Inches(y + .5)); ln.line.color.rgb = RGB(C["grid"]); ln.line.width = Pt(.75)


# ---------- 5. 트리맵 (도형) ----------
def s_treemap(n):
    sl = frame("05  트리맵", "유튜브 한 매체가 전체의 20% — 상위 3개 매체가 절반에 육박한다 (46%)", "매체군 › 매체별 집행 예산 (억 원)", n)
    gs = [dict(g=g, k=k, v=sum(c[1] for c in g["children"])) for k, g in enumerate(D["treemap"])]; gs.sort(key=lambda a: -a["v"]); grand = sum(g["v"] for g in gs)
    W_, H_ = CW, CH - .1; G = .1; HEAD = .34
    for g in T.squarify(gs, 0, 0, W_, H_):
        gx = g["x"] + (G / 2 if g["x"] > 0 else 0); gy = g["y"] + (G / 2 if g["y"] > 0 else 0)
        gw = g["w"] - (G / 2 if g["x"] > 0 else 0) - (G / 2 if g["x"] + g["w"] < W_ - .01 else 0); gh = g["h"] - (G / 2 if g["y"] > 0 else 0) - (G / 2 if g["y"] + g["h"] < H_ - .01 else 0)
        col = C["s"][g["k"]]
        rect(sl, CX + gx, CY + gy + .06, .13, .13, col, radius=.03); tbox(sl, CX + gx + .22, CY + gy, 3, .28, g["g"]["name"], 14, True, C["ink"])
        tbox(sl, CX + gx + gw - 2, CY + gy, 2, .28, f'{g["v"]}억 · {g["v"] / grand * 100:.0f}%', 12, False, C["ink2"], PP_ALIGN.RIGHT)
        kids = T.squarify([dict(n=c[0], v=c[1]) for c in sorted(g["g"]["children"], key=lambda c: -c[1])], gx, gy + HEAD, gw, gh - HEAD)
        for k in kids:
            x, y, w, h = CX + k["x"] + .015, CY + k["y"] + .015, k["w"] - .03, k["h"] - .03
            sp = rect(sl, x, y, w, h, col, radius=(.12 if SOFT else .03), name=f'{g["g"]["name"]}_{k["n"]}')
            tf = sp.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = Inches(.1); tf.margin_top = Inches(.08); tf.vertical_anchor = MSO_ANCHOR.TOP
            fg = T.ink_on(col); big = w >= .9 and h >= .62
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT; r = p.add_run(); r.text = k["n"]; style_run(r, 14 if big else 12, True, fg)
            if big: p2 = tf.add_paragraph(); r2 = p2.add_run(); r2.text = f'{k["v"]}억'; style_run(r2, 13, False, fg)
            elif h < .4 or w < .6: sp.text_frame.text = ""     # 안 맞으면 비움 (이름은 개체 이름에 보존)


# ---------- 6. KPI 트리 (도형 + 곡선 커넥터) ----------
def s_tree(n):
    sl = frame("06  KPI 드라이버 트리", "매출 95억의 가장 큰 레버는 유료 검색 유입 — 방문자 축이 성장을 이끈다", "매출 = 방문자 × 구매전환율 × 객단가", n)
    root = copy.deepcopy(D["tree"]); leaves = []
    def walk(nd, d):
        nd["d"] = d
        if "children" not in nd: leaves.append(nd)
        else: [walk(k, d + 1) for k in nd["children"]]
    walk(root, 0); depth = max(l["d"] for l in leaves); x0, x1 = CX + .3, CX + CW - 1.8; dx = (x1 - x0) / depth; y0, y1 = CY + .35, CY + CH - .25; dy = (y1 - y0) / (len(leaves) - 1)
    for i, l in enumerate(leaves): l["y"] = y0 + i * dy
    def place(nd):
        nd["x"] = x0 + nd["d"] * dx
        if "children" in nd: [place(k) for k in nd["children"]]; nd["y"] = (nd["children"][0]["y"] + nd["children"][-1]["y"]) / 2
    place(root); nodes, links = [], []
    def col(nd):
        nodes.append(nd)
        for k in nd.get("children", []): links.append((nd, k)); col(k)
    col(root)
    for p, k in sorted(links, key=lambda a: 1 if a[1].get("hl") else 0):
        cn = sl.shapes.add_connector(MSO_CONNECTOR.CURVE, Inches(p["x"]), Inches(p["y"]), Inches(k["x"]), Inches(k["y"]))
        cn.line.color.rgb = RGB(C["s"][0] if k.get("hl") else C["axis"]); cn.line.width = Pt(2.75 if k.get("hl") else 1.5); cn.name = f'link_{p["name"]}_{k["name"]}'
    for nd in nodes:
        hl = nd.get("hl") or nd["d"] == 0; r = .085 if hl else .065
        rect(sl, nd["x"] - r, nd["y"] - r, 2 * r, 2 * r, C["s"][0] if hl else C["mute"], shape=MSO_SHAPE.OVAL, line=(C["surface"], 2), name=f'node_{nd["name"]}')
        if "children" in nd:
            tbox(sl, nd["x"] - 1, nd["y"] - .5, 2, .22, nd["name"], 13, hl, C["ink"] if hl else C["ink2"], PP_ALIGN.CENTER)
            tbox(sl, nd["x"] - 1, nd["y"] - .3, 2, .24, nd["value"], 15, True, C["ink"], PP_ALIGN.CENTER)
        else:
            tbox(sl, nd["x"] + .18, nd["y"] - .2, 1.6, .22, nd["name"], 13, hl, C["ink"] if hl else C["ink2"])
            tbox(sl, nd["x"] + .18, nd["y"] + .02, 1.6, .24, nd["value"], 14, True, C["ink"])


# ---------- 7. 지도 (프리폼 도형) ----------
def s_map(n):
    sl = frame("07  지역 분석", "브랜드 인지도는 수도권이 앞서고 전남·전북·제주가 가장 낮다", "시도별 브랜드 인지도 (%)", n)
    import math
    rings = lambda f: [f["coords"]] if f["type"] == "Polygon" else f["coords"]
    pts = [p for f in GEO for poly in rings(f) for p in poly[0]]
    lo = (min(p[0] for p in pts), min(p[1] for p in pts)); hi = (max(p[0] for p in pts), max(p[1] for p in pts)); k = math.cos(math.radians(36))
    sc = min(5.2 / ((hi[0] - lo[0]) * k), (CH - .1) / (hi[1] - lo[1])); ox = CX + .3; oy = CY
    P = lambda x, y: (ox + (x - lo[0]) * k * sc, oy + (hi[1] - y) * sc)
    vals = D["map"]; mn, mx = min(vals.values()), max(vals.values()); order = sorted(vals.items(), key=lambda a: -a[1])
    for f in GEO:
        v = vals[f["name"]]; fill = T.seq_color((v - mn) / (mx - mn)); fb = None
        for poly in rings(f):
            ring = [P(*c) for c in poly[0]]
            if len(ring) < 12: continue                                         # 점 섬 제거
            if fb is None: fb = sl.shapes.build_freeform(Inches(ring[0][0]), Inches(ring[0][1]), scale=1.0)
            else: fb.move_to(Inches(ring[0][0]), Inches(ring[0][1]))
            fb.add_line_segments([(Inches(a), Inches(b)) for a, b in ring[1:]], close=True)
        sp = fb.convert_to_shape(); sp.name = f'map_{f["name"]}'; sp.fill.solid(); sp.fill.fore_color.rgb = RGB(fill); sp.line.color.rgb = RGB(C["surface"]); sp.line.width = Pt(1); sp.shadow.inherit = False
    lx = CX + 6.1; tbox(sl, lx, CY, 3, .22, "인지도 순위", 11, False, C["ink2"]); rh = min(.27, (CH - .35) / 17)
    for i, (nm, v) in enumerate(order):
        y = CY + .3 + i * rh; fill = T.seq_color((v - mn) / (mx - mn)); bw = (5.9 - 1.5) * v / mx
        tbox(sl, lx, y, .3, rh, str(i + 1), 11, False, C["ink2"], anchor=MSO_ANCHOR.MIDDLE); tbox(sl, lx + .3, y, .7, rh, nm, 13, i < 3, C["ink"] if i < 3 else C["ink2"], anchor=MSO_ANCHOR.MIDDLE)
        rect(sl, lx + 1.1, y + rh / 2 - .045, bw, .09, fill, radius=.045, name=f"bar_{nm}"); tbox(sl, lx + 1.1 + bw + .08, y, .6, rh, f"{v}%", 12, True, C["ink"] if i < 3 else C["ink2"], anchor=MSO_ANCHOR.MIDDLE)


if __name__ == "__main__":
    for i, f in enumerate((s_line, s_heat, s_bar, s_funnel, s_donut, s_treemap, s_tree, s_map), 1): f(i)
    out = pathlib.Path(__file__).resolve().parents[2] / "showcase" / "pptx" / f"{THEME}{'-dark' if DARK else ''}{'-soft' if SOFT else ''}.pptx"; out.parent.mkdir(exist_ok=True)
    for sl in prs.slides:                                   # 커넥터에 테마 그림자가 붙는 것을 제거
        for sh in sl.shapes:
            if sh._element.tag.endswith("}sp") and sh._element.find(qn("p:style")) is not None:
                sh._element.remove(sh._element.find(qn("p:style")))        # 도형 그림자(테마 effectRef) 제거 — 채움·선·글자색은 모두 명시했다
            if sh._element.tag.endswith("}cxnSp"):
                sp = sh._element.spPr
                if sp.find(qn("a:effectLst")) is None: etree.SubElement(sp, qn("a:effectLst"))
                st = sh._element.find(qn("p:style"))
                if st is not None: sh._element.remove(st)       # 테마 effectRef(그림자) 제거 — 선 색·굵기는 명시했으므로 안전
    prs.save(out); print(out)
