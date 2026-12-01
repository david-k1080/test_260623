#!/usr/bin/env python3
"""파싱된 영수증(receipts.csv, items.csv) → 탐색형 대시보드 사이트.

사용법: python3 -I build_dashboard.py <receipts.csv 가 있는 폴더> <출력 폴더 또는 *.html>
        출력이 *.html 이면 아티팩트용 단일 파일(<html>/<head>/<body> 태그 없이 CSS·JS·데이터를 인라인)을 만든다.
출력:   index.html, assets/app.css, assets/charts.js, assets/app.js, assets/data.js,
        favicon.svg, robots.txt (+ ../deploy 의 nginx.conf, Dockerfile, docker-compose.yml, README.md)
검증을 통과한(valid=OK) 영수증만 사용한다. 카드번호·차량번호·담당자 정보는 원래 CSV 에도 없다.
"""
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])

# 영수증 OCR 표기를 사람이 읽을 수 있게 고친 이름(이미지로 확인한 것만). 키는 정리 후의 OCR 표기.
ALIASES = {
    "오뚜기식조1.8L(양조)": "오뚜기 식초 1.8L(양조)",
    "손질 바지락(8000)": "손질 바지락 800g",
    "손질 바지락(1(0/봉)": "손질 바지락 1kg/봉",
    "딸기 5000/팩": "딸기 500g/팩",
    "노브랜드 피클 72001": "노브랜드 피클 720ml",
    "농심 안성탕면 1259*5": "농심 안성탕면 125g×5",
    "농심 새우짱900": "농심 새우깡(표기: 새우짱900)",
    "매일우유 오리지널 9": "매일우유 오리지널",
    "삼다수 330ml*20": "삼다수 330ml×20",
    "농심 신라면 건면 970": "농심 신라면 건면",
    "16『18\\00(이워드)": "고가 가전 1건(영수증 표기 불명)",
}
TYPES = ["일반 가격행사", "S-POINT·에누리", "묶음·증정", "정부 지원", "카드 행사", "쿠폰·현장할인", "비율 할인", "기타(라벨 불명)"]


def dtype_of(label):
    l = str(label)
    if re.search(r"카드", l):
        return 4
    if re.search(r"농식품|농축산|농할|수산|해수부|정부", l):
        return 3
    if re.search(r"1\+1|2\+1|증정|골라담|균일가|\d개\s*\d|2개이상|구매시|묶음", l):
        return 2
    if re.search(r"S-?\s?POINT|에누리|포인트", l, re.I):
        return 1
    if re.search(r"쿠폰|현장|VIP|룰렛|할인권", l):
        return 5
    if re.search(r"\d+\s*%", l):
        return 6
    if "행사" in l:
        return 0
    return 7


def clean_name(n):
    n = re.sub(r"(\d)\[", r"\1L", str(n))
    n = re.sub(r"[\s_]+", " ", n).strip(" *△▲_-")
    n = re.sub(r"^[^0-9A-Za-z가-힣(]+", "", n)          # 앞에 붙은 OCR 잡문자 제거
    return "재사용 봉투(20L)" if "재사용20" in n else n


def clean_label(s):
    return re.sub(r"^[\sㄴᄂ*★\[\]]+|[\s\]]+$", "", str(s or "").replace("[", "").replace("]", " ")).strip()


def num(x, d=0):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return d


R = list(csv.DictReader(open(SRC / "receipts.csv", encoding="utf-8-sig")))
I = list(csv.DictReader(open(SRC / "items.csv", encoding="utf-8-sig")))
R = sorted([r for r in R if r["valid"] == "OK"], key=lambda r: (r["date"], r["time"]))
rindex = {r["receipt_id"]: i for i, r in enumerate(R)}
I = [it for it in I if it["receipt_id"] in rindex]

# 상품: 바코드별 대표 이름 → 별칭 → 같은 이름끼리 한 상품으로
by_bc = {}
for it in I:
    if it["barcode"]:
        by_bc.setdefault(it["barcode"], Counter())[clean_name(it["name"])] += 1
canon = {b: c.most_common(1)[0][0] for b, c in by_bc.items()}


def pname(it):
    n = canon.get(it["barcode"]) or clean_name(it["name"])
    return ALIASES.get(n, n)


names = sorted({pname(it) for it in I})
pidx = {n: i for i, n in enumerate(names)}
pk = {n: [] for n in names}
for it in I:
    pk[pname(it)].append(it["barcode"])
products = []
for n in names:
    bcs = [b for b in pk[n] if b]
    packaged = int(bool(bcs) and all(re.fullmatch(r"88\d{11}", b) for b in bcs))
    products.append([n, packaged])

labels, lidx = [""], {"": 0}
items = []
for it in I:
    lab = clean_label(it["discount_label"]) if it["discount"] not in ("", "0") else ""
    if lab not in lidx:
        lidx[lab] = len(labels)
        labels.append(lab)
    disc = num(it["discount"])
    items.append([rindex[it["receipt_id"]], pidx[pname(it)], num(it["qty"]), num(it["unit_price"]), num(it["amount"]), disc,
                  num(it["net_amount"]), num(it["tax_free"]), dtype_of(lab) if disc else -1, lidx[lab]])

receipts = []
for r in R:
    gross, idisc, coupon = num(r["gross"]), num(r["item_discount"]), num(r["coupon"])
    flag = int(bool(re.search(r"보정|추정", r.get("warnings", "") or "")) or r.get("corrected") == "1")
    chan = 1 if r["receipt_id"].split("-")[1][:2] in ("76", "79", "75") else 0     # POS 기계번호 대역으로 추정
    receipts.append([r["date"], r["time"], chan, num(r["n_items"]), gross, idisc, coupon, gross - idisc - coupon,
                     num(r["points_earned"], -1), num(r["points_total"], -1), flag])

data = {"built": date.today().isoformat(), "types": TYPES, "labels": labels, "products": products,
        "rids": [r["receipt_id"] for r in R], "receipts": receipts, "items": items}
payload = "window.DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"

if OUT.suffix.lower() == ".html":
    css = (HERE / "src" / "app.css").read_text(encoding="utf-8")
    body = re.search(r"<body>(.*?)<script src=", (HERE / "src" / "index.html").read_text(encoding="utf-8"), re.S).group(1)
    js = lambda t: t.replace("</script", "<\\/script")
    page = ("<title>장보기 대시보드</title>\n<meta name=\"claude:viewport-fit-sides\" content=\"cover\">\n<style>\n" + css + "\n</style>\n" + body.strip() + "\n"
            "<script>window.HOST_THEME=true;</script>\n<script>" + js(payload) + "</script>\n<script>" + js((HERE / "src" / "charts.js").read_text(encoding="utf-8")) + "</script>\n"
            "<script>" + js((HERE / "src" / "app.js").read_text(encoding="utf-8")) + "</script>\n")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"saved {OUT} | 단일 파일 {len(page) / 1024:.0f}KB | 영수증 {len(receipts)}")
    sys.exit(0)

(OUT / "assets").mkdir(parents=True, exist_ok=True)
(OUT / "assets" / "data.js").write_text(payload, encoding="utf-8")
ver = {}
for name in ("app.css", "charts.js", "app.js"):
    txt = (HERE / "src" / name).read_text(encoding="utf-8")
    (OUT / "assets" / name).write_text(txt, encoding="utf-8")
    ver[name] = hashlib.sha1(txt.encode()).hexdigest()[:8]
ver["data.js"] = hashlib.sha1(payload.encode()).hexdigest()[:8]
html = (HERE / "src" / "index.html").read_text(encoding="utf-8")
for name, v in ver.items():
    html = html.replace(f"assets/{name}", f"assets/{name}?v={v}")
(OUT / "index.html").write_text(html, encoding="utf-8")
(OUT / "favicon.svg").write_text((HERE / "src" / "favicon.svg").read_text(encoding="utf-8"), encoding="utf-8")
(OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
tmpl = HERE.parent / "deploy"
for name in ("nginx.conf", "Dockerfile", "docker-compose.yml", "README.md", ".gitignore"):
    if (tmpl / name).exists():
        shutil.copy(tmpl / name, OUT / name)
print(f"saved {OUT} | 영수증 {len(receipts)} · 품목줄 {len(items)} · 상품 {len(products)} · data.js {len(payload) / 1024:.0f}KB")
