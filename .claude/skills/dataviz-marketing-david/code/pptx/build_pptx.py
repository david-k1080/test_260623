"""차트 스펙(resolved) → PPTX (네이티브 차트 우선, 불가능한 형태는 '편집 가능한 도형'으로). 스펙 한 개가 HTML·PPT·엑셀을 모두 구동한다.
 - 라인/랭킹바/도넛: PowerPoint 네이티브 차트 (데이터 편집 가능)
 - 히트맵/트리맵/트리/지도: 도형 (텍스트·색 편집 가능, 데이터 연동은 없음)
실행: python3 build_pptx.py [테마id] [dark] [soft] [--spec 해석된스펙.json] [--out 출력.pptx]  →  ../../showcase/pptx/<테마id>[-dark][-soft].pptx  (기본: cloud, 라이트, 크리스프)
"""
import sys, pathlib, copy, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData, BubbleChartData
from pptx.enum.chart import XL_AXIS_CROSSES, XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_TICK_MARK, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
import tokens as T

_argv = list(sys.argv[1:])
def _opt(name):
    if name in _argv: i = _argv.index(name); v = _argv[i + 1]; del _argv[i:i + 2]; return v
SPEC_PATH, OUT_PATH = _opt("--spec"), _opt("--out")
DARK = "dark" in _argv; SOFT = "soft" in _argv                # 다크·소프트는 선택 (기본 라이트·크리스프)
THEME = next((a for a in _argv if a not in ("dark", "soft")), "cloud")
T.use_theme(THEME, dark=DARK)
SPEC = T.load_spec(SPEC_PATH)
C = T.LIGHT
RGB = lambda h: RGBColor.from_string(h.lstrip("#").upper())
SW, SH = 13.333, 7.5
CX, CY, CW, CH = 0.67, 2.25, 12.0, 4.55          # 차트 영역 (inch)

prs = Presentation(); prs.slide_width = Inches(SW); prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]
NF = lambda dg, u='': '#,##0' + ('.' + '0' * dg if dg else '') + (f'"{u}"' if u else '')
AUTO = lambda v: f"{v:,.2f}".rstrip('0').rstrip('.')                       # 값 그대로(소수 최대 2자리) + 천 단위 쉼표
STATUS = {"hold": "판정 보류", "lack": "데이터 부족"}                          # 속 빈 막대·점 (hold = 실선 테두리, lack = 점선·회색)


def err_bars(series, plus, minus, direction=None, color=None, width=1.25):
    """네이티브 오차 막대(사용자 지정 값). plus·minus = 점별 +·− 길이 (None이면 그 점은 값 없음 = 그리지 않음).
    python-pptx에 API가 없어 c:errBars를 직접 넣는다 — 차트를 옮기거나 크기를 바꿔도 수염이 따라간다."""
    def lit(vals):
        pts = "".join(f'<c:pt idx="{i}"><c:v>{v!r}</c:v></c:pt>' for i, v in enumerate(vals) if v is not None)
        return f'<c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="{len(vals)}"/>{pts}</c:numLit>'
    ns = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    el = etree.fromstring(f'<c:errBars {ns}>' + (f'<c:errDir val="{direction}"/>' if direction else '') + '<c:errBarType val="both"/><c:errValType val="cust"/><c:noEndCap val="0"/>'
                          f'<c:plus>{lit(plus)}</c:plus><c:minus>{lit(minus)}</c:minus>'
                          f'<c:spPr><a:ln w="{int(width * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{(color or C["ink"]).lstrip("#").upper()}"/></a:solidFill></a:ln></c:spPr></c:errBars>')
    ser = series._element
    anchor = next((e for e in (ser.find(qn(t)) for t in ("c:cat", "c:val", "c:xVal", "c:yVal")) if e is not None), None)   # 스키마 순서: … dLbls, trendline, errBars, cat/xVal …
    anchor.addprevious(el)


def hollow_fmt(fmt, status, col):
    """판정 보류 = 속 빈 실선(col), 데이터 부족 = 속 빈 점선(회색). 색만이 아니라 채움·선 모양으로도 구분된다."""
    from pptx.enum.dml import MSO_LINE
    fmt.fill.background(); ln = fmt.line
    if status == "lack": ln.color.rgb = RGB(C["mute"]); ln.width = Pt(1.75); ln.dash_style = MSO_LINE.DASH
    else: ln.color.rgb = RGB(col); ln.width = Pt(2)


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
    tbox(sl, .67, 7.03, 9, .25, SPEC["meta"].get("source", ""), 10, False, C["ink2"], name="source")
    tbox(sl, SW - 1.67, 7.03, 1, .25, str(n), 10, False, C["ink2"], PP_ALIGN.RIGHT, name="page")
    return sl


def frame_for(spec, n):
    return frame(spec.get("eyebrow", ""), spec["title"], spec.get("sub", ""), n)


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
def s_line(spec, n):
    d, o = spec["data"], spec.get("options", {}); S = d["series"]; unit = o.get("unit", "")
    sl = frame_for(spec, n)
    m = len(d["x"]); PX, PY, PW, PH = .06, .12, .84, .76
    gx, gy, gw, gh = CX + CW * PX, CY + CH * PY, CW * PW, CH * PH
    b = o.get("band")                                                      # 구간 음영 (차트 뒤)
    if b:
        rect(sl, gx + gw * b["from"] / m, gy, gw * (b["to"] - b["from"] + 1) / m, gh, C["ink"], radius=.06, name="band")
        sf = sl.shapes[-1].fill._xPr.find(qn("a:solidFill"))[0]; etree.SubElement(sf, qn("a:alpha")).set("val", "5000")
        tbox(sl, gx + gw * b["from"] / m + .1, gy + .08, 2, .25, b["label"], 11, True, C["ink2"])
    cd = CategoryChartData(); cd.categories = d["x"]
    for s_ in S: cd.add_series(s_["name"], s_["values"])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch); plot_layout(ch, PX, PY, PW, PH)
    ch.has_legend = len(S) > 1
    if ch.has_legend: ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(12)
    ch.plots[0].vary_by_categories = False
    va, ca = ch.value_axis, ch.category_axis
    allv = [v for s_ in S for v in s_["values"] if v is not None] + [r["value"] for r in o.get("refs", [])]; lo_, hi_, st_ = T.nice_ticks(min(allv) * .8, max(allv) * 1.05)
    va.minimum_scale, va.maximum_scale, va.major_unit = lo_, hi_, st_; va.tick_labels.number_format = '#,##0'; va.tick_labels.number_format_is_linked = False
    va.major_gridlines.format.line.color.rgb = RGB(C["grid"]); va.major_gridlines.format.line.width = Pt(.75); va.format.line.fill.background()
    va.major_tick_mark = XL_TICK_MARK.NONE; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"])
    for k_, (s, src_) in enumerate(zip(ch.plots[0].series, S)):
        col, w = (C["mute"], 2) if src_.get("muted") else (C["s"][k_], 2.75)
        s.smooth = False; s.format.line.color.rgb = RGB(col); s.format.line.width = Pt(w); s.marker.style = XL_MARKER_STYLE.NONE
        li = max(i for i, v in enumerate(src_["values"]) if v is not None)                                   # 결측이면 마지막 유효값에 라벨
        last = s.points[li]; last.marker.style = XL_MARKER_STYLE.CIRCLE; last.marker.size = 9
        last.marker.format.fill.solid(); last.marker.format.fill.fore_color.rgb = RGB(col); last.marker.format.line.color.rgb = RGB(C["surface"]); last.marker.format.line.width = Pt(2)
        dl = last.data_label; dl.position = XL_LABEL_POSITION.RIGHT; tf = dl.text_frame; tf.text = f"{s.values[li]:,.{1 if any(v % 1 for v in allv) else 0}f}{unit}"
        r = tf.paragraphs[0].runs[0]; style_run(r, 15, True, C["ink2"] if src_.get("muted") else C["ink"])
    tr = o.get("trend")
    if tr:                                                                   # 이동평균 추세선(네이티브 trendline)
        ser = ch.plots[0].series[tr.get("series", 0)]._element; cat = ser.find(qn("c:cat"))
        xml = (f'<c:trendline xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><c:name>{tr.get("label", "이동평균")}</c:name>'
               f'<c:spPr><a:ln w="19050"><a:solidFill><a:srgbClr val="{C["ink2"].lstrip("#").upper()}"/></a:solidFill></a:ln></c:spPr><c:trendlineType val="movingAvg"/><c:period val="{tr["window"]}"/><c:dispRSqr val="0"/><c:dispEq val="0"/></c:trendline>')
        cat.addprevious(etree.fromstring(xml))
    for r_ in [r for r in o.get("refs", []) if r.get("kind") == "hline"]:    # 기준선(hline)
        yy = gy + gh * (1 - (r_["value"] - lo_) / (hi_ - lo_))
        ln_ = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(gx), Inches(yy), Inches(gx + gw), Inches(yy)); ln_.line.color.rgb = RGB(C["ink2"]); ln_.line.width = Pt(1.25); ln_.name = "ref_hline"
        tbox(sl, gx + .08, yy - .24, 3, .22, r_.get("label", ""), 11, True, C["ink2"], name="ref_label")
    note = o.get("note")
    if note:                                                                 # 콜아웃 알약
        px = gx + gw * (note["i"] + .5) / m; pw = .4 + .1 * len(note["text"])
        pill = rect(sl, px - pw / 2, CY - .02, pw, .3, C["ink"], radius=.15, name="callout")
        tf = pill.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = note["text"]; style_run(r, 12, True, C["surface"])
    return sl


# ---------- 2. 교차분석 히트맵 (도형) ----------
def s_heat(spec, n):
    o = spec.get("options", {}); u, dg = o.get("unit", ""), o.get("digits", 1); fm = lambda x: f"{x:,.{dg}f}{u}"
    sl = frame_for(spec, n)
    X = spec["data"]; rows, cols, v = X["rows"], X["cols"], X["values"]; R, Cn = len(rows), len(cols)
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
            rr = p.add_run(); rr.text = fm(val); style_run(rr, 18, True, T.ink_on(fill))
        tbox(sl, lx + Cn * cw + .15, ty + i * ch_, tot, ch_, fm(sum(v[i]) / Cn), 15, False, C["ink2"], PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    yb = ty + R * ch_ + .12
    ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(lx), Inches(yb - .06), Inches(CX + CW), Inches(yb - .06)); ln.line.color.rgb = RGB(C["grid"]); ln.line.width = Pt(.75)
    tbox(sl, CX, yb, .75, .3, "평균", 13, True, C["ink2"], PP_ALIGN.RIGHT)
    for j in range(Cn): tbox(sl, lx + j * cw, yb, cw, .3, fm(sum(v[i][j] for i in range(R)) / R), 15, False, C["ink2"], PP_ALIGN.CENTER)
    tbox(sl, lx + Cn * cw + .15, yb, tot, .3, fm(sum(flat) / len(flat)), 15, True, C["ink"], PP_ALIGN.CENTER)
    gl = lx; gyy = CY + CH - .15                                                # 스케일 범례
    tbox(sl, gl, gyy - .02, .5, .22, fm(mn), 11, False, C["ink2"])
    for k in range(20): rect(sl, gl + .55 + k * .09, gyy + .02, .09, .09, T.seq_color(k / 19), name="legend")
    tbox(sl, gl + .55 + 20 * .09 + .08, gyy - .02, .5, .22, fm(mx), 11, False, C["ink2"])
    tbox(sl, gl + 3.6, gyy - .02, 3, .22, "※ 테두리 = 최고 셀", 11, False, C["ink2"])


# ---------- 3. 효율 비교 (네이티브 막대) ----------
def s_bar(spec, n):
    o = spec.get("options", {}); u, dg, hl_n, met, ref = o.get("unit", ""), o.get("digits", 1), o.get("highlight", 1), o.get("metric", "값"), o.get("ref")
    sl = frame_for(spec, n)
    items = sorted(spec["data"]["items"], key=lambda r: -r[1]); thr = o.get("threshold"); MT = spec["data"].get("meta", {}); mt = lambda nm: MT.get(nm, {})
    top_v = max([items[0][1]] + [mt(r[0])["hi"] for r in items if mt(r[0]).get("hi") is not None] + ([ref["value"]] if ref else [])) * 1.15   # 수염·기준선까지 들어가게
    axmax = math.ceil(top_v) if top_v >= 10 else top_v
    isHi = lambda i: (items[i][1] >= thr["value"]) if thr else (i < hl_n)                       # 임계값 규칙이 있으면 상위 N 대신 임계값으로 강조
    cd = CategoryChartData(); cd.categories = [r[0] for r in items]; cd.add_series(met, [r[1] for r in items])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(CX), Inches(CY + .2), Inches(CW), Inches(CH - .2), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch, 14); ch.has_legend = False
    lw = max(sum(.2 if '가' <= ch_ <= '힣' else .11 for ch_ in r[0]) for r in items) + .3; PX = min(.42, max(.08, lw / CW)); PY, PW, PH = .02, .92 - PX, .96; plot_layout(ch, PX, PY, PW, PH)
    pl = ch.plots[0]; pl.gap_width = 90; pl.vary_by_categories = False
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order = True; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"]); ca.tick_labels.font.size = Pt(14); ca.tick_labels.font.color.rgb = RGB(C["ink2"])
    va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0; va.maximum_scale = axmax
    s = pl.series[0]
    for i in range(len(items)):
        pt = s.points[i]; col = C["s"][0] if isHi(i) else C["mute"]; st = mt(items[i][0]).get("status")
        if st in STATUS: hollow_fmt(pt.format, st, col)                                     # 판정 보류·데이터 부족 = 속 빈 막대
        else: pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGB(col)
    pl.has_data_labels = True; dls = pl.data_labels; dls.number_format = NF(dg, u); dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
    dls.font.size = Pt(14); dls.font.bold = True; dls.font.color.rgb = RGB(C["ink"]); dls.font.name = T.FONT
    if any(mt(nm).get("hi") is not None or mt(nm).get("status") in STATUS for nm, _ in items):
        # 수염·상태가 있으면 점별 라벨: 수염 끝 바깥으로 밀고(manualLayout) 상태 글자를 붙인다. 점 하나만 바꾸면 나머지 라벨이 사라지므로 모든 점에 쓴다.
        for i, (nm, v) in enumerate(items):
            m = mt(nm); st = m.get("status") if m.get("status") in STATUS else None
            dl = s.points[i].data_label; tf = dl.text_frame; tf.text = f"{v:,.{dg}f}{u}" + (f" · {STATUS[st]}" if st else ""); style_run(tf.paragraphs[0].runs[0], 13 if st else 14, True, C["ink2"] if st else C["ink"])
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
            if m.get("hi") is not None and m["hi"] > v:
                lay = etree.fromstring(f'<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:x val="{PW * (m["hi"] - v) / axmax + .004:.5f}"/><c:y val="0"/></c:manualLayout></c:layout>')
                dl._dLbl.find(qn("c:idx")).addnext(lay)                                         # 스키마 순서: idx 다음 layout
    if any(mt(nm).get("lo") is not None for nm, _ in items):                                  # 구간 수염 = 네이티브 오차 막대 (값 축 방향)
        err_bars(s, [None if mt(nm).get("hi") is None else mt(nm)["hi"] - v for nm, v in items], [None if mt(nm).get("lo") is None else v - mt(nm)["lo"] for nm, v in items], color=C["ink"])
    if ref:                                                                     # 기준선(평균 등)
        gx, gw = CX + CW * PX, CW * PW; rx = gx + gw * ref["value"] / axmax
        ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(rx), Inches(CY + .2 + (CH - .2) * PY), Inches(rx), Inches(CY + .2 + (CH - .2) * (PY + PH))); ln.line.color.rgb = RGB(C["ink2"]); ln.line.width = Pt(1); ln.name = "ref_line"
        gf._element.addprevious(ln._element)                                    # 기준선은 막대·값 라벨 뒤로 (HTML과 같은 순서, 라벨 글자를 가로지르지 않게)
        tbox(sl, rx - .8, CY - .02, 1.6, .22, ref["label"], 12, True, C["ink2"], PP_ALIGN.CENTER)


# ---------- 3b. 퍼널 (도형: 막대 + 리본 + 전환 칩) ----------
def s_funnel(spec, n):
    o = spec.get("options", {}); unit = o.get("unit", ""); st = spec["data"]["stages"]; k = len(st); v0 = st[0][1]
    sl = frame_for(spec, n)
    colL, colR = 2.3, 2.9; cx = CX + colL + (CW - colL - colR) / 2; fullW = CW - colL - colR - .1; top = CY + .3; pitch = (CH - .35) / k; th = .26
    conv = [None] + [st[i][1] / st[i - 1][1] for i in range(1, k)]; worst = spec["derived"]["worst_index"]                 # 최저 전환 단계는 스펙 해석기가 한 번만 계산한다
    col = lambda i: T.seq_color(.3 + .65 * (i / (k - 1)))
    yT = lambda i: top + i * pitch + (pitch - th) / 2; wOf = lambda i: max(.1, fullW * st[i][1] / v0)
    if o.get("lead"): tbox(sl, CX, CY, 6, .25, o["lead"], 12, False, C["ink2"], name="lead")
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
        tbox(sl, CX + .38, yc - .02, 1.9, .26, f"{v:,}{unit}", 14, True, C["ink"], name=f"count_{name}")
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
def s_donut(spec, n):
    o = spec.get("options", {}); unit = o.get("unit", ""); it = spec["data"]["items"]; tot = sum(r[1] for r in it); cen = o.get("center", {"label": "합계", "value": f"{tot}{unit}"})
    sl = frame_for(spec, n)
    cd = CategoryChartData(); cd.categories = [r[0] for r in it]; cd.add_series("값", [r[1] for r in it])
    size = 4.5; gf = sl.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(CX + .1), Inches(CY + .1), Inches(size), Inches(size), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch); ch.has_legend = False; plot_layout(ch, .03, .03, .94, .94)
    pl = ch.plots[0]; pl.vary_by_categories = True
    dn = pl._element; hs = dn.find(qn("c:holeSize"))
    if hs is None: hs = etree.SubElement(dn, qn("c:holeSize"))
    hs.set("val", "74")
    for i in range(len(it)):
        pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGB(C["s"][i]); pt.format.line.color.rgb = RGB(C["surface"]); pt.format.line.width = Pt(2.5)
    cxm = CX + .1 + size / 2
    tbox(sl, cxm - 1.2, CY + .1 + size / 2 - .55, 2.4, .3, cen["label"], 14, False, C["ink2"], PP_ALIGN.CENTER)
    tbox(sl, cxm - 1.5, CY + .1 + size / 2 - .28, 3, .8, cen["value"], 44, True, C["ink"], PP_ALIGN.CENTER)
    lx, ly = 7.2, CY + .75
    for i, (name, v) in enumerate(it):
        y = ly + i * .72
        rect(sl, lx, y + .06, .17, .17, C["s"][i], radius=.04, name=f"swatch_{name}")
        tbox(sl, lx + .35, y, 2.6, .3, name, 15, False, C["ink"]); tbox(sl, lx + 3.0, y, 1.0, .3, f"{AUTO(v)}{unit}", 15, True, C["ink"], PP_ALIGN.RIGHT); tbox(sl, lx + 4.1, y, .8, .3, f"{v / tot * 100:.0f}%", 14, False, C["ink2"], PP_ALIGN.RIGHT)
        ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(lx), Inches(y + .5), Inches(lx + 4.9), Inches(y + .5)); ln.line.color.rgb = RGB(C["grid"]); ln.line.width = Pt(.75)


# ---------- 5. 트리맵 (도형) ----------
def s_treemap(spec, n):
    u = spec.get("options", {}).get("unit", "")
    sl = frame_for(spec, n)
    gs = [dict(g=g, k=k, v=sum(c[1] for c in g["children"])) for k, g in enumerate(spec["data"]["groups"])]; gs.sort(key=lambda a: -a["v"]); grand = sum(g["v"] for g in gs)
    W_, H_ = CW, CH - .1; G = .1; HEAD = .34
    for g in T.squarify(gs, 0, 0, W_, H_):
        gx = g["x"] + (G / 2 if g["x"] > 0 else 0); gy = g["y"] + (G / 2 if g["y"] > 0 else 0)
        gw = g["w"] - (G / 2 if g["x"] > 0 else 0) - (G / 2 if g["x"] + g["w"] < W_ - .01 else 0); gh = g["h"] - (G / 2 if g["y"] > 0 else 0) - (G / 2 if g["y"] + g["h"] < H_ - .01 else 0)
        col = C["s"][g["k"]]
        rect(sl, CX + gx, CY + gy + .06, .13, .13, col, radius=.03); tbox(sl, CX + gx + .22, CY + gy, 3, .28, g["g"]["name"], 14, True, C["ink"])
        tbox(sl, CX + gx + gw - 2, CY + gy, 2, .28, f'{AUTO(g["v"])}{u} · {g["v"] / grand * 100:.0f}%', 12, False, C["ink2"], PP_ALIGN.RIGHT)
        kids = T.squarify([dict(n=c[0], v=c[1]) for c in sorted(g["g"]["children"], key=lambda c: -c[1])], gx, gy + HEAD, gw, gh - HEAD)
        for k in kids:
            x, y, w, h = CX + k["x"] + .015, CY + k["y"] + .015, k["w"] - .03, k["h"] - .03
            sp = rect(sl, x, y, w, h, col, radius=(.12 if SOFT else .03), name=f'{g["g"]["name"]}_{k["n"]}')
            tf = sp.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = Inches(.1); tf.margin_top = Inches(.08); tf.vertical_anchor = MSO_ANCHOR.TOP
            fg = T.ink_on(col); big = w >= .9 and h >= .62
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT; r = p.add_run(); r.text = k["n"]; style_run(r, 14 if big else 12, True, fg)
            if big: p2 = tf.add_paragraph(); r2 = p2.add_run(); r2.text = f'{k["v"]}{u}'; style_run(r2, 13, False, fg)
            elif h < .4 or w < .6: sp.text_frame.text = ""     # 안 맞으면 비움 (이름은 개체 이름에 보존)


# ---------- 6. KPI 트리 (도형 + 곡선 커넥터) ----------
def s_tree(spec, n):
    sl = frame_for(spec, n)
    root = copy.deepcopy(spec["data"]["tree"]); leaves = []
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
def s_map(spec, n):
    o = spec.get("options", {}); u, met = o.get("unit", ""), o.get("metric", "값")
    sl = frame_for(spec, n); GEO = T.load_geo(spec["geo"])
    rings = lambda f: [f["coords"]] if f["type"] == "Polygon" else f["coords"]
    pts = [p for f in GEO for poly in rings(f) for p in poly[0]]
    lo = (min(p[0] for p in pts), min(p[1] for p in pts)); hi = (max(p[0] for p in pts), max(p[1] for p in pts)); k = math.cos(math.radians(36))
    sc = min(5.2 / ((hi[0] - lo[0]) * k), (CH - .1) / (hi[1] - lo[1])); ox = CX + .3; oy = CY
    P = lambda x, y: (ox + (x - lo[0]) * k * sc, oy + (hi[1] - y) * sc)
    vals = spec["data"]["values"]; mn, mx = min(vals.values()), max(vals.values()); order = sorted(vals.items(), key=lambda a: -a[1])
    for f in GEO:
        v = vals[f["name"]]; fill = T.seq_color((v - mn) / (mx - mn)); fb = None
        for poly in rings(f):
            ring = [P(*c) for c in poly[0]]
            if len(ring) < 12: continue                                         # 점 섬 제거
            if fb is None: fb = sl.shapes.build_freeform(Inches(ring[0][0]), Inches(ring[0][1]), scale=1.0)
            else: fb.move_to(Inches(ring[0][0]), Inches(ring[0][1]))
            fb.add_line_segments([(Inches(a), Inches(b)) for a, b in ring[1:]], close=True)
        sp = fb.convert_to_shape(); sp.name = f'map_{f["name"]}'; sp.fill.solid(); sp.fill.fore_color.rgb = RGB(fill); sp.line.color.rgb = RGB(C["surface"]); sp.line.width = Pt(1); sp.shadow.inherit = False
    lx = CX + 6.1; tbox(sl, lx, CY, 3, .22, f"{met} 순위", 11, False, C["ink2"]); rh = min(.27, (CH - .35) / 17)
    for i, (nm, v) in enumerate(order):
        y = CY + .3 + i * rh; fill = T.seq_color((v - mn) / (mx - mn)); bw = (5.9 - 1.5) * v / mx
        tbox(sl, lx, y, .3, rh, str(i + 1), 11, False, C["ink2"], anchor=MSO_ANCHOR.MIDDLE); tbox(sl, lx + .3, y, .7, rh, nm, 13, i < 3, C["ink"] if i < 3 else C["ink2"], anchor=MSO_ANCHOR.MIDDLE)
        rect(sl, lx + 1.1, y + rh / 2 - .045, bw, .09, fill, radius=.045, name=f"bar_{nm}"); tbox(sl, lx + 1.1 + bw + .08, y, .6, rh, f"{AUTO(v)}{u}", 12, True, C["ink"] if i < 3 else C["ink2"], anchor=MSO_ANCHOR.MIDDLE)


# ---------- 8. 워터폴 (네이티브 누적 막대: 보이지 않는 기준 + 증가/감소/합계) ----------
def s_waterfall(spec, n):
    o = spec.get("options", {}); unit = o.get("unit", ""); st = spec["data"]["steps"]; k = len(st)
    sl = frame_for(spec, n)
    cum = 0; B = []
    for r in st:
        tot = len(r) > 2; s0 = 0 if tot else cum; cum = r[1] if tot else cum + r[1]; B.append(dict(name=r[0], v=r[1], tot=tot, lo=min(s0, cum), hi=max(s0, cum)))
    base = [b["lo"] for b in B]; up = [b["v"] if (not b["tot"] and b["v"] > 0) else None for b in B]; dn = [-b["v"] if (not b["tot"] and b["v"] < 0) else None for b in B]; tt = [b["v"] if b["tot"] else None for b in B]
    PX, PY, PW, PH = .05, .1, .92, .76; lo_, ymax, _ = T.nice_ticks(0, max(b["hi"] for b in B) * 1.06, 6)
    cd = CategoryChartData(); cd.categories = [b["name"] for b in B]
    for nm, vals in (("기준", base), ("증가", up), ("감소", dn), ("합계", tt)): cd.add_series(nm, vals)
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch, 12); ch.has_legend = False; plot_layout(ch, PX, PY, PW, PH)
    pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
    cols = [None, C["s"][0], C["down"], C["ink2"]]
    for i_, s_ in enumerate(pl.series):
        if i_ == 0: s_.format.fill.background(); s_.format.line.fill.background()
        else: s_.format.fill.solid(); s_.format.fill.fore_color.rgb = RGB(cols[i_]); s_.format.line.fill.background()
    va, ca = ch.value_axis, ch.category_axis
    va.minimum_scale, va.maximum_scale = 0, ymax; va.tick_labels.number_format = '#,##0'; va.tick_labels.number_format_is_linked = False; va.major_gridlines.format.line.color.rgb = RGB(C["grid"]); va.format.line.fill.background(); va.major_tick_mark = XL_TICK_MARK.NONE
    ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"])
    gx, gy, gw, gh = CX + CW * PX, CY + CH * PY, CW * PW, CH * PH
    for i_, b in enumerate(B):                                                    # 값 라벨: 막대 위 텍스트 (데이터 연동은 없음)
        wd = 1 if any(round(x['v'] * 1e6) % 1000000 for x in B) else 0; txt = f"{b['v']:,.{wd}f}{unit}" if b["tot"] else f"{'+' if b['v'] > 0 else '−'}{abs(b['v']):,.{wd}f}{unit}"
        tbox(sl, gx + gw * (i_ + .5) / k - .6, gy + gh * (1 - b["hi"] / ymax) - .3, 1.2, .26, txt, 13, True, C["ink"], PP_ALIGN.CENTER, name=f"label_{b['name']}")
    lx = CX
    for lab, col in (("증가", C["s"][0]), ("감소", C["down"]), ("합계", C["ink2"])):
        rect(sl, lx, CY - .02, .14, .14, col, radius=.03, name=f"legend_{lab}"); tbox(sl, lx + .2, CY - .04, .6, .22, lab, 11, False, C["ink2"]); lx += .85


# ---------- 9. 나비(윙) 막대 (네이티브 클러스터 막대: 왼쪽 값을 음수로) ----------
def s_wing(spec, n):
    o = spec.get("options", {}); u, dg = o.get("unit", ""), o.get("digits", 1); d = spec["data"]; R = len(d["rows"])
    sl = frame_for(spec, n)
    cd = CategoryChartData(); cd.categories = d["rows"]; cd.add_series(d["left"]["name"], [-v for v in d["left"]["values"]]); cd.add_series(d["right"]["name"], d["right"]["values"])
    PX, PY, PW, PH = .1, .09, .72, .88
    gf = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch, 13); plot_layout(ch, PX, PY, PW, PH); ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(13)
    pl = ch.plots[0]; pl.gap_width = 55; pl.overlap = 100
    for s_, col in zip(pl.series, (C["s"][0], C["s"][1])): s_.invert_if_negative = False; s_.format.fill.solid(); s_.format.fill.fore_color.rgb = RGB(col); s_.format.line.fill.background()
    mx = max(max(d["left"]["values"]), max(d["right"]["values"])) * 1.45
    va, ca = ch.value_axis, ch.category_axis
    va.minimum_scale, va.maximum_scale = -mx, mx; va.visible = False; va.has_major_gridlines = False
    ca.reverse_order = True; ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"]); ca.tick_labels.font.size = Pt(14); ca.tick_labels.font.bold = True; ca.tick_labels.font.color.rgb = RGB(C["ink"])
    pl.has_data_labels = True; dls = pl.data_labels; fm = NF(dg, u); dls.number_format = f"{fm};{fm}"; dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
    dls.font.size = Pt(14); dls.font.bold = True; dls.font.color.rgb = RGB(C["ink"]); dls.font.name = T.FONT
    hi = spec["derived"]["max_gap_index"]; yc = CY + CH * (PY + PH * (hi + .5) / R); gap = d["right"]["values"][hi] - d["left"]["values"][hi]
    txt = f"{d['right']['name'] if gap > 0 else d['left']['name']} +{abs(gap):,.{dg}f}{'%p' if u == '%' else u}"; w_ = .5 + .11 * len(txt)
    chip = rect(sl, CX + CW - w_, yc - .15, w_, .3, C["ink"], radius=(.15 if SOFT else .05), name="gap_chip")
    tf = chip.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = txt; style_run(r, 12, True, C["surface"])


# ---------- 10. 사분면 버블 (네이티브 버블 차트 + 기준선 도형) ----------
def s_quadrant(spec, n):
    o = spec.get("options", {}); d = spec["data"]; P = d["points"]; Q = o.get("quadrants", {}); xr, yr = spec["derived"]["x_ref"], spec["derived"]["y_ref"]
    sl = frame_for(spec, n)
    cls = lambda p: ("t" if p["y"] >= yr else "b") + ("l" if p["x"] < xr else "r")
    colof = lambda p: C["s"][0] if cls(p) == "tl" else C["s"][1] if cls(p) == "br" else C["mute"]
    order_ = sorted(P, key=lambda p: -p.get("size", 1))                                   # 큰 버블부터 그려 작은 것이 위에 오게
    cd = BubbleChartData(); sr = cd.add_series("항목")
    for p in order_: sr.add_data_point(p["x"], p["y"], p.get("size", 1))
    xmax = T.nice_ticks(0, max(max(p["x"], p.get("x_hi") or 0) for p in P) * 1.1, 5)[1]; ymax = T.nice_ticks(0, max(max(p["y"], p.get("y_hi") or 0) for p in P) * 1.12, 5)[1]
    PX, PY, PW, PH = .07, .08, .91, .78
    gf = sl.shapes.add_chart(XL_CHART_TYPE.BUBBLE, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch, 12); plot_layout(ch, PX, PY, PW, PH); ch.has_legend = False
    ch.plots[0].bubble_scale = 55; s_ = ch.plots[0].series[0]
    for i_, p in enumerate(order_):                                                       # 점별 색·라벨 (이야기 사분면만 강조색)
        pt = s_.points[i_]
        if p.get("status") in STATUS: hollow_fmt(pt.format, p["status"], colof(p))           # 판정 보류·데이터 부족 = 속 빈 원
        else: pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGB(colof(p)); pt.format.line.color.rgb = RGB(C["surface"]); pt.format.line.width = Pt(1.5)
        dl = pt.data_label; dl.position = XL_LABEL_POSITION.RIGHT; tf = dl.text_frame; tf.text = p["name"]; style_run(tf.paragraphs[0].runs[0], 12, True, C["ink"])
    for lo_k, hi_k, dr, val_k in (("y_lo", "y_hi", "y", "y"), ("x_lo", "x_hi", "x", "x")):     # 구간 수염 = 네이티브 오차 막대 (세로 = y 구간, 가로 = x 구간)
        if any(p.get(lo_k) is not None for p in order_):
            err_bars(s_, [None if p.get(hi_k) is None else p[hi_k] - p[val_k] for p in order_], [None if p.get(lo_k) is None else p[val_k] - p[lo_k] for p in order_], direction=dr, color=C["ink2"])
    lx = CX + .1
    sts = [k for k in STATUS if any(p.get("status") == k for p in P)]
    for lab, col, k in [(Q.get("tl", ""), C["s"][0], None), (Q.get("br", ""), C["s"][1], None), ("그 외", C["mute"], None)] + [(STATUS[k], C["ink2"], k) for k in sts]:
        if not lab: continue
        dot = rect(sl, lx, CY - .02, .14, .14, col, shape=MSO_SHAPE.OVAL, name=f"legend_{lab}")
        if k: hollow_fmt(dot, k, col)                                                              # 범례에도 속 빈 원의 뜻을 적는다
        tbox(sl, lx + .2, CY - .04, 1.2, .22, lab, 11, False, C["ink2"]); lx += .35 + .13 * len(lab)
    xa, ya = ch.category_axis, ch.value_axis
    for ax, mxv, ttl in ((xa, xmax, o.get("x_label", "")), (ya, ymax, o.get("y_label", ""))):
        ax.minimum_scale, ax.maximum_scale = 0, mxv; ax.major_gridlines.format.line.color.rgb = RGB(C["grid"]); ax.format.line.color.rgb = RGB(C["axis"]); ax.major_tick_mark = XL_TICK_MARK.NONE
        ax.has_title = True; ax.axis_title.text_frame.text = ttl; style_run(ax.axis_title.text_frame.paragraphs[0].runs[0], 12, False, C["ink2"])
    gx, gy, gw, gh = CX + CW * PX, CY + CH * PY, CW * PW, CH * PH; X_ = lambda v: gx + gw * v / xmax; Y_ = lambda v: gy + gh * (1 - v / ymax)
    for (x1, y1, x2, y2, nm) in ((X_(xr), gy, X_(xr), gy + gh, "x_ref"), (gx, Y_(yr), gx + gw, Y_(yr), "y_ref")):
        ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)); ln.line.color.rgb = RGB(C["ink2"]); ln.line.width = Pt(1); ln.name = nm
    dv = spec["derived"]                                                                          # 기준선 라벨: 평균·중앙값·기준(숫자) 구분 (v1.1)
    tbox(sl, X_(xr) - .8, gy - .2, 1.6, .2, dv.get("x_ref_label", f"평균 {xr:,.1f}{o.get('x_unit', '')}"), 11, True, C["ink2"], PP_ALIGN.CENTER); tbox(sl, gx + gw - 1.6, Y_(yr) - .24, 1.6, .22, dv.get("y_ref_label", f"평균 {yr:,.1f}{o.get('y_unit', '')}"), 11, True, C["ink2"], PP_ALIGN.RIGHT)
    for k_, (x_, y_, al) in {"tl": (gx + .1, gy + .06, PP_ALIGN.LEFT), "tr": (gx + gw - 2.1, gy + .06, PP_ALIGN.RIGHT), "bl": (gx + .1, gy + gh - .3, PP_ALIGN.LEFT), "br": (gx + gw - 2.1, gy + gh - .3, PP_ALIGN.RIGHT)}.items():
        if Q.get(k_): tbox(sl, x_, y_, 2, .24, Q[k_], 12, True, C["ink"] if k_ in ("tl", "br") else C["ink2"], al, name=f"quad_{k_}")


# ---------- 11. 불렛 (도형: 구간 띠 + 실적 막대 + 목표 눈금 + 달성 칩) ----------
def s_bullet(spec, n):
    I = spec["data"]["items"]; sl = frame_for(spec, n); ach = [(i["target"] / i["actual"]) if i.get("lower_is_better") else (i["actual"] / i["target"]) for i in I]
    ci = [None if i.get("lo") is None else ((i["target"] / i["hi"], i["target"] / i["lo"]) if i.get("lower_is_better") else (i["lo"] / i["target"], i["hi"] / i["target"])) for i in I]   # 실적 구간 → 달성률 구간
    ax = max([1.3, max(ach) * 1.08] + [r[1] * 1.04 for r in ci if r])
    x0, x1 = CX + 3.1, CX + CW - 1.7; X_ = lambda a: x0 + (x1 - x0) * a / ax; pitch = (CH - .4) / len(I); top = CY + .35
    for a_, lab in ((0, "0%"), (.5, "50%"), (1, "목표 100%")): tbox(sl, X_(a_) - .6, CY, 1.2, .22, lab, 11, a_ == 1, C["ink"] if a_ == 1 else C["ink2"], PP_ALIGN.CENTER)
    for i, it in enumerate(I):
        yc = top + i * pitch + pitch / 2; a = ach[i]; met = a >= 1; st = it.get("status") if it.get("status") in STATUS else None; col = C["ink2"] if st else C["s"][0] if met else C["s"][1]; u = it.get("unit", ""); th = .3
        tbox(sl, CX, yc - .27, 3.0, .26, it["name"], 14, True, C["ink"], name=f"name_{it['name']}")
        tbox(sl, CX, yc - .01, 3.0, .22, f"실적 {AUTO(it['actual'])}{u} · 목표 {AUTO(it['target'])}{u}" + (" · 낮을수록 좋음" if it.get("lower_is_better") else ""), 10, False, C["ink2"])
        if ci[i]: tbox(sl, CX, yc + .19, 3.0, .2, f"구간 {AUTO(it['lo'])}~{AUTO(it['hi'])}{u}" + (f" · 확률 {it['p']:.2f}" if it.get("p") is not None else ""), 10, False, C["ink2"], name=f"ci_text_{it['name']}")
        for a0, a1, al in ((0, .9, 95), (.9, 1, 60), (1, ax, 30)):
            bd = rect(sl, X_(a0), yc - th / 2, X_(a1) - X_(a0), th, C["grid"], name=f"band_{i}_{a0}"); alpha(bd, al)
        bar = rect(sl, x0, yc - .06, max(.05, X_(min(a, ax)) - x0), .12, col, radius=(.06 if SOFT else .02), name=f"actual_{it['name']}")
        if st: hollow_fmt(bar, st, col)                                                            # 판정 보류·데이터 부족 = 속 빈 막대(중립색)
        tk = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(X_(1)), Inches(yc - th / 2 - .05), Inches(X_(1)), Inches(yc + th / 2 + .05)); tk.line.color.rgb = RGB(C["ink"]); tk.line.width = Pt(2.5); tk.name = f"target_{it['name']}"
        if ci[i]:                                                                                  # 구간 수염(도형): 가로선 + 양 끝 캡
            a0, a1 = X_(ci[i][0]), X_(min(ci[i][1], ax)); h_ = .09
            for k_, (p0, p1) in enumerate((((a0, yc), (a1, yc)), ((a0, yc - h_), (a0, yc + h_)), ((a1, yc - h_), (a1, yc + h_)))):
                wl = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(p0[0]), Inches(p0[1]), Inches(p1[0]), Inches(p1[1])); wl.line.color.rgb = RGB(C["ink"]); wl.line.width = Pt(1.25); wl.name = f"ci_{it['name']}_{k_}"
        txt = (STATUS[st] if st == "lack" else f"보류 {a * 100:.0f}%") if st else f"{'달성' if met else '미달'} {a * 100:.0f}%"; ccol = C["mute"] if st else col
        w_ = .3 + .11 * len(txt); chip = rect(sl, x1 + .2, yc - .15, w_, .3, ccol, radius=(.15 if SOFT else .05), name=f"chip_{it['name']}")
        tf = chip.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER; rr = pp.add_run(); rr.text = txt; style_run(rr, 12, True, T.ink_on(ccol))


# ---------- 12. 범프 (네이티브 라인: 순위 축 반전, 마커 안에 순위) ----------
def s_bump(spec, n):
    d = spec["data"]; o = spec.get("options", {}); S = d["series"]; m = len(d["x"]); k = len(S); hl = o.get("highlight")
    sl = frame_for(spec, n)
    cd = CategoryChartData(); cd.categories = d["x"]
    for s_ in S: cd.add_series(s_["name"], s_["ranks"])
    PX, PY, PW, PH = .07, .06, .74, .84
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); ch = gf.chart; gf.name = f"chart_{spec['id']}"
    base_chart_style(ch, 13); plot_layout(ch, PX, PY, PW, PH); ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.RIGHT; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(13)
    va, ca = ch.value_axis, ch.category_axis
    va.reverse_order = True; va.crosses = XL_AXIS_CROSSES.MAXIMUM; va.minimum_scale, va.maximum_scale, va.major_unit = .5, k + .5, 1; va.tick_label_position = XL_TICK_LABEL_POSITION.NONE
    va.major_gridlines.format.line.color.rgb = RGB(C["grid"]); va.format.line.fill.background(); va.major_tick_mark = XL_TICK_MARK.NONE; ca.major_tick_mark = XL_TICK_MARK.NONE; hairline(ca, C["axis"])
    pl = ch.plots[0]; pl.has_data_labels = True; dls = pl.data_labels; dls.position = XL_LABEL_POSITION.CENTER; dls.number_format = "0"; dls.number_format_is_linked = False; dls.font.size = Pt(12); dls.font.bold = True; dls.font.name = T.FONT
    for s_, src in zip(pl.series, S):
        is_h = src["name"] == hl; col = C["s"][0] if is_h else C["mute"]
        s_.smooth = False; s_.format.line.color.rgb = RGB(col); s_.format.line.width = Pt(3.5 if is_h else 2)
        s_.marker.style = XL_MARKER_STYLE.CIRCLE; s_.marker.size = 17; s_.marker.format.fill.solid(); s_.marker.format.fill.fore_color.rgb = RGB(col); s_.marker.format.line.color.rgb = RGB(C["surface"]); s_.marker.format.line.width = Pt(1.5)
        s_.data_labels.show_value = True; s_.data_labels.font.size = Pt(12); s_.data_labels.font.bold = True; s_.data_labels.font.color.rgb = RGB(T.ink_on(col)); s_.data_labels.position = XL_LABEL_POSITION.CENTER; s_.data_labels.number_format = "0"; s_.data_labels.number_format_is_linked = False


# ---------- 등록: 새 차트 유형은 s_<type>(spec, n)을 만들어 여기에 추가 ----------
RENDERERS = {"line": s_line, "heatmap": s_heat, "bars": s_bar, "funnel": s_funnel, "donut": s_donut, "treemap": s_treemap, "tree": s_tree, "map": s_map, "bubbles": None, "waterfall": s_waterfall, "wing": s_wing, "quadrant": s_quadrant, "bullet": s_bullet, "bump": s_bump}

if __name__ == "__main__":
    k_ = 0
    for spec in SPEC["charts"]:
        fn = RENDERERS.get(spec["type"])
        if fn is None: print(f"[skip] {spec['id']} ({spec['type']}): pptx 미지원 형태"); continue
        k_ += 1; fn(spec, k_)
    out = pathlib.Path(OUT_PATH) if OUT_PATH else pathlib.Path(__file__).resolve().parents[2] / "showcase" / "pptx" / f"{THEME}{'-dark' if DARK else ''}{'-soft' if SOFT else ''}.pptx"; out.parent.mkdir(parents=True, exist_ok=True)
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
