#!/usr/bin/env python3
"""이마트 영수증 텍스트(OCR 포함) 파서 v2 + 자동 검증.

사용법:  python3 -I parse_receipts.py <입력 .txt 파일 또는 폴더> <출력 폴더> [corrections.json]
보정 파일: 자동 검증에 실패한 영수증을 원본 이미지와 대조해 사람이 확인한 내용. 형식은 apply_corrections 참고.
입력 txt 한 파일에 영수증이 여러 장 있어도 되고, "구 매 날짜 시각 POS:xxxx-xxxx" 헤더로 분리한다.
출력: receipts.csv, items.csv, unparsed_lines.csv, validation.txt

지원 양식
  A: 상품명 줄 다음 줄에 `바코드 단가 수량 금액`  (앱 영수증, 2026 일부)
  B: `상품명 단가 수량 금액` 줄 다음 줄에 바코드      (스캔본 다수)
  공통: 품목 아래 할인 줄(음수), 반품 줄(수량 -1), 공병, 쿠폰, 복수 결제수단, 면세 표시(*)
개인정보: 카드번호, 차량번호, 캐셔 정보는 어떤 출력에도 저장하지 않는다.
"""
import csv
import itertools
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

N = r"\d[\d,\.]*"
J = r"[\s_«»=~—–:;'`^|·•‘’“”]"   # OCR이 열 사이에 끼워 넣는 잡문자
# OCR이 POS를 『05, ㅁ05 등으로, 18:41을 1841로 읽기도 하므로 "줄 끝의 기계번호-거래번호"를 기준으로 인식
RE_HEAD = re.compile(r"^.{0,6}?(\d{4}-\d{2}-\d{2})\s+(\d{2}):?(\d{2})\b.*?(\d{4})\s*-\s*(\d{4})\s*$")
RE_BARCODE = re.compile(r"^\s*(\d{10,14})\s*$")
RE_A_PRICE = re.compile(rf"^\s*(\d{{10,14}}){J}+({N}){J}+(-?\d{{1,3}}){J}+-?({N})\s*$")
RE_A_NAME = re.compile(r"^\s*(\d{2})(?:\s*([*△▲])\s*|\s+)(\S.*?)\s*$")
RE_B_ITEM = re.compile(rf"^\s*([*△▲]*)\s*(\S.*?)(?:{J}+|(?<=[(\[]))({N}){J}+(-?\d{{1,3}}){J}+-?({N})\s*$")
RE_NEG = re.compile(rf"^\s*(\S.*?)\s*(?::\s*\d+)?\s+[-−–~]\s?({N})\s*$")    # OCR 이 '-' 를 '~' 로 읽기도 함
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
    return re.sub(r"[^\w가-힣)\]*%]+$", "", s)       # 줄 끝에 붙은 스캔 잡티 기호(! ? : ~ 등)는 버린다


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
    cl = [clean(x) for x in lines]
    for i, raw in enumerate(lines):
        s = cl[i]
        if is_noise(s):
            continue
        flat = re.sub(r"\s+", "", s)

        if zone == "items":
            if (re.search(r"물\s*품", s) and RE_TAIL_NUM.search(s) and not RE_B_ITEM.match(s)) or RE_DECL.search(s) \
                    or (items and RE_TAIL_NUM.search(s) and not RE_B_ITEM.match(s)
                        and re.match(r"^\s*(\(\*\)\s*)?(면\s*세|과\s*세)", s)):    # '물품' 글자가 깨진 합계부
                zone = "summary"
            elif (items and RE_TAIL_NUM.search(s) and not RE_B_ITEM.match(s) and not RE_A_PRICE.match(s)
                  and not RE_BARCODE.match(s) and not RE_NEG.match(s) and not RE_A_NAME.match(s)
                  and any(re.match(r"^\s*[합한함]\s*계", x) or re.search(r"결\s*제\s*대\s*상", x) or re.search(r"부\s*가", x)
                          for x in [y for y in cl[i + 1:i + 8] if y.strip()][:2])):
                zone = "summary"       # 바로 뒤에 합계/결제대상/부가세 줄이 이어지는 라벨 깨진 숫자 줄
            else:
                if (mm := RE_A_PRICE.match(s)) and pending is not None:
                    pending.update(barcode=mm.group(1), unit=num(mm.group(2)), qty=int(mm.group(3)),
                                   amount=num(mm.group(4)) * (-1 if int(mm.group(3)) < 0 else 1))
                    items.append(pending); cur, pending = pending, None; r["format"] = r["format"] or "A"
                    continue
                if (mm := RE_BARCODE.match(s)) and cur is not None and not cur.get("barcode"):
                    cur["barcode"] = mm.group(1); continue
                if (mm := RE_B_ITEM.match(s)) and r["format"] == "A" and cur is not None \
                        and num(mm.group(5)) <= abs(cur["amount"]) and num(mm.group(3)) * int(mm.group(4)) != num(mm.group(5)):
                    # A 양식(이름 줄+바코드 줄)에서 이름 줄 없이 '라벨 숫자 숫자 숫자'만 있는 줄은,
                    # OCR 이 '11월 2차 -400' 같은 할인 줄을 잘못 읽은 것이다 → 직전 품목의 할인으로 본다.
                    cur["discounts"].append((mm.group(2).strip(), num(mm.group(5)))); continue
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
    for it in items:     # 반품 줄(수량<0) 아래의 할인은 할인을 되돌려받는 것이므로 부호를 뒤집어 반영한다
        if it["qty"] < 0 and it["discounts"]:
            it["discounts"] = [(l, -abs(a)) for l, a in it["discounts"]]
    r["items"] = items
    if "total" not in r and "pay_target" in r:
        r["total"] = r["pay_target"] + sum(a for _, a in r["coupons"])
        r["total_inferred"] = True
    r["coupon_total"] = sum(a for _, a in r["coupons"])
    r["receipt_id"] = f"{r['date'].replace('-', '')}-{r['pos_machine']}-{r['pos_txn']}"
    r["channel"] = "셀프(SCO)" if r.get("sco") else ("유인" if r.get("staffed") else "")
    if "total" not in r and after_vat:
        r["total"] = after_vat[0][1]
    if "vat" not in r and "total" not in r and len(r["goods"]) >= 2:
        r["total"] = r["goods"][-1][1]         # 면세 전용 영수증: 마지막 숫자 줄 = 합계
        r["goods"] = r["goods"][:-1]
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
    # 합계 라벨도 결제대상금액도 못 읽은 경우: 세금부 합 → 결제수단 합 순으로 추정(품목 합계와 대조해 검증됨)
    if "total" not in r and "vat" in r and (r["tax_free"] or r["taxable"]):
        r["total"] = r["tax_free"] + r["taxable"] + r["vat"] + r.get("deposit", 0)
        r["total_inferred"] = True
    elif "total" not in r and r["tenders"]:
        r["total"] = sum(a for _, a in r["tenders"]) + r["coupon_total"]
        r["total_inferred"] = True
    if "pay_target" not in r and "total" in r:
        r["pay_target"] = r["total"] - r["coupon_total"]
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


def repair_pay(r):
    """결제대상금액이 합계−쿠폰과 다르지만 결제수단 합계가 합계−쿠폰과 정확히 같으면 결제대상 숫자를 바로잡는다."""
    exp = r.get("total", 0) - r["coupon_total"]
    if r.get("total") is None or "pay_target" not in r or r["pay_target"] == exp or not r["tenders"]:
        return
    if sum(a for _, a in r["tenders"]) == exp:
        r["pay_target"] = exp
        r["pay_repaired"] = True


def repair(r):
    """단가×수량≠금액인 품목들: 품목마다 '금액을 단가×수량으로' 또는 '단가를 금액÷수량으로' 고치는 후보를 만들고,
    합계가 정확히 맞아떨어지는 조합이 하나뿐일 때만 채택한다(최대 4개 품목)."""
    repair_tax(r)
    repair_pay(r)
    total, dep = r.get("total"), r.get("deposit", 0)
    if total is None:
        return
    bad = [i for i in r["items"] if i["qty"] != 0 and i["unit"] * i["qty"] != i["amount"]]
    if not bad or len(bad) > 4:
        return
    opts = []
    for i in bad:
        c = [(i["unit"], i["unit"] * i["qty"])]
        if i["amount"] % i["qty"] == 0:
            c.append((i["amount"] // i["qty"], i["amount"]))
        opts.append(c)
    base = sum(i["amount"] for i in r["items"]) - sum(i["amount"] for i in bad) - sum(a for i in r["items"] for _, a in i["discounts"])
    hits = [combo for combo in itertools.product(*opts) if base + sum(a for _, a in combo) in (total, total - dep)]
    if len(hits) == 1:
        for i, (u, a) in zip(bad, hits[0]):
            i["unit"], i["amount"], i["repaired"] = u, a, True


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
    if r.get("pay_repaired"):
        soft.append("결제대상 숫자 보정(결제수단 합계와 일치)")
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


def apply_corrections(r, c):
    """사람이 원본 이미지와 대조해 확인한 보정을 적용한다. 위치(pos)는 파서가 읽은 품목 목록의 1부터 시작하는 순번.
    c = {"n_items": 읽은 품목 수(안전 확인용), "note": "...",
         "items": {"3": {"unit": 4900, "amount": 4900, "name": "...", "barcode": "..."}},
         "discounts": {"3": [["라벨", 1000]]}, "remove": [5], "add": [{"after": 4, "name": "...", "barcode": "...",
         "unit": 1, "qty": 1, "amount": 1, "tax_free": false, "discounts": []}],
         "set": {"total": 0, "vat": 0, "tax_free": 0, "taxable": 0, "deposit": 0, "pay_target": 0, "coupons": [["라벨", 500]]}}"""
    if c.get("n_items") is not None and c["n_items"] != len(r["items"]):
        r["correction_skipped"] = f"품목 수 불일치({len(r['items'])}≠{c['n_items']})"
        return
    items = r["items"]
    for pos, ch in c.get("items", {}).items():
        items[int(pos) - 1].update(ch)
    for pos, d in c.get("discounts", {}).items():
        items[int(pos) - 1]["discounts"] = [(l, a) for l, a in d]
    rm = {int(x) - 1 for x in c.get("remove", [])}
    adds = c.get("add", [])
    new = []
    for a in adds:
        if a["after"] == 0:
            new.append(dict(seq=0, tax_free=a.get("tax_free", False), name=a["name"], barcode=a.get("barcode", ""),
                            unit=a["unit"], qty=a.get("qty", 1), amount=a["amount"],
                            discounts=[(l, v) for l, v in a.get("discounts", [])]))
    for idx, it in enumerate(items):
        if idx not in rm:
            new.append(it)
        for a in adds:
            if a["after"] == idx + 1:
                new.append(dict(seq=0, tax_free=a.get("tax_free", False), name=a["name"], barcode=a.get("barcode", ""),
                                unit=a["unit"], qty=a.get("qty", 1), amount=a["amount"],
                                discounts=[(l, v) for l, v in a.get("discounts", [])]))
    for n_, it in enumerate(new, 1):
        it["seq"] = n_
    r["items"] = new
    for k, v in c.get("set", {}).items():
        r[k] = [(l, a) for l, a in v] if k == "coupons" else v
    r["coupon_total"] = sum(a for _, a in r["coupons"])
    r["total_inferred"] = False
    r["corrected"], r["correction_note"] = True, c.get("note", "")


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


def main(src, out, corrections=None):
    corr = json.load(open(corrections, encoding="utf-8")) if corrections else {}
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
            if r["receipt_id"] in corr:
                apply_corrections(r, corr[r["receipt_id"]])
            repair(r)
            r["hard"], r["soft"], r["gross"], r["disc"] = validate(r)
            if r.get("corrected"):
                r["soft"].append("수동 보정(원본 이미지 대조): " + r.get("correction_note", ""))
            if r.get("correction_skipped"):
                r["soft"].append("보정 미적용: " + r["correction_skipped"])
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
            "dup_count": r["dup_count"], "dup_conflict": int(r["dup_conflict"]), "corrected": int(bool(r.get("corrected"))),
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
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
