#!/usr/bin/env python3
"""파싱된 영수증(receipts.csv, items.csv) → 소비자/기업 관점 분석 지표(metrics.json).

사용법: python3 -I analyze.py <receipts.csv 가 있는 폴더> <metrics.json 경로>
검증 통과(valid=OK) 영수증만 사용한다. 개인 식별 정보는 다루지 않는다.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])

# ---------------------------------------------------------------- 로드
R = pd.read_csv(D / "receipts.csv", encoding="utf-8-sig", dtype=str)
I = pd.read_csv(D / "items.csv", encoding="utf-8-sig", dtype=str)
for c in ["gross", "item_discount", "coupon", "pay_target", "n_items", "parking_to_pay_min", "points_earned",
          "points_total", "points_available", "points_valid_years", "deposit"]:
    R[c] = pd.to_numeric(R[c], errors="coerce")
for c in ["unit_price", "qty", "amount", "discount", "net_amount", "tax_free"]:
    I[c] = pd.to_numeric(I[c], errors="coerce")
R = R[R.valid == "OK"].copy()
I = I[I.receipt_id.isin(R.receipt_id)].copy()
R["dt"] = pd.to_datetime(R.date + " " + R.time)
R["year"], R["ym"] = R.dt.dt.year, R.dt.dt.strftime("%Y-%m")
R["wd"], R["hour"] = R.dt.dt.weekday, R.dt.dt.hour
R["net_paid"] = R.gross - R.item_discount - R.coupon
R["pre"] = R.receipt_id.str.split("-").str[1].str[:2]
R["chan"] = np.where(R.pre.isin(["76", "79", "75"]), "셀프", "유인")      # 기계번호 대역으로 추정(교차표 근거)
R = R.sort_values("dt").reset_index(drop=True)
I = I.merge(R[["receipt_id", "dt", "year", "chan"]], on="receipt_id")


def clean_name(n):
    n = str(n)
    n = re.sub(r"(\d)\[", r"\1L", n)
    n = re.sub(r"[\s_]+", " ", n).strip(" *△▲_-")
    if "재사용20" in n:
        return "재사용 봉투(20L)"
    return n


I["name"] = I.name.map(clean_name)
# 바코드별 대표 이름: 가장 많이 나온 철자
best = I[I.barcode.notna()].groupby("barcode").name.agg(lambda s: Counter(s).most_common(1)[0][0])
I["barcode"] = I.barcode.fillna("")
I["pname"] = I.barcode.map(best).fillna(I.name)
BAG = I.pname == "재사용 봉투(20L)"

M = {}
yrs = [2021, 2022, 2023, 2024, 2025, 2026]       # 2020은 2개월뿐이라 연도 비교에서 제외
M["n_receipts"] = len(R)
M["period"] = [R.date.min(), R.date.max()]
M["total_net"] = int(R.net_paid.sum())
M["total_gross"] = int(R.gross.sum())
M["total_disc"] = int(R.item_discount.sum() + R.coupon.sum())
M["disc_rate"] = M["total_disc"] / M["total_gross"]
M["months"] = int(len(pd.period_range(R.dt.min(), R.dt.max(), freq="M")))
M["big_receipts"] = R[R.net_paid >= 300000][["date", "net_paid"]].to_dict("records")

# ---------------------------------------------------------------- 월별/연도별
mm = R.groupby("ym").size().reindex(pd.period_range("2020-11", "2026-10", freq="M").astype(str), fill_value=0)
M["monthly_visits"] = [[k, int(v)] for k, v in mm.items()]
core = R[(R.net_paid < 300000)]                  # 고액(가전 등) 제외 장보기 기준
Y = {}
for y in yrs:
    r = core[core.year == y]
    it = I[(I.year == y) & I.receipt_id.isin(r.receipt_id)]
    gross = r.gross.sum()
    nodisc = it[it.discount == 0].amount.sum()
    Y[y] = dict(visits=len(r), net=int(r.net_paid.sum()), avg=float(r.net_paid.mean()), med=float(r.net_paid.median()),
                items=float(r.n_items.mean()), disc_rate=float((r.item_discount.sum() + r.coupon.sum()) / gross),
                item_disc_rate=float(r.item_discount.sum() / gross),
                fresh=float(it[it.tax_free == 1].net_amount.sum() / it.net_amount.sum()),
                regular_share=float(nodisc / it.amount.sum()), discounted_item_share=float((it.discount > 0).mean()),
                coupon_share=float((r.coupon > 0).mean()), self_share=float((r.chan == "셀프").mean()),
                per_month=float(r.net_paid.sum() / (10 if y == 2026 else 12)))
M["year"] = {str(k): v for k, v in Y.items()}

Ic = I[I.receipt_id.isin(core.receipt_id)]
BAGc = Ic.pname == "재사용 봉투(20L)"
mn = core.groupby("ym").net_paid.sum().reindex(pd.period_range("2020-11", "2026-10", freq="M").astype(str), fill_value=0)
M["monthly_net"] = [[k, int(v)] for k, v in mn.items()]

# ---------------------------------------------------------------- 할인 구조
def dtype_of(label):
    l = str(label)
    if re.search(r"카드", l):
        return "카드 행사"
    if re.search(r"농식품|농축산|농할|수산|해수부|정부", l):
        return "정부 지원"
    if re.search(r"1\+1|2\+1|증정|골라담|균일가|\d개\s*\d|2개이상|구매시|묶음", l):
        return "묶음·증정"
    if re.search(r"S-?\s?POINT|에누리|포인트", l, re.I):
        return "S-POINT·에누리"
    if re.search(r"쿠폰|현장|VIP|룰렛|할인권", l):
        return "쿠폰·현장할인"
    if re.search(r"\d+\s*%", l):
        return "비율 할인"
    if "행사" in l:
        return "일반 가격행사"
    return "기타(라벨 불명)"


dd = I[I.discount > 0].copy()
dd["dtype"] = dd.discount_label.map(dtype_of)
by_type = dd.groupby("dtype").discount.agg(["sum", "count"]).sort_values("sum", ascending=False)
M["disc_by_type"] = [[k, int(v["sum"]), int(v["count"])] for k, v in by_type.iterrows()]
M["coupon_receipt_total"] = int(R.coupon.sum())
M["coupon_receipts"] = int((R.coupon > 0).sum())
ext = dd[dd.dtype.isin(["정부 지원", "카드 행사"])].discount.sum()
M["external_funded_share"] = float(ext / dd.discount.sum())

# ---------------------------------------------------------------- 카테고리(키워드, 근사)
CATS = [
    ("봉투", r"재사용 봉투"),
    ("정육·계란", r"삼겹|목살|갈비|한우|돼지|닭|계란|유정란|소고기|불고기|오리|항정|앞다리|등심|차돌|수육"),
    ("수산", r"연어|서더리|바지락|오징어|새우|고등어|갈치|생선|굴|전복|꽃게|가리비|홍가리|낙지|문어|조기|회|미역|해물|자미|멸치"),
    ("유제품", r"우유|치즈|요거|요플레|버터|두유|야쿠르트|발효유|우유"),
    ("음료·주류", r"콜라|사이다|주스|생수|아이시스|삼다수|맥주|테라|소주|참이슬|와인|막걸리|커피|음료|워터|탄산|주류|하이볼|켈리|한맥|카스"),
    ("면·즉석·냉동", r"라면|짜파|국수|파스타|스파게|만두|냉동|햇반|즉석|떡볶이|돈까스|피자|간편|밀키트|우동|짜장|볶음밥|국밥|찌개|부대|탕|떡국"),
    ("과자·간식·빵", r"과자|초콜|젤리|스낵|쿠키|빵|케익|아이스|사탕|껌|캔디|팝콘|감자칩|꼬깔|새우깡|웨하스|약과|호떡|캐슈|견과|오뚜기"),
    ("양념·장류·식용유", r"간장|고추장|된장|소금|설탕|식용유|올리브|양념|김치|참기름|소스|케첩|식초|마늘|양파|대파|생강|청양|고춧가루|맛김|김\b"),
    ("생활용품", r"세제|휴지|티슈|샴푸|칫솔|비누|쓰레기|물티슈|청소|살균|에탄올|섬유|화장|치약|바디|주방|랩|호일|수세미"),
]


def cat_of(r):
    for c, pat in CATS:
        if re.search(pat, r.pname):
            return c
    return "채소·과일·기타신선" if r.tax_free == 1 else "기타 가공·공산품"


I["cat"] = I.apply(cat_of, axis=1)
Ic = I[I.receipt_id.isin(core.receipt_id)]
BAGc = Ic.pname == "재사용 봉투(20L)"
cc = Ic[~BAGc].groupby("cat").net_amount.sum().sort_values(ascending=False)
M["cat_total"] = [[k, int(v)] for k, v in cc.items()]
ct = Ic[~BAGc].pivot_table(index="year", columns="cat", values="net_amount", aggfunc="sum").fillna(0)
ct = ct.loc[[y for y in yrs if y in ct.index]]
M["cat_year_share"] = {c: [float(ct.loc[y, c] / ct.loc[y].sum()) for y in ct.index] for c in ct.columns}
M["cat_years"] = [int(y) for y in ct.index]
M["cat_unclassified_share"] = float(cc[["기타 가공·공산품", "채소·과일·기타신선"]].sum() / cc.sum())

# ---------------------------------------------------------------- 봉투
b = I[BAG]
M["bag"] = dict(receipts_with=int(b.receipt_id.nunique()), share=float(b.receipt_id.nunique() / len(R)),
                qty=int(b.qty.sum()), spend=int(b.amount.sum()))

# ---------------------------------------------------------------- 가격: 내 장바구니 물가
pk = I[(~BAG) & (I.qty > 0) & I.barcode.str.match(r"^88\d{11}$", na=False) & (I.year >= 2021)]
py = pk.groupby(["barcode", "year"]).unit_price.median().unstack()
idx, base = {2021: 100.0}, 100.0
links = {}
for y in yrs[1:]:
    both = py[[y - 1, y]].dropna() if y - 1 in py and y in py else pd.DataFrame()
    if len(both) >= 8:
        g = float(np.exp(np.log(both[y] / both[y - 1]).mean()))
        base *= g
        links[y] = (g - 1, len(both))
        idx[y] = base
pk = pk.assign(nu=pk.net_amount / pk.qty)
pn = pk.groupby(["barcode", "year"]).nu.median().unstack()
nidx, nb = {2021: 100.0}, 100.0
for y in yrs[1:]:
    both = pn[[y - 1, y]].dropna() if y - 1 in pn and y in pn else pd.DataFrame()
    if len(both) >= 8:
        nb *= float(np.exp(np.log(both[y] / both[y - 1]).mean()))
        nidx[y] = nb
M["net_price_index"] = {str(k): round(v, 1) for k, v in nidx.items()}
M["price_index"] = {str(k): round(v, 1) for k, v in idx.items()}
M["price_links"] = {str(k): [round(v[0], 4), v[1]] for k, v in links.items()}
rows = []
for bc, s in py.iterrows():
    s = s.dropna()
    if len(s) >= 2 and s.index.max() - s.index.min() >= 2:
        n = int((pk.barcode == bc).sum())
        rows.append((best.get(bc, bc), int(s.iloc[0]), int(s.index.min()), int(s.iloc[-1]), int(s.index.max()),
                     float(s.iloc[-1] / s.iloc[0] - 1), n))
rows = [r for r in rows if r[6] >= 3]
rows.sort(key=lambda r: -r[5])
M["price_risers"] = rows[:10]
M["price_fallers"] = sorted(rows, key=lambda r: r[5])[:4]
M["price_items_tracked"] = len(rows)

# ---------------------------------------------------------------- 절약 기회: 같은 상품, 다른 가격
cand = I[(~BAG) & (I.qty > 0) & I.barcode.str.len().ge(12)].copy()
cand["nu"] = cand.net_amount / cand.qty
cnt = cand.groupby("barcode").size()
cand = cand[cand.barcode.isin(cnt[cnt >= 3].index)]
ref_min, ref_med = [], []
for bc, g in cand.groupby("barcode"):
    for i, r in g.iterrows():
        w = g[(g["dt"] - r["dt"]).abs() <= pd.Timedelta(days=180)]
        ref_min.append((i, w.nu.min(), w.nu.median()))
rm = pd.DataFrame(ref_min, columns=["i", "mn", "md"]).set_index("i")
cand = cand.join(rm)
cand["over_min"] = ((cand.nu - cand.mn).clip(lower=0) * cand.qty)
cand["over_med"] = ((cand.nu - cand.md).clip(lower=0) * cand.qty)
spend_c = cand.net_amount.sum()
M["saving"] = dict(items=int(cand.barcode.nunique()), lines=len(cand), spend=int(spend_c),
                   upper=int(cand.over_min.sum()), upper_rate=float(cand.over_min.sum() / spend_c),
                   realistic=int(cand.over_med.sum()), realistic_rate=float(cand.over_med.sum() / spend_c),
                   all_spend=int(I.net_amount.sum()))
top_over = cand.groupby("barcode").agg(name=("pname", "first"), n=("nu", "size"), over=("over_min", "sum"),
                                      lo=("nu", "min"), hi=("nu", "max")).sort_values("over", ascending=False).head(8)
M["saving_top"] = [[r["name"], int(r["n"]), int(r["over"]), int(r["lo"]), int(r["hi"])] for _, r in top_over.iterrows()]
M["saving_by_year"] = {str(y): int(cand[cand.year == y].over_min.sum()) for y in yrs}

# ---------------------------------------------------------------- 재구매 주기
rep = []
for bc, g in I[(~BAG) & (I.qty > 0) & (I.barcode != "")].groupby("barcode"):
    days = g.dt.dt.normalize().drop_duplicates().sort_values()
    if len(days) >= 8:
        iv = days.diff().dt.days.dropna()
        rep.append((best[bc], len(days), float(iv.median()), float(iv.std() / iv.mean()), int(g.net_amount.sum())))
rep.sort(key=lambda r: -r[1])
M["repeat"] = rep[:12]
reg = [r for r in rep if r[3] < 1.0]
M["repeat_spend_share"] = float(sum(r[4] for r in rep) / Ic[~BAGc].net_amount.sum())

# ---------------------------------------------------------------- 방문 패턴
blk = pd.cut(R.hour, [-1, 11, 14, 17, 20, 24], labels=["오전(~12시)", "점심(12~15)", "오후(15~18)", "저녁(18~21)", "야간(21시~)"])
R["blk"] = blk
M["heat_wd_blk"] = {"rows": ["월", "화", "수", "목", "금", "토", "일"], "cols": list(blk.cat.categories),
                    "n": [[int(((R.wd == w) & (R.blk == c)).sum()) for c in blk.cat.categories] for w in range(7)],
                    "avg": [[float(R[(R.wd == w) & (R.blk == c)].net_paid.mean()) if ((R.wd == w) & (R.blk == c)).sum() >= 3 else None
                             for c in blk.cat.categories] for w in range(7)]}
M["weekend_share"] = float((R.wd >= 5).mean())
M["evening_share"] = float(R.hour.ge(18).mean())
gap = R.dt.diff().dt.days.dropna()
M["visit_gap"] = dict(median=float(gap.median()), mean=float(gap.mean()), p90=float(gap.quantile(.9)))
ch = R[R.net_paid < 300000].groupby("chan").agg(n=("net_paid", "size"), avg=("net_paid", "mean"), items=("n_items", "mean"),
                                               dwell=("parking_to_pay_min", "mean"))
M["channel"] = {k: {kk: float(vv) for kk, vv in v.items()} for k, v in ch.iterrows()}
M["self_first"] = R[R.chan == "셀프"].date.min()
dw = R[(R.parking_to_pay_min.notna()) & (R.net_paid < 300000)]
M["dwell"] = dict(n=len(dw), median=float(dw.parking_to_pay_min.median()),
                  corr=float(dw[["parking_to_pay_min", "net_paid"]].corr().iloc[0, 1]),
                  by_bin=[[lab, int(len(g)), float(g.net_paid.mean())] for lab, g in
                          dw.groupby(pd.cut(dw.parking_to_pay_min, [-1, 30, 45, 60, 90, 600],
                                            labels=["~30분", "30~45분", "45~60분", "60~90분", "90분+"]), observed=True)])

# ---------------------------------------------------------------- 포인트
p = R[R.points_total.notna()][["dt", "points_total", "points_available"]]
M["points_series"] = [[str(a.date()), int(b)] for a, b in zip(p.dt, p.points_total)]
ps = R[R.points_total.notna()][["date", "points_total", "payments"]].reset_index(drop=True)
ps["d"] = ps.points_total.diff()
def _used(r, drop):
    """결제수단에 포인트·머니 표기가 있거나, 카드가 아닌 결제수단 금액이 잔액 감소분과 ±25% 이내로 맞으면 사용으로 본다."""
    pay = str(r.payments)
    if re.search(r"포인트|머니", pay):
        return True
    for part in pay.split(";"):
        m = re.search(r"=(\d+)\s*$", part.strip())
        if m and "카드" not in part and abs(int(m.group(1)) - drop) <= 0.25 * drop:
            return True
    return False


M["points_drops"] = [[r.date, int(ps.points_total[i - 1]), int(r.points_total), _used(r, ps.points_total[i - 1] - r.points_total)]
                     for i, r in ps.iterrows() if i > 0 and r.d < -2000]
M["points_peak"] = [ps.loc[ps.points_total.idxmax(), "date"], int(ps.points_total.max())]
M["points_earned_sum"] = int(R.points_earned.sum())
M["points_rate"] = float(R.points_earned.sum() / R.net_paid[R.points_earned.notna()].sum())
M["points_valid_by_year"] = {str(y): float(R[R.year == y].points_valid_years.mean()) for y in range(2020, 2027)
                             if R[R.year == y].points_valid_years.notna().any()}
M["points_used_receipts"] = int(R.payments.fillna("").str.contains("포인트").sum()) if "payments" in R else 0

# ---------------------------------------------------------------- 쿠폰 효과
cw = core[core.coupon > 0]
cn = core[core.coupon == 0]
M["coupon_effect"] = dict(n_with=len(cw), avg_with=float(cw.net_paid.mean()), avg_without=float(cn.net_paid.mean()),
                          items_with=float(cw.n_items.mean()), items_without=float(cn.n_items.mean()),
                          gross_with=float(cw.gross.mean()), gross_without=float(cn.gross.mean()),
                          avg_coupon=float(cw.coupon.mean()))

# ---------------------------------------------------------------- 함께 산 상품(연관)
top = I[(~BAG) & (I.barcode != "")].groupby("barcode").receipt_id.nunique().sort_values(ascending=False).head(60).index
bk = I[I.barcode.isin(top)].groupby("receipt_id").barcode.apply(set)
nR = len(R)
pc = Counter(); sc = Counter()
for s in bk:
    for a in s:
        sc[a] += 1
    s = sorted(s)
    for i in range(len(s)):
        for j in range(i + 1, len(s)):
            pc[(s[i], s[j])] += 1
pairs = [(best[a], best[b], c, c * nR / (sc[a] * sc[b])) for (a, b), c in pc.items() if c >= 6]
pairs.sort(key=lambda t: -t[3])
M["pairs"] = pairs[:6]

# ---------------------------------------------------------------- 단일 대형 구매 제외 후 상위 지표
M["top_items_spend"] = [[k, int(v)] for k, v in Ic[~BAGc].groupby("pname").net_amount.sum().sort_values(ascending=False).head(10).items()]
M["top_items_count"] = [[k, int(v)] for k, v in Ic[~BAGc].groupby("pname").receipt_id.nunique().sort_values(ascending=False).head(10).items()]

OUT.write_text(json.dumps(M, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
print("saved", OUT)
