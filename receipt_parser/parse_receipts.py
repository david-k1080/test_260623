#!/usr/bin/env python3
"""이마트 영수증 텍스트(OCR 포함) 파서 v2 + 자동 검증.

사용법:  python3 -I parse_receipts.py <입력 .txt 파일 또는 폴더> <출력 폴더>
입력 txt 한 파일에 영수증이 여러 장 있어도 되고, "구 매 날짜 시각 POS:xxxx-xxxx" 헤더로 분리한다.
출력: receipts.csv, items.csv, unparsed_lines.csv, validation.txt

지원 양식
  A: 상품명 줄 다음 줄에 `바코드 단가 수량 금액`  (앱 영수증, 2026 일부)
  B: `상품명 단가 수량 금액` 줄 다음 줄에 바코드      (스캔본 다수)
  공통: 품목 아래 할인 줄(음수), 반품 줄(수량 -1), 공병, 쿠폰, 복수 결제수단, 면세 표시(*)
개인정보: 카드번호, 차량번호, 캐셔 정보는 어떤 출력에도 저장하지 않는다.
"""
import csv
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

N = r"\d[\d,\.]*"
J = r"[\s_«»=~—–:;'`^|·•]"   # OCR이 열 사이에 끼워 넣는 잡문자
# OCR이 POS를 『05, ㅁ05 등으로, 18:41을 1841로 읽기도 하므로 "줄 끝의 기계번호-거래번호"를 기준으로 인식
RE_HEAD = re.compile(r"^.{0,6}?(\d{4}-\d{2}-\d{2})\s+(\d{2}):?(\d{2})\b.*?(\d{4})\s*-\s*(\d{4})\s*$")
RE_BARCODE = re.compile(r"^\s*(\d{10,14})\s*$")
RE_A_PRICE = re.compile(rf"^\s*(\d{{10,14}}){J}+({N}){J}+(-?\d{{1,3}}){J}+-?({N})\s*$")
RE_A_NAME = re.compile(r"^\s*(\d{2})\s*([*△▲]?)\s+(\S.*?)\s*$")
RE_B_ITEM = re.compile(rf"^\s*([*△▲]*)\s*(\S.*?){J}+({N}){J}+(-?\d{{1,3}}){J}+-?({N})\s*$")
RE_NEG = re.compile(rf"^\s*(\S.*?)\s*(?::\s*\d+)?\s+[-−–]\s?({N})\s*$")
RE_TAIL_NUM = re.compile(rf"({N})\s*$")
RE_DECL = re.compile(r"[총종]\s*품목\s*수량\s+(\d+)")
STAR = "*△▲"


def num(s):
    return int(re.sub(r"[,\.\s]", "", s))


def discount_type(label):
    if "카드" in label:
        return "카드행사"
    if "농축산물" in label or "해수부" in label:
        return "정부지원"
    if "S-POINT" in label.upper() or "SPOINT" in label.upper() or "에누리" in label:
        return "포인트·에누리연계"
    if "균일가" in label:
        return "균일가행사"
    if "쿠폰" in label or "할인권" in label:
        return "쿠폰"
    if "증정" in label or "1+1" in label or "구매시" in label:
        return "증정행사"
    if "%" in label:
        return "브랜드%행사"
    if "행사" in label:
        return "기타행사"
    return "기타할인"


def clean(line):
    s = unicodedata.normalize("NFKC", line).rstrip()
    return re.sub(r"[\s:;'`\"~_|=.,·•]+$", "", s)


def split_receipts(text):
    heads = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if "발행" in ln:
            continue
        m = RE_HEAD.match(clean(ln))
        if m:
            heads.append((i, m))
    for k, (i, m) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        yield lines[i + 1:end], m


def is_noise(s):
    t = s.strip()
    if not t or re.fullmatch(r"[-=_~.\s]+", t):
        return True
    f = re.sub(r"\s+", "", t)
    if "상품명" in f or ("수량" in f and "금액" in f and not re.search(r"\d", f)):
        return True
    return False


def parse_one(lines, m, store, source):
    r = {"date": m.group(1), "time": f"{m.group(2)}:{m.group(3)}", "pos_machine": m.group(4), "pos_txn": m.group(5),
         "store": store, "source": source, "coupons": [], "tenders": [], "goods": [],
         "format": "", "unparsed": []}
    items, cur, pending = [], None, None
    zone, seen_vat, after_vat = "items", False, []
    for raw in lines:
        s = unicodedata.normalize("NFKC", raw).rstrip()
        s = re.sub(r"[\s:;'`\"~_|=.,·•]+$", "", s)      # 줄 끝 잡문자
        if is_noise(s):
            continue
        flat = re.sub(r"\s+", "", s)

        if zone == "items":
            if (re.search(r"물\s*품", s) and RE_TAIL_NUM.search(s) and not RE_B_ITEM.match(s)) or RE_DECL.search(s):
                zone = "summary"
            else:
                if (mm := RE_A_PRICE.match(s)) and pending is not None:
                    pending.update(barcode=mm.group(1), unit=num(mm.group(2)), qty=int(mm.group(3)),
                                   amount=num(mm.group(4)) * (-1 if int(mm.group(3)) < 0 else 1))
                    items.append(pending); cur, pending = pending, None; r["format"] = r["format"] or "A"
                    continue
                if (mm := RE_BARCODE.match(s)) and cur is not None and not cur.get("barcode"):
                    cur["barcode"] = mm.group(1); continue
                if mm := RE_B_ITEM.match(s):
                    cur = {"seq": len(items) + 1, "tax_free": bool(set(mm.group(1)) & set(STAR)),
                           "name": mm.group(2).lstrip(STAR + " "), "barcode": "", "unit": num(mm.group(3)),
                           "qty": int(mm.group(4)), "amount": num(mm.group(5)) * (-1 if int(mm.group(4)) < 0 else 1),
                           "discounts": []}
                    items.append(cur); r["format"] = r["format"] or "B"
                    continue
                if (mm := RE_NEG.match(s)) and cur is not None:
                    cur["discounts"].append((mm.group(1).strip(), num(mm.group(2)))); continue
                if mm := RE_A_NAME.match(s):
                    if pending is not None:
                        r["unparsed"].append(("items", pending["name"]))
                    pending = {"seq": int(mm.group(1)), "tax_free": mm.group(2) in tuple(STAR) and mm.group(2) != "",
                               "name": mm.group(3).lstrip(STAR + " "), "barcode": "", "discounts": []}
                    continue
                r["unparsed"].append(("items", s.strip()))
                continue

        if zone == "summary":
            if mm := RE_DECL.search(s):
                r["declared_qty"] = int(mm.group(1)); continue
            if re.search(r"결\s*제\s*대\s*상|대\s*상\s*금\s*액", s) and (t := RE_TAIL_NUM.search(s)):
                r["pay_target"] = num(t.group(1)); zone = "pay"; continue
            if re.search(r"물\s*품", s) and (t := RE_TAIL_NUM.search(s)):
                r["goods"].append((s, num(t.group(1)))); continue
            if re.search(r"부\s*가", s) and (t := RE_TAIL_NUM.search(s)):
                r["vat"] = num(t.group(1)); seen_vat = True; continue
            if re.search(r"공\s*병", s) and (t := RE_TAIL_NUM.search(s)):
                r["deposit"] = num(t.group(1)); continue
            if re.match(r"^\s*[합한함]\s*계", s) and (t := RE_TAIL_NUM.search(s)):
                r["total"] = num(t.group(1)); continue
            if mm := RE_NEG.match(s):
                r["coupons"].append((mm.group(1).strip(), num(mm.group(2)))); continue
            if re.search(r"일시불|할부|개월", s):
                zone = "pay"   # 결제대상금액 줄을 못 읽은 경우
            elif (t := RE_TAIL_NUM.search(s)) and not re.search(r"수\s*량|품\s*목|쿠폰|할인", s):
                # 라벨이 깨진 숫자 줄: 부가세 앞은 면세/과세, 뒤는 합계
                (after_vat if seen_vat else r["goods"]).append((s, num(t.group(1))))
                continue
            else:
                continue

        if zone == "pay":
            if re.search(r"적립|금회", s):
                zone = "points"
            else:
                if (cm := re.match(r"^\s*(\d{4})\s+(\S+)", s)):
                    r["card_company"] = cm.group(2)
                if (pm := re.search(r"(일시불|할부\S*|\d+\s*개월)\s*/\s*(" + N + ")", s)):
                    r["tenders"].append(("카드/페이:" + pm.group(1), num(pm.group(2)))); continue
                if (tm := re.match(rf"^\s*(\S.*?)\s*:?\s+({N})\s*$", s)) and not re.search(
                        r"승인|식별|잔액|문의|받은|POS|캐셔|차량|입차|주문", s):
                    r["tenders"].append((tm.group(1).strip(" :"), num(tm.group(2))))
                continue

        # points / 주차 / 기타
        if (pm := re.search(r"금회\s*발생\s*포인트.*?(\d[\d,]*)\s*$", s)):
            r["points_earned"] = num(pm.group(1))
        elif (pm := re.search(r"누계.*?(\d[\d,]*)\s*[\(（]\s*(\d[\d,]*)\s*[\)）]", s)):
            r["points_total"], r["points_available"] = num(pm.group(1)), num(pm.group(2))
        if (vm := re.search(r"유효기간은\s*(\d)\s*년", s)):
            r["points_valid_years"] = int(vm.group(1))
        if (im := re.search(r"입차시간\s*:?\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2}:\d{2})", s)):
            r["parking_in"] = f"{im.group(1)} {im.group(2)}"
        if (sm := re.search(r"SCO\s*:?\s*(\d+)", s)):
            r["sco"] = sm.group(1)
        if re.search(r"캐\s*셔\s*:", s):
            r["staffed"] = True      # 담당자 정보는 저장하지 않음
        if re.fullmatch(r"\d{24,28}", flat):
            r["receipt_barcode"] = flat

    if pending is not None:
        r["unparsed"].append(("items", pending["name"]))
    r["items"] = items
    if "total" not in r and "pay_target" in r:
        r["total"] = r["pay_target"] + sum(a for _, a in r["coupons"])
        r["total_inferred"] = True
    r["coupon_total"] = sum(a for _, a in r["coupons"])
    r["receipt_id"] = f"{r['date'].replace('-', '')}-{r['pos_machine']}-{r['pos_txn']}"
    r["channel"] = "셀프(SCO)" if r.get("sco") else ("유인" if r.get("staffed") else "")
    if "total" not in r and after_vat:
        r["total"] = after_vat[0][1]
    # 면세/과세 라벨이 깨져도 구조로 복원
    tf = tx = None
    unl = []
    for label, v in r["goods"]:
        if "면" in label or "(*)" in label:
            tf = v
        elif "과" in label:
            tx = v
        else:
            unl.append(v)
    if unl:
        if tf is None and tx is None:
            if len(unl) >= 2:
                tf, tx = unl[0], unl[1]
            elif r.get("vat", 0) > 0:
                tx = unl[0]
            else:
                tf = unl[0]
        elif tf is None:
            tf = unl[0]
        elif tx is None:
            tx = unl[0]
    r["tax_free"], r["taxable"] = tf or 0, tx or 0
    if "total" in r and not r.get("total_inferred") and "deposit" not in r:   # 라벨이 깨진 공병 줄
        gap = r["total"] - r["tax_free"] - r["taxable"] - r.get("vat", 0)
        if gap > 0 and any(v == gap for _, v in after_vat):
            r["deposit"] = gap
    return r


def repair_tax(r):
    """면세+과세+부가세(+공병)≠합계일 때 숫자 하나가 OCR 오류인 경우: 부가세≈과세÷10 관계로 판별."""
    total = r.get("total")
    if total is None or not r.get("goods") and "vat" not in r:
        return
    tf, tx, vat, dep = r["tax_free"], r["taxable"], r.get("vat", 0), r.get("deposit", 0)
    if tf + tx + vat + dep == total:
        return
    star = sum(i["amount"] - sum(a for _, a in i["discounts"]) for i in r["items"] if i["tax_free"])
    cands = []
    v2 = total - tf - tx - dep
    if v2 >= 0 and abs(v2 - round(tx / 10)) <= 1:
        cands.append(("vat", v2))
    t2 = total - tf - vat - dep
    if t2 >= 0 and abs(vat - round(t2 / 10)) <= 1:
        cands.append(("taxable", t2))
    f2 = total - tx - vat - dep
    if f2 >= 0 and f2 == star:
        cands.append(("tax_free", f2))
    if len(cands) == 1:
        k, v = cands[0]
        r[{"vat": "vat", "taxable": "taxable", "tax_free": "tax_free"}[k]] = v
        r["tax_repaired"] = k


def repair(r):
    """단가×수량≠금액인 품목: 단가 또는 금액 중 하나를 고쳐서 합계가 정확히 맞으면 채택."""
    repair_tax(r)
    total, dep = r.get("total"), r.get("deposit", 0)
    if total is None:
        return

    def net():
        return sum(i["amount"] for i in r["items"]) - sum(a for i in r["items"] for _, a in i["discounts"])
    for i in r["items"]:
        if i["qty"] == 0 or i["unit"] * i["qty"] == i["amount"]:
            continue
        orig = (i["unit"], i["amount"])
        cands = [(i["unit"], i["unit"] * i["qty"])]
        if i["amount"] % i["qty"] == 0:
            cands.append((i["amount"] // i["qty"], i["amount"]))
        for u, a in cands:
            i["unit"], i["amount"] = u, a
            if net() in (total, total - dep):
                i["repaired"] = True
                break
        else:
            i["unit"], i["amount"] = orig


def validate(r):
    hard, soft = [], []
    items = r["items"]
    if not items:
        hard.append("품목 0개")
    gross = sum(i["amount"] for i in items)
    disc = sum(a for i in items for _, a in i["discounts"])
    for i in items:
        if i["unit"] * i["qty"] != i["amount"]:
            hard.append(f"품목{i['seq']} 단가×수량≠금액({i['name'][:8]})")
    total, dep = r.get("total"), r.get("deposit", 0)
    net = gross - disc
    if total is None:
        hard.append("합계 미인식")
    elif net != total and net + dep != total:
        hard.append(f"품목합({net:,}) ≠ 합계({total:,})")
    if total is not None and r.get("goods") is not None:
        if r["tax_free"] + r["taxable"] + r.get("vat", 0) + dep != total:
            hard.append("면세+과세+부가세(+공병) ≠ 합계")
    if "pay_target" in r and total is not None and total - r["coupon_total"] != r["pay_target"]:
        hard.append("합계−쿠폰 ≠ 결제대상금액")
    if "pay_target" not in r:
        soft.append("결제대상금액 미인식")
    elif r["tenders"] and sum(a for _, a in r["tenders"]) != r["pay_target"]:
        soft.append(f"결제수단 합({sum(a for _, a in r['tenders']):,}) ≠ 결제대상")
    if any(i.get("repaired") for i in items):
        soft.append(f"{sum(1 for i in items if i.get('repaired'))}개 품목 숫자 자동 보정(합계로 검증됨)")
    if r.get("tax_repaired"):
        soft.append(f"세금부 숫자 보정({r['tax_repaired']}; 합계·부가세 관계로 검증)")
    if r.get("total_inferred"):
        soft.append("합계 라벨 미인식→결제대상+쿠폰으로 추정")
    if "declared_qty" in r and sum(i["qty"] for i in items) != r["declared_qty"]:
        soft.append("총 품목 수량 불일치")
    b = r.get("receipt_barcode", "")
    # 스캔본 바코드는 날짜+기계번호+거래번호 앞 3자리 뒤를 0으로 채움
    if b and b[:15] != (r["date"].replace("-", "") + r["pos_machine"] + r["pos_txn"])[:15]:
        soft.append("헤더≠바코드(OCR 의심)")
    if not r.get("points_earned") and r.get("points_earned") != 0:
        soft.append("포인트 미인식")
    return hard, soft, gross, disc


def canonical_names(receipts):
    votes = defaultdict(Counter)
    for r in receipts:
        for i in r["items"]:
            if i["barcode"]:
                votes[i["barcode"]][i["name"]] += 1
    canon = {}
    for bc, c in votes.items():
        if sum(c.values()) >= 2:
            canon[bc] = max(c.items(), key=lambda kv: (kv[1], len(re.findall(r"[가-힣]", kv[0]))))[0]
    return canon


def main(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(src.glob("*.txt")) if src.is_dir() else [src]
    parsed = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        ms = re.search(r"(이마트\s*\S+점)", text)
        store = re.sub(r"\s+", " ", ms.group(1)) if ms else ""
        for lines, m in split_receipts(text):
            r = parse_one(lines, m, store, f.name)
            repair(r)
            r["hard"], r["soft"], r["gross"], r["disc"] = validate(r)
            parsed.append(r)

    # 중복(같은 영수증이 여러 번 인쇄됨) 정리: 검증 통과본 우선, 그다음 품목 많은 것
    groups = defaultdict(list)
    for r in parsed:
        groups[r["receipt_id"]].append(r)
    receipts = []
    for rid, g in groups.items():
        g.sort(key=lambda x: (len(x["hard"]), len(x["soft"]), -len(x["items"])))
        best = g[0]
        best["dup_count"] = len(g)
        best["dup_conflict"] = any(x["total"] != best.get("total") for x in g if "total" in x and "total" in best)
        receipts.append(best)
    receipts.sort(key=lambda x: (x["date"], x["time"]))
    canon = canonical_names(receipts)

    rows_r, rows_i, rows_u, report = [], [], [], []
    for r in receipts:
        coupon = r["coupon_total"]
        net_sum = r["gross"] - r["disc"]
        pk = ""
        if r.get("parking_in"):
            t1 = datetime.strptime(f"{r['date']} {r['time']}", "%Y-%m-%d %H:%M")
            t0 = datetime.strptime(r["parking_in"], "%Y-%m-%d %H:%M:%S")
            pk = round((t1 - t0).total_seconds() / 60)
            if not 0 <= pk <= 600:
                pk = ""
        status = "OK" if not r["hard"] else "CHECK"
        rows_r.append({
            "receipt_id": r["receipt_id"], "date": r["date"], "time": r["time"],
            "weekday": "월화수목금토일"[date.fromisoformat(r["date"]).weekday()], "store": r["store"],
            "format": r["format"], "channel": r["channel"], "n_items": len(r["items"]),
            "gross": r["gross"], "item_discount": r["disc"], "coupon": coupon, "pay_target": r.get("pay_target", ""),
            "discount_rate": round((r["disc"] + coupon) / r["gross"], 4) if r["gross"] > 0 else "",
            "tax_free_share": round(r["tax_free"] / r["total"], 3) if r.get("total") else "",
            "deposit": r.get("deposit", ""), "payments": "; ".join(f"{l}={a}" for l, a in r["tenders"]),
            "card_company": r.get("card_company", ""), "points_earned": r.get("points_earned", ""),
            "points_total": r.get("points_total", ""), "points_available": r.get("points_available", ""),
            "points_valid_years": r.get("points_valid_years", ""), "parking_to_pay_min": pk,
            "dup_count": r["dup_count"], "dup_conflict": int(r["dup_conflict"]),
            "valid": status, "issues": "; ".join(r["hard"]), "warnings": "; ".join(r["soft"]), "source": r["source"]})
        for i in r["items"]:
            idisc = sum(a for _, a in i["discounts"])
            net = i["amount"] - idisc
            alloc = coupon * net / net_sum if net_sum > 0 else 0
            rows_i.append({
                "receipt_id": r["receipt_id"], "date": r["date"], "seq": i["seq"],
                "name": canon.get(i["barcode"], i["name"]), "name_ocr": i["name"], "barcode": i["barcode"],
                "tax_free": int(i["tax_free"]), "unit_price": i["unit"], "qty": i["qty"], "amount": i["amount"],
                "return_line": int(i["qty"] < 0), "discount": idisc,
                "discount_label": " + ".join(l for l, _ in i["discounts"]),
                "discount_type": " + ".join(discount_type(l) for l, _ in i["discounts"]),
                "net_amount": net, "net_unit_price": round(net / i["qty"], 1) if i["qty"] else "",
                "coupon_alloc": round(alloc, 1), "net_after_coupon": round(net - alloc, 1)})
        for z, ln in r["unparsed"]:
            rows_u.append({"receipt_id": r["receipt_id"], "zone": z, "line": ln})
        report.append(f"[{status:5}] {r['receipt_id']} 품목 {len(r['items'])}개 정가 {r['gross']:,}"
                      + "".join(f"\n    ✗ {e}" for e in r["hard"]) + "".join(f"\n    ! {e}" for e in r["soft"]))

    def write(name, rows, fields=None):
        with open(out / name, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=fields or (list(rows[0]) if rows else ["empty"]))
            w.writeheader(); w.writerows(rows)
    write("receipts.csv", rows_r); write("items.csv", rows_i)
    write("unparsed_lines.csv", rows_u, ["receipt_id", "zone", "line"])
    ok = sum(1 for r in rows_r if r["valid"] == "OK")
    report.append(f"\n헤더 인식 {len(parsed)}건 → 중복 제거 후 영수증 {len(rows_r)}장 | 검증 통과 {ok}장 "
                  f"({ok / max(len(rows_r), 1):.0%}), 확인 필요 {len(rows_r) - ok}장 | 인식 못 한 줄 {len(rows_u)}")
    (out / "validation.txt").write_text("\n".join(report), encoding="utf-8")
    print(report[-1])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
