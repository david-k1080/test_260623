#!/usr/bin/env python3
"""metrics.json → 자체 완결형 HTML 리포트(외부 라이브러리·네트워크 없음, 라이트/다크 지원).

사용법: python3 -I build_report.py <metrics.json> <출력>
  출력이 *.html 이면 파일 하나짜리(CSS·JS 인라인), 그 외(폴더)면 배포용 사이트를 만든다:
    index.html, assets/report.css, assets/report.js, favicon.svg, robots.txt (+ ../deploy 템플릿 복사)
"""
import hashlib
import html
import json
import math
import shutil
import sys
import urllib.parse
from pathlib import Path

M = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = Path(sys.argv[2])
Y = M["year"]
YRS = list(Y.keys())
esc = html.escape


def won(x):
    return f"{x / 1e4:,.0f}만원" if abs(x) >= 1e4 else f"{x:,.0f}원"


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def won1(x):
    return f"{x / 1e4:.1f}만원"


def nice_max(v):
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.6, 2, 2.4, 2.8, 3.2, 4, 4.8, 6, 8, 10):   # 4등분했을 때 눈금이 깔끔한 값
        if v <= m * e + 1e-9:
            return m * e


def tip(*lines):
    return esc("\n".join(lines), quote=True)


# ------------------------------------------------------------------ 차트 부품
def col_chart(data, fmt, height=230, label_idx=(), ymax=None, w=640, bar_w=34, xlabels=None):
    l, r, t, b = 46, 10, 16, 28
    ymax = ymax or nice_max(max(v for _, v in data) * 1.08)
    pw, ph = w - l - r, height - t - b
    band = pw / len(data)
    s = [f'<div class="cw"><svg viewBox="0 0 {w} {height}" role="img" class="chart{" wide" if w > 400 else ""}">']
    for i in range(5):
        v = ymax * i / 4
        y = t + ph - ph * i / 4
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        s.append(f'<text x="{l - 6}" y="{y + 4:.1f}" class="ax" text-anchor="end">{fmt(v)}</text>')
    for i, (lab, v) in enumerate(data):
        bw = min(bar_w, band * 0.6)
        x = l + band * i + (band - bw) / 2
        h = ph * v / ymax
        y = t + ph - h
        rr = min(4, h)
        s.append(f'<path d="M{x:.1f},{y + h:.1f} V{y + rr:.1f} Q{x:.1f},{y:.1f} {x + rr:.1f},{y:.1f} H{x + bw - rr:.1f} '
                 f'Q{x + bw:.1f},{y:.1f} {x + bw:.1f},{y + rr:.1f} V{y + h:.1f} Z" class="bar"/>')
        if xlabels is None or i in xlabels:
            s.append(f'<text x="{x + bw / 2:.1f}" y="{height - 9}" class="ax" text-anchor="middle">{esc(str(lab if xlabels is None else xlabels[i]))}</text>')
        if i in label_idx:
            s.append(f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" class="val" text-anchor="middle">{fmt(v)}</text>')
        s.append(f'<rect x="{l + band * i:.1f}" y="{t}" width="{band:.1f}" height="{ph}" class="hit" '
                 f'data-tip="{tip(str(lab), fmt(v))}"/>')
    s.append(f'<line x1="{l}" x2="{w - r}" y1="{t + ph}" y2="{t + ph}" class="axis"/></svg></div>')
    return "".join(s)


def line_chart(xl, series, fmt, height=270, ymin=0, ymax=None, w=640, rm=112):
    l, r, t, b = 46, rm, 14, 28
    ymax = ymax or nice_max(max(v for s_ in series for v in s_["v"] if v is not None) * 1.06)
    pw, ph = w - l - r, height - t - b
    X = lambda i: l + pw * i / (len(xl) - 1)
    Yc = lambda v: t + ph - ph * (v - ymin) / (ymax - ymin)
    s = [f'<div class="cw"><svg viewBox="0 0 {w} {height}" role="img" class="chart{" wide" if w > 400 else ""}">']
    for i in range(5):
        v = ymin + (ymax - ymin) * i / 4
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{Yc(v):.1f}" y2="{Yc(v):.1f}" class="grid"/>')
        s.append(f'<text x="{l - 6}" y="{Yc(v) + 4:.1f}" class="ax" text-anchor="end">{fmt(v)}</text>')
    for i, lab in enumerate(xl):
        s.append(f'<text x="{X(i):.1f}" y="{height - 9}" class="ax" text-anchor="middle">{esc(str(lab))}</text>')
    ends = []
    for k, se in enumerate(series):
        pts = [(X(i), Yc(v)) for i, v in enumerate(se["v"]) if v is not None]
        s.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" class="ln" style="stroke:var({se["c"]})"/>')
        for x, y in pts:
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="mk" style="fill:var({se["c"]})"/>')
        ends.append([pts[-1][1], se])
    ends.sort(key=lambda e: e[0])
    for j in range(1, len(ends)):                    # 끝 라벨 겹침 방지(최소 15px 간격)
        ends[j][0] = max(ends[j][0], ends[j - 1][0] + 15)
    for y, se in ends:
        s.append(f'<circle cx="{w - r + 12}" cy="{y:.1f}" r="4" style="fill:var({se["c"]})"/>'
                 f'<text x="{w - r + 22}" y="{y + 4:.1f}" class="lab">{esc(se.get("short", se["name"]))}</text>')
    for i, lab in enumerate(xl):
        lines = [str(lab)] + [f'{se["name"]}: {fmt(se["v"][i])}' for se in series if se["v"][i] is not None]
        s.append(f'<rect x="{X(i) - pw / len(xl) / 2:.1f}" y="{t}" width="{pw / len(xl):.1f}" height="{ph}" class="hit" '
                 f'data-tip="{tip(*lines)}"/>')
    s.append(f'<line x1="{l}" x2="{w - r}" y1="{t + ph}" y2="{t + ph}" class="axis"/></svg></div>')
    legend = "".join(f'<span><i style="background:var({se["c"]})"></i>{esc(se["name"])}</span>' for se in series)
    return (f'<div class="legend">{legend}</div>' if len(series) > 1 else "") + "".join(s)


def hbars(rows, fmt, maxv=None, sub=None):
    maxv = maxv or max(v for _, v in rows)
    out = ['<div class="hb">']
    for i, (lab, v) in enumerate(rows):
        extra = f'<small>{esc(sub[i])}</small>' if sub else ""
        out.append(f'<div class="row" data-tip="{tip(lab, fmt(v))}"><span class="nm">{esc(lab)}{extra}</span>'
                   f'<span class="tr"><b style="width:{max(v / maxv * 100, 1.5):.1f}%"></b></span><span class="nv">{fmt(v)}</span></div>')
    return "".join(out) + "</div>"


def heatmap(h):
    rows, cols, n = h["rows"], h["cols"], h["n"]
    mx = max(max(r) for r in n)
    cw, ch, l, t = 112, 34, 34, 26
    w, hh = l + cw * len(cols), t + ch * len(rows) + 4
    s = [f'<div class="cw"><svg viewBox="0 0 {w} {hh}" role="img" class="chart wide">']
    for j, c in enumerate(cols):
        s.append(f'<text x="{l + cw * j + cw / 2}" y="16" class="ax" text-anchor="middle">{esc(c)}</text>')
    for i, rl in enumerate(rows):
        s.append(f'<text x="{l - 8}" y="{t + ch * i + ch / 2 + 4}" class="ax" text-anchor="end">{rl}</text>')
        for j, v in enumerate(n[i]):
            lvl = 0 if v == 0 else min(5, 1 + int(v / mx * 4.999))
            avg = h["avg"][i][j]
            a = f" · 평균 결제 {won1(avg)}" if avg else ""
            s.append(f'<rect x="{l + cw * j + 1}" y="{t + ch * i + 1}" width="{cw - 2}" height="{ch - 2}" rx="4" class="h{lvl}" '
                     f'data-tip="{tip(f"{rl}요일 {cols[j]}", f"방문 {v}회{a}")}"/>')
    s.append("</svg></div>")
    legend = '<div class="legend scale"><span>적음</span>' + "".join(f'<i class="h{k}"></i>' for k in range(0, 6)) + "<span>많음</span></div>"
    return "".join(s) + legend


def table(head, rows, cls=""):
    th = "".join(f"<th>{esc(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def details(title, inner):
    return f"<details><summary>{esc(title)}</summary>{inner}</details>"


# ------------------------------------------------------------------ 파생 수치
y21, y26 = Y["2021"], Y["2026"]
pi, npi = M["price_index"], M["net_price_index"]
sv, ce, bag, ch = M["saving"], M["coupon_effect"], M["bag"], M["channel"]
months_per_visit = M["n_receipts"] / M["months"]
disc_total = M["total_disc"]
pt_ratio = M["points_earned_sum"] / disc_total
vol_drop = 1 - (y26["per_month"] / npi["2026"] * 100) / y21["per_month"]
hm = M["heat_wd_blk"]
_mx = max(max(r) for r in hm["n"])
best_cells = [(hm["rows"][i], hm["cols"][j]) for i in range(7) for j in range(5) if hm["n"][i][j] == _mx]
best_txt = " · ".join(f"{r}요일 {c}" for r, c in best_cells)
rep = [r for r in M["repeat"] if r[0] not in ("재사용 봉투(20L)",)]
irregular = sum(1 for r in M["repeat"] if r[3] >= 0.6)

# ------------------------------------------------------------------ 차트 구성
SM = dict(w=320, height=210, bar_w=24)
c_month = col_chart([(y, Y[y]["per_month"] / 1e4) for y in YRS], lambda v: f"{v:,.0f}만", label_idx=range(6), **SM)
c_visit = col_chart([(y, Y[y]["visits"] / (10 if y == "2026" else 12)) for y in YRS], lambda v: f"{v:.1f}", label_idx=range(6), **SM)
c_avg = col_chart([(y, Y[y]["avg"] / 1e4) for y in YRS], lambda v: f"{v:.1f}만", label_idx=range(6), **SM)
_mv = M["monthly_visits"]
c_cov = col_chart([(k, v) for k, v in _mv], lambda v: f"{v:.0f}", height=190, w=900, bar_w=8,
                  xlabels={i: (k[:4] if k.endswith("-01") else k[2:]) for i, (k, _) in enumerate(_mv) if k.endswith("-01")})
c_disc = line_chart(YRS, [
    {"name": "정가 대비 할인율", "short": "할인율", "c": "--s1", "v": [Y[y]["disc_rate"] * 100 for y in YRS]},
    {"name": "할인받은 품목 비중", "short": "할인 품목", "c": "--s2", "v": [Y[y]["discounted_item_share"] * 100 for y in YRS]},
    {"name": "정가로 산 금액 비중", "short": "정가 구매", "c": "--s3", "v": [Y[y]["regular_share"] * 100 for y in YRS]}],
    lambda v: f"{v:.0f}%", ymax=100, rm=96)
c_dtype = hbars([(k, v) for k, v, _ in M["disc_by_type"]], won, sub=[f"{c}건" for _, _, c in M["disc_by_type"]])
c_price = line_chart(list(pi.keys()), [
    {"name": "정가 기준", "c": "--s2", "v": list(pi.values())},
    {"name": "내가 낸 가격", "c": "--s1", "v": [npi.get(k) for k in pi]}],
    lambda v: f"{v:.0f}", ymin=95, ymax=130, rm=100)
c_heat = heatmap(hm)
c_self = col_chart([(y, Y[y]["self_share"] * 100) for y in YRS], lambda v: f"{v:.0f}%", label_idx=range(6), ymax=100, **SM)
c_fresh = line_chart(YRS, [{"name": "신선(면세) 금액 비중", "c": "--s1", "v": [Y[y]["fresh"] * 100 for y in YRS]}],
                     lambda v: f"{v:.0f}%", ymin=0, ymax=80, height=210, w=320, rm=16)
t_points = table(["날짜", "직전 잔액", "직후 잔액", "같은 영수증에 포인트·e머니 결제 표시"],
                 [[d, f"{b_:,}P", f"{a_:,}P", "있음" if u else "표시 없음(OCR 누락 또는 전환 가능)"] for d, b_, a_, u in M["points_drops"]], "num")

yr_rows = [[y, f"{Y[y]['visits']}", won1(Y[y]["per_month"]), won1(Y[y]["avg"]), f"{Y[y]['items']:.1f}",
            pct(Y[y]["disc_rate"]), pct(Y[y]["regular_share"], 0), pct(Y[y]["coupon_share"], 0),
            pct(Y[y]["self_share"], 0), pct(Y[y]["fresh"], 0)] for y in YRS]
t_year = table(["연도", "방문", "월평균 결제", "회당 결제", "품목 수", "할인율", "정가 구매 비중", "쿠폰 사용", "셀프계산대", "신선 비중"], yr_rows, "num")
t_risers = table(["상품(OCR 표기)", "첫 구매 가격", "최근 가격", "변화", "구매"],
                 [[esc(r[0]), f"{r[1]:,}원 ({r[2]})", f"{r[3]:,}원 ({r[4]})", f"+{r[5] * 100:.0f}%", f"{r[6]}회"] for r in M["price_risers"][:6]], "num")
t_over = table(["상품(OCR 표기)", "구매", "내가 낸 가격 범위", "최저가 대비 더 낸 금액"],
               [[esc(r[0]), f"{r[1]}회", f"{r[3]:,}~{r[4]:,}원", f"{r[2]:,}원"] for r in M["saving_top"][:6]], "num")
t_rep = table(["상품(OCR 표기)", "구매 횟수", "중앙 재구매 간격", "규칙성(변동계수)"],
              [[esc(r[0]), f"{r[1]}회", f"{r[2]:.0f}일", f"{r[3]:.2f}"] for r in rep[:7]], "num")
t_cov = table(["항목", "값"], [["검증 통과 영수증", f"{M['n_receipts']}장"], ["기간", f"{M['period'][0]} ~ {M['period'][1]}"],
                              ["제외한 고액 단건", f"{M['big_receipts'][0]['date']} {won(M['big_receipts'][0]['net_paid'])} (가전)" if M["big_receipts"] else "-"]])

CSS = """
:root{--bg:#fff;--card:#fff;--t1:#191919;--t2:#666;--line:#e8e8e8;--grid:#ececec;--axis:#c9c9c9;--s1:#257de0;--s2:#f47230;--s3:#00b894;
--h0:#efefef;--h1:#cce3fd;--h2:#9dc8f7;--h3:#6aabf1;--h4:#338ced;--h5:#1757ac;--soft:#f6f7f9;--accent:#1757ac}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#121212;--card:#191919;--t1:#efefef;--t2:#9c9c9c;--line:#2c2c2c;--grid:#2a2a2a;--axis:#4a4a4a;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--h0:#383838;--h1:#0e3d7e;--h2:#1757ac;--h3:#2370cd;--h4:#338ced;--h5:#6aabf1;--soft:#1f1f1f;--accent:#6aabf1}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--t1);font:16px/1.65 -apple-system,"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:28px 16px 80px}
h1{font-size:28px;line-height:1.25;margin:0 0 6px}h2{font-size:22px;margin:44px 0 6px}h3{font-size:17px;margin:26px 0 4px}
.sub{color:var(--t2);margin:0 0 18px}.tag{display:inline-block;font-size:12px;font-weight:600;color:var(--accent);border:1px solid var(--line);border-radius:99px;padding:2px 10px;margin-bottom:8px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:18px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi b{display:block;font-size:26px;line-height:1.2;letter-spacing:-.5px}.kpi span{color:var(--t2);font-size:13px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:14px 0}
.card h3{margin:0 0 2px}.card p.cap{color:var(--t2);font-size:13px;margin:0 0 8px}
.take{background:var(--soft);border-left:3px solid var(--accent);border-radius:8px;padding:10px 14px;margin:10px 0;font-size:15px}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.chart{width:100%;height:auto;display:block;overflow:visible}.cw{overflow-x:auto;overflow-y:hidden;padding-top:2px}
.grid{stroke:var(--grid);stroke-width:1}.axis{stroke:var(--axis);stroke-width:1}
.ax{fill:var(--t2);font-size:11px}.val{fill:var(--t1);font-size:11px;font-weight:600}.lab{fill:var(--t1);font-size:12px}
.bar{fill:var(--s1)}.ln{fill:none;stroke-width:2;stroke-linejoin:round}.mk{stroke:var(--card);stroke-width:2}
.hit{fill:transparent;cursor:default}.hit:hover{fill:color-mix(in srgb,var(--s1) 8%,transparent)}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;margin:2px 0 6px}.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}
.legend.scale{align-items:center;color:var(--t2);gap:4px}.legend.scale i{margin:0;width:22px;height:12px}
.h0{fill:var(--h0);background:var(--h0)}.h1{fill:var(--h1);background:var(--h1)}.h2{fill:var(--h2);background:var(--h2)}.h3{fill:var(--h3);background:var(--h3)}.h4{fill:var(--h4);background:var(--h4)}.h5{fill:var(--h5);background:var(--h5)}
.hb .row{display:grid;grid-template-columns:minmax(110px,170px) 1fr 74px;gap:10px;align-items:center;padding:5px 0;font-size:14px}
.hb .nm small{display:block;color:var(--t2);font-size:11px;line-height:1.2}.hb .tr{background:var(--soft);border-radius:4px;height:14px;overflow:hidden}
.hb .tr b{display:block;height:100%;background:var(--s1);border-radius:0 4px 4px 0}.hb .nv{text-align:right;font-variant-numeric:tabular-nums}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--t2);font-weight:600;font-size:12.5px;white-space:nowrap}table.num td:not(:first-child){font-variant-numeric:tabular-nums}
details{margin-top:8px;font-size:14px}summary{cursor:pointer;color:var(--t2)}
ol.learn{padding-left:20px}ol.learn li{margin:12px 0}.pill{font-size:12px;font-weight:600;padding:1px 8px;border-radius:99px;border:1px solid var(--line);color:var(--t2);white-space:nowrap}
.hint{display:none;color:var(--t2);font-size:13px;margin:-8px 0 12px}.note{color:var(--t2);font-size:13px}#tt{position:fixed;z-index:9;pointer-events:none;background:var(--t1);color:var(--bg);padding:6px 10px;border-radius:8px;font-size:12.5px;line-height:1.45;display:none;max-width:260px;white-space:pre-line}
@media(max-width:620px){.chart.wide{min-width:470px}.hint{display:block!important}}
@media(max-width:560px){h1{font-size:23px}.hb .row{grid-template-columns:96px 1fr 62px}.kpi b{font-size:22px}}
"""
JS = """
const tt=document.getElementById('tt');
document.addEventListener('pointermove',e=>{const t=e.target.closest('[data-tip]');if(!t){tt.style.display='none';return}
tt.textContent=t.getAttribute('data-tip');tt.style.display='block';const r=tt.getBoundingClientRect();
tt.style.left=Math.min(e.clientX+14,innerWidth-r.width-8)+'px';tt.style.top=Math.max(8,e.clientY-r.height-10)+'px'});
document.addEventListener('pointerleave',()=>tt.style.display='none');
"""

SITE = OUT.suffix.lower() != ".html"
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#1757ac"/>'
           '<rect x="6" y="17" width="4.5" height="9" rx="1.5" fill="#fff"/><rect x="13.75" y="11" width="4.5" height="15" rx="1.5" fill="#fff"/>'
           '<rect x="21.5" y="6" width="4.5" height="20" rx="1.5" fill="#fff"/></svg>')
META = ('<meta name="robots" content="noindex,nofollow,noarchive"><meta name="color-scheme" content="light dark">'
        '<meta name="description" content="개인 영수증 데이터 분석 리포트(비공개)">')
if SITE:
    vc, vj = (hashlib.sha1(x.encode()).hexdigest()[:8] for x in (CSS, JS))
    ASSET_HEAD = f'<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="assets/report.css?v={vc}">'
    ASSET_TAIL = f'<script src="assets/report.js?v={vj}" defer></script>'
else:
    ASSET_HEAD = f'<link rel="icon" href="data:image/svg+xml,{urllib.parse.quote(FAVICON)}"><style>{CSS}</style>'
    ASSET_TAIL = f'<script>{JS}</script>'

doc = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>이마트 6년 영수증 분석</title>{META}{ASSET_HEAD}</head><body><div class="wrap">
<span class="tag">개인 구매 데이터 · 비공개 분석</span>
<h1>이마트 6년 영수증 분석</h1>
<p class="sub">검증을 통과한 영수증 {M['n_receipts']}장 · {M['period'][0]} ~ {M['period'][1]} · 한 사람의 사례이므로 "가설을 세우는 용도"로 읽어주세요.</p>

<p class="hint">← 넓은 차트는 옆으로 밀어서 볼 수 있어요</p>
<div class="kpis">
<div class="kpi"><b>{won(M['total_net'])}</b><span>6년 총 결제 (정가 {won(M['total_gross'])}, 할인 {pct(M['disc_rate'])})</span></div>
<div class="kpi"><b>월 {months_per_visit:.1f}회 · {M['visit_gap']['median']:.0f}일</b><span>평균 방문 횟수 · 방문 간격 중앙값</span></div>
<div class="kpi"><b>+{pi['2026'] - 100:.1f}% → +{npi['2026'] - 100:.1f}%</b><span>내 장바구니 정가 물가 → 실제로 낸 가격 (2021→2026)</span></div>
<div class="kpi"><b>{pct(y21['regular_share'], 0)} → {pct(y26['regular_share'], 0)}</b><span>정가로 산 금액 비중 (2021 → 2026)</span></div>
</div>

<div class="card"><h3>한눈에 보는 다섯 가지</h3><ol class="learn">
<li><b>행사 중심 쇼핑으로 옮겨왔어요.</b> 정가 대비 할인율이 {pct(y21['disc_rate'], 0)}에서 {pct(y26['disc_rate'], 0)}로 올랐고, 정가로 산 금액은 {pct(y21['regular_share'], 0)}에서 {pct(y26['regular_share'], 0)}로 줄었어요.</li>
<li><b>할인이 가격 인상의 절반을 상쇄했어요.</b> 같은 상품의 정가는 {pi['2026'] - 100:.0f}% 올랐지만, 제가 실제로 낸 가격은 {npi['2026'] - 100:.0f}% 올랐어요.</li>
<li><b>지출은 2023년에 꺾였어요.</b> 월평균 결제가 {won(y21['per_month'])}(2021)에서 {won(Y['2023']['per_month'])}(2023)로 줄었어요. 영수증에는 이마트 오프라인 결제만 있어서, 다른 채널로 옮겼는지는 이 데이터로 알 수 없어요.</li>
<li><b>셀프계산대 비중이 급등했어요.</b> 2024년 {pct(Y['2024']['self_share'], 0)} → 2025년 {pct(Y['2025']['self_share'], 0)} → 2026년 {pct(y26['self_share'], 0)}예요.</li>
<li><b>포인트는 적립률 0.1%로 체감이 작아요.</b> 6년간 적립한 {M['points_earned_sum']:,}P는 같은 기간 받은 할인({won(disc_total)})의 {pct(pt_ratio)} 수준이에요.</li></ol></div>

<h2>0. 데이터 확인</h2>
<p class="sub">월별 방문 횟수예요. 비어 있는 달은 없지만, 2023년 이후 방문이 눈에 띄게 줄어요.</p>
<div class="card"><h3>월별 방문 횟수</h3><p class="cap">검증 통과 영수증 기준 · 막대 위에 마우스를 올리면 월과 횟수가 나와요</p>{c_cov}
{details('표로 보기', t_cov)}</div>

<h2>A. 소비자 관점 — 더 스마트하게 장보기</h2>
<h3>A1. 지출 흐름: 방문은 절반으로 줄었고, 회당 결제는 3만원대 후반에서 안정됐어요</h3>
<div class="card"><p class="cap">연도별 (2021~2026, 2026은 10월까지 · 고액 가전 1건 제외)</p>
<div class="grid3"><div><b>월평균 결제액</b>{c_month}</div><div><b>월평균 방문 횟수</b>{c_visit}</div><div><b>회당 평균 결제액</b>{c_avg}</div></div>
<div class="take">월평균 결제는 {pct(1 - y26['per_month'] / y21['per_month'], 0)} 줄었고, 같은 장바구니를 사는 데 내는 가격이 {npi['2026'] - 100:.0f}% 올랐다고 보면 <b>살 수 있는 양은 약 {pct(vol_drop, 0)} 줄어든 셈</b>이에요. 회당 결제는 {won1(y21['avg'])}(2021)에서 줄었다가 2023년 이후 {won1(Y['2023']['avg'])}~{won1(y26['avg'])}에서 안정됐어요. 줄어든 몫이 온라인이나 다른 마트로 간 것인지는 확인이 필요해요.</div></div>

<h3>A2. 할인 활용: 정가로 사는 일이 거의 사라졌어요</h3>
<div class="card"><h3>할인 의존도 추이</h3><p class="cap">세 지표 모두 %, 같은 축</p>{c_disc}
<div class="take">정가로 산 금액은 {pct(y21['regular_share'], 0)} → {pct(y26['regular_share'], 0)}, 할인받은 품목은 {pct(y21['discounted_item_share'], 0)} → {pct(y26['discounted_item_share'], 0)}예요. 행사에 맞춰 사는 습관이 이미 자리 잡았어요.</div>
{details('표로 보기', t_year)}</div>
<div class="card"><h3>어떤 할인이 컸나</h3><p class="cap">할인 라벨을 키워드로 분류한 근사치예요. "기타(라벨 불명)"는 OCR로 라벨이 깨진 것이에요.</p>{c_dtype}
<p class="note">정부 지원(농축산물·수산 할인)과 카드 행사 합계는 전체 품목 할인의 {pct(M['external_funded_share'], 0)}예요. 이마트 외부에서 재원이 나오는 몫으로 볼 수 있어요. 영수증 단위 쿠폰은 별도로 {M['coupon_receipts']}장, 합계 {won(M['coupon_receipt_total'])}이에요.</p></div>

<h3>A3. 내 장바구니 물가: 정가는 올랐지만 내가 낸 가격은 덜 올랐어요</h3>
<div class="card"><h3>같은 상품의 가격 지수 (2021 = 100)</h3><p class="cap">바코드가 같은 포장상품 {M['price_items_tracked']}개, 연도별 중앙값을 이어 붙인 지수 · 비교 표본은 연도마다 {min(v[1] for v in M['price_links'].values())}~{max(v[1] for v in M['price_links'].values())}개예요</p>{c_price}
<div class="take">정가 기준 <b>+{pi['2026'] - 100:.1f}%</b>, 할인을 반영한 실제 가격은 <b>+{npi['2026'] - 100:.1f}%</b>예요. 행사를 활용해서 인상분의 약 {pct(1 - (npi['2026'] - 100) / (pi['2026'] - 100), 0)}를 덜 낸 셈이에요.</div>
{details('가장 많이 오른 상품', t_risers + '<p class="note">상품명은 OCR로 읽은 표기라 일부 글자가 틀릴 수 있어요.</p>')}</div>

<h3>A4. 절약 기회: 같은 상품을 더 비싸게 산 날</h3>
<div class="card"><div class="grid3">
<div class="kpi"><b>{won(sv['upper'])}</b><span>이론상 상한: 같은 상품을 ±6개월 안의 내 최저가로 샀다면 (반복 구매 품목 지출의 {pct(sv['upper_rate'])})</span></div>
<div class="kpi"><b>{won(sv['realistic'])}</b><span>현실적 목표: 같은 기간 내 중앙값 이하로만 샀다면 ({pct(sv['realistic_rate'])})</span></div>
<div class="kpi"><b>{won(bag['spend'])}</b><span>재사용 봉투 {bag['qty']}개 · 방문의 {pct(bag['share'], 0)}에서 구매 (장바구니 지참 시 연 약 {won(bag['spend'] / 6)})</span></div></div>
<div class="take">절약 여지는 "행사 가격을 기다리는 타이밍"에 있어요. 다만 이미 정가 구매 비중이 크게 줄어든 상태라, 남은 여지는 딸기·바지락처럼 <b>가격 변동 폭이 큰 신선품</b>에 몰려 있어요.</div>
{details('최저가 대비 더 낸 금액이 큰 상품', t_over + '<p class="note">가격이 크게 다른 이유가 용량 차이나 OCR 오류일 수도 있어서 상한값으로만 봐주세요.</p>')}</div>

<h3>A5. 방문 패턴</h3>
<div class="card"><h3>요일 × 시간대별 방문 횟수</h3><p class="cap">셀 위에 마우스를 올리면 횟수와 평균 결제액이 나와요</p>{c_heat}
<div class="take">방문의 {pct(M['evening_share'], 0)}가 저녁 6시 이후고, 주말 비중은 {pct(M['weekend_share'], 0)}예요. 가장 많은 칸은 <b>{best_txt}</b>(각 {_mx}회)예요. 방문 간격은 중앙값 {M['visit_gap']['median']:.0f}일, 10번 중 9번은 {M['visit_gap']['p90']:.0f}일 안에 다시 갔어요.</div></div>

<h3>A6. 재구매 주기: 규칙적이지 않은 품목이 대부분이에요</h3>
<div class="card"><p class="cap">8회 이상 산 품목 중 구매가 많은 순. 규칙성은 간격의 변동계수예요(낮을수록 규칙적, 1 이상이면 불규칙).</p>{t_rep}
<div class="take">상위 {len(M['repeat'])}개 품목 중 {irregular}개가 변동계수 0.6 이상이에요. 정기 구독보다 <b>"살 때가 됐을 때 행사 알림"</b>이 더 맞는 모양이에요.</div></div>

<h3>A7. 포인트: 쌓아두지 않고 바로 써요</h3>
<div class="card"><div class="grid3">
<div class="kpi"><b>{M['points_peak'][1]:,}P</b><span>최고 잔액 ({M['points_peak'][0]})</span></div>
<div class="kpi"><b>{pct(M['points_rate'], 2)}</b><span>적립률 (결제액 대비)</span></div>
<div class="kpi"><b>{M['points_used_receipts']}장</b><span>포인트·e머니로 결제한 영수증</span></div></div>
<p class="cap" style="margin-top:12px">잔액이 크게 줄어든 시점 (2,000P 이상 감소)</p>{t_points}
<div class="take">잔액이 {len(M['points_drops'])}번 거의 0까지 내려갔고, 영수증에서 확인되는 사용은 2020-12에 포인트 58,940P로 85,300원 구매 대금을 낸 것이 가장 커요. 적립은 결제액의 {pct(M['points_rate'], 2)}라서 <b>포인트는 "쌓아두는 혜택"이 아니라 "모았다가 한 번에 쓰는 현금"</b>처럼 쓰였어요. 유효기간은 2020~2025년 영수증에서 2년, 2026년 영수증에서 3년으로 안내돼요.</div></div>

<h2>B. 이마트 관점 — 데이터를 고객에게 돌려줄 때의 비즈니스 러닝</h2>
<p class="sub">A에서 만든 "내 스마트 쇼핑 기능"을 이마트가 고객에게 제공한다고 가정하고, 이 한 사람의 데이터가 말해주는 것을 정리했어요.</p>
<h3>B1. 한 고객의 6년 여정</h3>
<div class="card">{t_year}<p class="note">방문 빈도는 줄고 할인 의존도와 셀프계산대 비중은 커졌어요. 이마트 입장에서는 "같은 고객이 점점 더 행사를 보고 와서, 덜 자주, 스스로 계산하고 간다"는 모양이에요.</p></div>

<div class="grid3">
<div class="card"><h3>셀프계산대 전환</h3><p class="cap">연도별 셀프 비중(기계번호 대역으로 추정)</p>{c_self}
<p class="note">셀프 {ch['셀프']['n']:.0f}회는 회당 {won(ch['셀프']['avg'])}, 유인 {ch['유인']['n']:.0f}회는 {won(ch['유인']['avg'])}예요. 셀프 비중이 커진 시기에 객단가도 낮아졌지만, 인과는 아니에요.</p></div>
<div class="card"><h3>신선 비중의 상승</h3><p class="cap">면세(농축수산물) 금액 비중</p>{c_fresh}
<p class="note">2026년에 {pct(y26['fresh'], 0)}까지 올랐어요. 정부 지원·S-POINT 행사가 신선품에 몰린 시기와 겹쳐요.</p></div></div>

<div class="card"><h3>쿠폰은 "큰 장보기 날"에 쓰였어요</h3>
<p class="cap">쿠폰을 쓴 영수증 {ce['n_with']}장 vs 쓰지 않은 영수증</p>
{hbars([('쿠폰 사용: 회당 결제', ce['avg_with']), ('쿠폰 미사용: 회당 결제', ce['avg_without'])], won1)}
{hbars([('쿠폰 사용: 품목 수', ce['items_with']), ('쿠폰 미사용: 품목 수', ce['items_without'])], lambda v: f'{v:.1f}개')}
<div class="take">쿠폰을 쓴 날은 결제액이 {ce['avg_with'] / ce['avg_without']:.1f}배, 품목이 {ce['items_with'] / ce['items_without']:.1f}배예요. 쿠폰이 큰 장보기를 만든 건지, 큰 장보기에 쿠폰을 쓴 건지는 이 데이터로 구분할 수 없어요. 쿠폰 평균 금액은 {won(ce['avg_coupon'])}으로 정가의 약 {pct(ce['avg_coupon'] / ce['gross_with'], 0)}예요.</div></div>

<h3>B2. 고객 데이터 환원 서비스 6가지 평가</h3>
<div class="card"><div class="tw"><table><thead><tr><th>서비스</th><th>이 고객의 근거</th><th>이마트에 주는 의미</th></tr></thead><tbody>
<tr><td><b>내 장바구니 물가 리포트</b></td><td>정가 +{pi['2026'] - 100:.0f}% vs 낸 가격 +{npi['2026'] - 100:.0f}%</td><td>"할인이 인상분의 절반을 흡수"를 고객에게 보여줄 수 있어요. 신뢰 마케팅 소재가 될 수 있어요. 다만 고객이 받은 할인 규모도 같은 데이터로 그대로 드러나요.</td></tr>
<tr><td><b>개인 최저가 타이밍 알림</b></td><td>이론상 절약 상한 {pct(sv['upper_rate'], 1)}, 현실 {pct(sv['realistic_rate'], 1)} (반복 구매 품목 기준)</td><td>고객 이득은 작지만 확실해요. 이마트에는 마진 압박이 아니라 <b>수요를 행사 시점으로 모으는 도구</b>가 될 수 있어요.</td></tr>
<tr><td><b>정기구매 제안</b></td><td>상위 반복 품목 {len(M['repeat'])}개 중 {irregular}개가 불규칙</td><td>구독형은 일부 품목에만 맞아요. 대부분은 "때가 됐을 때 알림"이 더 맞아요.</td></tr>
<tr><td><b>개인화 쿠폰</b></td><td>쿠폰 사용 {pct(M['coupon_receipts'] / M['n_receipts'], 0)}, 쓴 날은 큰 장보기</td><td>쿠폰이 대부분 큰 장보기에 쓰였어요. 영수증의 대다수인 <b>소액 잦은 방문</b>에는 아직 설계 여지가 있어요.</td></tr>
<tr><td><b>포인트 소진·적립 안내</b></td><td>적립률 {pct(M['points_rate'], 2)}, 잔액은 {len(M['points_drops'])}번 거의 0으로</td><td>적립 {M['points_earned_sum']:,}P는 할인 규모의 {pct(pt_ratio)}예요. 고객이 체감하는 혜택은 포인트보다 <b>행사 가격</b>이에요.</td></tr>
<tr><td><b>시간대·계산대 안내</b></td><td>저녁 방문 {pct(M['evening_share'], 0)}, 셀프 {pct(y26['self_share'], 0)}</td><td>혼잡 시간대 분산과 셀프 사용 안내는 운영 효율과 직결돼요.</td></tr>
</tbody></table></div></div>

<h3>B3. 여기서 얻은 비즈니스 러닝</h3>
<div class="card"><ol class="learn">
<li><b>고객은 이미 "가격에 똑똑한" 쪽으로 움직였어요.</b> 데이터를 돌려주는 서비스는 새 행동을 만들기보다 <b>이미 있는 행사 의존을 편하게 만드는 일</b>이에요. 마진을 지키려면 "무엇을 돌려줄지"가 아니라 "어떤 품목의 어떤 구간을 돌려줄지"를 골라야 해요.</li>
<li><b>투명성은 마진 리스크이자 신뢰 자산이에요.</b> 고객이 자기 최저가를 알게 되면 절약 상한이 {pct(sv['upper_rate'], 0)}대까지 가능해요. 다만 현실적인 몫은 {pct(sv['realistic_rate'], 0)}대라, <b>리스크는 제한적이고 신뢰 효과는 클 수 있어요</b>(이 가정은 다수 고객 데이터로 검증이 필요해요).</li>
<li><b>빈도 감소가 가장 큰 신호예요.</b> 회당 결제는 2023년 이후 3만원대 후반에서 안정됐지만, 월 방문은 {Y['2021']['visits'] / 12:.1f}회에서 {y26['visits'] / 10:.1f}회로 줄었어요. 서비스의 1순위 목표는 할인이 아니라 <b>방문 빈도 회복</b>이어야 해요.</li>
<li><b>쿠폰은 소액 방문으로 넓힐 여지가 있어요.</b> 지금은 큰 장보기에만 쓰였어요.</li>
<li><b>셀프계산대 전환은 객단가와 함께 봐야 해요.</b> 셀프 비중이 80%를 넘은 시기에 회당 결제는 크게 변하지 않았어요. 운영 효율의 이득이 고객 경험 저하로 이어지지 않았는지는 만족도 데이터가 필요해요.</li>
<li><b>영수증 데이터의 한계도 러닝이에요.</b> 상품 용량·무게, 정확한 상품명, 쿠폰 조건이 영수증에 없어서 "단가 비교"와 "쿠폰 효과"는 추정에 머물러요. 고객에게 돌려주는 서비스를 만들려면 <b>상품 마스터와 연결된 구조화 데이터</b>가 필수예요.</li></ol></div>

<h2>C. 한계와 다음 단계</h2>
<div class="card"><ul>
<li><b>한 사람의 사례</b>예요. 일반화하려면 다수 고객 데이터가 필요해요.</li>
<li><b>이마트 오프라인 영수증만</b> 담겨 있어요. 2023년의 급감 원인(생활 변화 vs 다른 채널 이동)은 알 수 없어요.</li>
<li>스캔본 OCR 결과 중 <b>품목 합계가 영수증 합계와 정확히 일치하는 {M['n_receipts']}장 전부</b>를 사용했어요. 일부는 합계로 검증되는 경우에만 적용되는 규칙 보정(OCR 숫자·기호 오류)을 거쳤어요. 상품명은 OCR 표기라 일부 틀릴 수 있어요.</li>
<li>키워드 기반 상품 분류는 미분류가 {pct(M['cat_unclassified_share'], 0)}여서 이 리포트에서 뺐어요. <b>신선/가공 구분(면세 표시)</b>만 사용했어요.</li>
<li>셀프/유인 구분은 POS 기계번호 대역으로 추정했어요.</li>
<li>다음 단계 제안: ① 바코드 기반 상품 사전과 카테고리 분류 ② 월별 방문 공백(특히 2023년 이후) 원인 확인 ③ 같은 분석을 다른 고객 샘플에 적용.</li></ul></div>
</div><div id="tt"></div>{ASSET_TAIL}</body></html>"""

if SITE:
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(doc, encoding="utf-8")
    (OUT / "assets" / "report.css").write_text(CSS, encoding="utf-8")
    (OUT / "assets" / "report.js").write_text(JS, encoding="utf-8")
    (OUT / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    tmpl = Path(__file__).resolve().parent.parent / "deploy"          # 배포 템플릿(데이터 없음)
    for name in ("nginx.conf", "Dockerfile", "docker-compose.yml", "README.md", ".gitignore"):
        if (tmpl / name).exists():
            shutil.copy(tmpl / name, OUT / name)
    print("saved site", OUT, sorted(p.name for p in OUT.iterdir()))
else:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    print("saved", OUT, f"{len(doc) / 1024:.0f}KB")
