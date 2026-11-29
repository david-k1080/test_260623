#!/usr/bin/env python3
"""이마트 영수증 텍스트 파서 + 자동 검증.

사용법:  python3 -I parse_receipts.py <입력 .txt 파일 또는 폴더> <출력 폴더>
- 입력 txt 한 파일에 영수증이 여러 장 있어도 됨 ("[구 매]" 기준으로 분리)
- 출력: receipts.csv (영수증 단위), items.csv (품목 단위), validation.txt
"""
import csv
import re
import sys
from pathlib import Path

NUM = r"[\d,]+"
RE_HEAD = re.compile(r"\[구\s*매\]\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+POS:(\d+)-(\d+)")
RE_NAME = re.compile(r"^\s*(\d{2})(\*?)\s+(\S.*?)\s*$")
RE_ITEM = re.compile(rf"^\s*(\d{{8,14}})\s+({NUM})\s+(\d+)\s+({NUM})\s*$")
RE_NEG = re.compile(rf"^\s*(\S.*?)\s*(?::\s*\S+)?\s+-({NUM})\s*$")
RE_STORE = re.compile(r"^(이마트\s*\S+점|\S*마트\s*\S*점)")


def n(s):
    return int(s.replace(",", ""))


def discount_type(label):
    if "카드" in label:
        return "카드행사"
    if "농축산물" in label or "해수부" in label:
        return "정부지원"
    if "S-POINT" in label.upper():
        return "포인트연계행사"
    if "균일가" in label:
        return "균일가행사"
    if "%" in label:
        return "브랜드%행사"
    return "기타행사"


def split_receipts(text):
    heads = list(RE_HEAD.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        yield text[m.start():end], m


def parse_one(block, m, store):
    r = {"date": m.group(1), "time": m.group(2), "pos_machine": m.group(3),
         "pos_txn": m.group(4), "store": store, "coupons": []}
    items, cur, in_items = [], None, True
    for line in block.splitlines()[1:]:
        flat = re.sub(r"\s+", "", line)
        if in_items:
            if "면세물품" in flat:
                r["tax_free"] = n(re.search(NUM + r"$", flat).group()); in_items = False; continue
            mi = RE_ITEM.match(line)
            if mi and cur is not None:
                cur.update(barcode=mi.group(1), unit=n(mi.group(2)), qty=int(mi.group(3)), amount=n(mi.group(4)))
                continue
            mn = RE_NAME.match(line)
            if mn and not RE_ITEM.match(line):
                cur = {"seq": int(mn.group(1)), "tax_free": mn.group(2) == "*", "name": mn.group(3), "discounts": []}
                items.append(cur); continue
            md = RE_NEG.match(line)
            if md and cur is not None:
                cur["discounts"].append((md.group(1), n(md.group(2))))
            continue
        # 합계부 이후
        for key, label in (("taxable", "과세물품"), ("vat", "부가세"), ("total", "합계"),
                           ("pay_target", "결제대상금액")):
            if flat.startswith(label):
                r[key] = n(re.search(NUM + r"$", flat).group())
        md = RE_NEG.match(line)
        if md and "합계" not in flat:
            r["coupons"].append((md.group(1), n(md.group(2))))
        if (mc := re.match(r"^(\d{4})\s+(\S+)", line)):
            r["card_company"] = mc.group(2)
        if (mp := re.search(r"카드결제.*?/\s*(" + NUM + ")", line)):
            r["card_paid"] = n(mp.group(1))
        if "금회발생포인트" in flat:
            r["points_earned"] = n(re.search(NUM + r"$", flat).group())
        if (mt := re.search(r"누계\(가용\)포인트\s*(" + NUM + r")\(\s*(" + NUM + r")\)", line)):
            r["points_total"], r["points_available"] = n(mt.group(1)), n(mt.group(2))
        if (mi := re.search(r"입차시간\s*:\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)):
            r["parking_in"] = mi.group(1)
        if (ms := re.search(r"SCO:(\d+)", line)):
            r["sco_terminal"] = ms.group(1)
        if re.fullmatch(r"\d{26}", line.strip()):
            r["receipt_barcode"] = line.strip()
        if (mf := re.search(r"최종\s*결제금액\s*:\s*(" + NUM + ")", line)):
            r["parking_basis_amount"] = n(mf.group(1))
    r["items"] = items
    r["coupon_total"] = sum(a for _, a in r["coupons"])
    r["receipt_id"] = f"{r['date'].replace('-', '')}-{r['pos_machine']}-{r['pos_txn']}"
    return r


def validate(r):
    errs = []
    gross = sum(i["amount"] for i in r["items"])
    disc = sum(a for i in r["items"] for _, a in i["discounts"])
    for i in r["items"]:
        if i["unit"] * i["qty"] != i["amount"]:
            errs.append(f"품목 {i['seq']} 단가×수량≠금액")
    if gross - disc != r.get("total"):
        errs.append(f"품목합({gross - disc:,}) ≠ 합계({r.get('total', 0):,})")
    if r.get("tax_free", 0) + r.get("taxable", 0) + r.get("vat", 0) != r.get("total"):
        errs.append("면세+과세+부가세 ≠ 합계")
    tf = sum(i["amount"] - sum(a for _, a in i["discounts"]) for i in r["items"] if i["tax_free"])
    if tf != r.get("tax_free"):
        errs.append(f"* 품목 합({tf:,}) ≠ 면세물품({r.get('tax_free', 0):,})")
    if abs(r.get("vat", 0) - round(r.get("taxable", 0) / 10)) > 1:
        errs.append("부가세 ≠ 과세/10")
    if r.get("total", 0) - r["coupon_total"] != r.get("pay_target"):
        errs.append("합계−쿠폰 ≠ 결제대상금액")
    if r.get("card_paid") is not None and r["card_paid"] != r.get("pay_target"):
        errs.append("카드결제액 ≠ 결제대상금액")
    if r.get("points_earned") is not None and abs(r["points_earned"] - r.get("pay_target", 0) * 0.001) > 1:
        errs.append("적립포인트 ≠ 결제대상 0.1%")
    b = r.get("receipt_barcode", "")
    if b and not b.startswith(r["date"].replace("-", "") + r["pos_machine"] + r["pos_txn"]):
        errs.append("영수증 바코드 ≠ 날짜+POS")
    return errs, gross, disc


def main(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(src.glob("*.txt")) if src.is_dir() else [src]
    receipts, seen = [], set()
    for f in files:
        text = f.read_text(encoding="utf-8")
        ms = RE_STORE.search(text.replace("\r", ""))
        store = re.sub(r"\s+", " ", ms.group(1)) if ms else ""
        for block, m in split_receipts(text):
            r = parse_one(block, m, store)
            if r["receipt_id"] in seen:
                continue  # 스크린샷 겹침 등으로 인한 중복 제거
            seen.add(r["receipt_id"]); r["source_file"] = f.name; receipts.append(r)

    rows_r, rows_i, report = [], [], []
    for r in receipts:
        errs, gross, disc = validate(r)
        coupon, net_sum = r["coupon_total"], sum(
            i["amount"] - sum(a for _, a in i["discounts"]) for i in r["items"])
        parking_min = ""
        if r.get("parking_in"):
            from datetime import datetime
            t1 = datetime.strptime(f"{r['date']} {r['time']}", "%Y-%m-%d %H:%M")
            t0 = datetime.strptime(r["parking_in"], "%Y-%m-%d %H:%M:%S")
            parking_min = round((t1 - t0).total_seconds() / 60)
        rows_r.append({
            "receipt_id": r["receipt_id"], "date": r["date"], "time": r["time"],
            "weekday": "월화수목금토일"[__import__("datetime").date.fromisoformat(r["date"]).weekday()],
            "store": r["store"], "n_items": len(r["items"]), "gross": gross,
            "item_discount": disc, "coupon": coupon, "net_paid": r.get("pay_target"),
            "discount_rate": round((disc + coupon) / gross, 4) if gross else "",
            "tax_free_share": round(r.get("tax_free", 0) / r["total"], 3) if r.get("total") else "",
            "n_discounted_items": sum(1 for i in r["items"] if i["discounts"]),
            "card_company": r.get("card_company", ""), "points_earned": r.get("points_earned", ""),
            "points_total": r.get("points_total", ""), "points_available": r.get("points_available", ""),
            "parking_to_pay_min": parking_min, "sco_terminal": r.get("sco_terminal", ""),
            "valid": "OK" if not errs else "CHECK", "issues": "; ".join(errs), "source_file": r["source_file"]})
        for i in r["items"]:
            idisc = sum(a for _, a in i["discounts"])
            net = i["amount"] - idisc
            rows_i.append({
                "receipt_id": r["receipt_id"], "date": r["date"], "seq": i["seq"], "name": i["name"],
                "barcode": i["barcode"], "barcode_kind": "국내포장(88*)" if i["barcode"].startswith("88") else "점내/기타코드",
                "tax_free": int(i["tax_free"]), "unit_price": i["unit"], "qty": i["qty"], "amount": i["amount"],
                "discount": idisc, "discount_label": " + ".join(l for l, _ in i["discounts"]),
                "discount_type": " + ".join(discount_type(l) for l, _ in i["discounts"]),
                "net_amount": net, "net_unit_price": round(net / i["qty"], 1),
                "coupon_alloc": round(coupon * net / net_sum, 1) if net_sum else 0,
                "net_after_coupon": round(net - (coupon * net / net_sum if net_sum else 0), 1)})
        report.append(f"[{'OK   ' if not errs else 'CHECK'}] {r['receipt_id']} 품목 {len(r['items'])}개  "
                      f"정가 {gross:,} → 결제 {r.get('pay_target', 0):,}" + ("".join(f"\n    - {e}" for e in errs)))

    for name, rows in (("receipts.csv", rows_r), ("items.csv", rows_i)):
        with open(out / name, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    ok = sum(1 for r in rows_r if r["valid"] == "OK")
    report.append(f"\n영수증 {len(rows_r)}장 중 검증 통과 {ok}장, 확인 필요 {len(rows_r) - ok}장")
    (out / "validation.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
