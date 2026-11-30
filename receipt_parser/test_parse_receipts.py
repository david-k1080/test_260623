"""파서 회귀 테스트. 실제 영수증이 아니라 OCR 에서 실제로 나타난 오류 유형을 흉내 낸 가상 영수증을 쓴다.

실행: PYTHONPATH=. python3 -m unittest test_parse_receipts -v   (이 폴더에서)
"""
import unittest

import parse_receipts as pr


def run(text):
    lines, m = next(pr.split_receipts(text))
    r = pr.parse_one(lines, m, "테스트점", "t")
    pr.repair(r)
    hard, soft, gross, disc = pr.validate(r)
    return r, hard


class ParserRegression(unittest.TestCase):
    def test_tilde_minus_curly_quote_and_trailing_noise(self):
        # 할인 줄의 '-' 가 '~' 로, 금액 앞에 곡선 따옴표, 줄 끝에 '!' 가 붙는 경우
        r, hard = run("""[구 매]2024-01-01 10:00    POS:1001-0001
상품명 단가 수량 금액
테스트과자A 3,000 1 3,000
8801000000001
행사 ~500
테스트과자B ‘2,000 1 2,000!
8801000000002
총 품목 수량 2
과세 물품 4,091
부 가 세 409
합 계 4,500
결제대상금액 4,500
카드결제(IC) 일시불 / 4,500
""")
        self.assertEqual(hard, [])
        self.assertEqual(len(r["items"]), 2)
        self.assertEqual(r["items"][0]["discounts"], [("행사", 500)])

    def test_return_line_discount_is_reversed(self):
        # 반품 줄 아래의 할인은 할인을 되돌려받는 것(부호 반대)
        r, hard = run("""[구 매]2024-01-02 10:00    POS:7601-0002
상품명 단가 수량 금액
01 테스트상품
8801000000003 10,000 1 10,000
   행사 -2,000
02 테스트상품
8801000000003 10,000 -1 -10,000
   행사 -2,000
03 다른상품
8801000000004 5,000 1 5,000
과세 물품 4,546
부가세 454
합계 5,000
결제대상금액 5,000
카드결제 일시불 / 5,000
""")
        self.assertEqual(hard, [])
        self.assertEqual(r["items"][1]["discounts"], [("행사", -2000)])

    def test_garbled_discount_line_in_two_line_layout_and_broken_tax_block(self):
        # A 양식에서 '11월 2차 -400' 이 '119 2 400' 으로, '02*생선' 별표 뒤 공백 없음,
        # 면세/과세 라벨 깨짐, 합계부 사이 빈 줄
        r, hard = run("""[구 매]2024-01-03 10:00    POS:7602-0003
상품명 단가 수량 금액
01 맥주A
8801000000005 3,000 1 3,000
주류_대중주 119 2 400
02*생선
2500000000005 8,000 1 8,000
MAA BS 8,000
과세 BS 2,364

부 가 세 236
합 계 10,600
결제대상금액 10,600
카드결제 일시불 / 10,600
""")
        self.assertEqual(hard, [])
        self.assertEqual(len(r["items"]), 2)
        self.assertEqual(r["items"][0]["discounts"], [("주류_대중주", 400)])
        self.assertTrue(r["items"][1]["tax_free"])

    def test_tax_free_only_receipt_with_garbled_labels(self):
        r, hard = run("""[구 매]2024-01-04 10:00    POS:7603-0004
상품명 단가 수량 금액
01* 채소
2500000000006 5,000 1 5,000
MAA BS 5,000
a Al 5,000
결제대상금액 5,000
카드결제 일시불 / 5,000
""")
        self.assertEqual(hard, [])
        self.assertEqual(r["tax_free"], 5000)

    def test_multiple_ocr_digit_errors_repaired_only_when_total_ties(self):
        r, hard = run("""[구 매]2024-01-05 10:00    POS:1001-0005
상품명 단가 수량 금액
테스트A 2,470 1 270
8801000000007
테스트B 4,380 1 43,380
8801000000008
테스트C 1,000 1 1,000
8801000000009
총 품목 수량 3
과세 물품 7,136
부 가 세 714
합 계 7,850
결제대상금액 7,850
카드결제 일시불 / 7,850
""")
        self.assertEqual(hard, [])
        self.assertEqual([i["amount"] for i in r["items"]], [2470, 4380, 1000])

    def test_price_glued_to_open_parenthesis(self):
        r, hard = run("""[구 매]2024-01-06 10:00    POS:7501-0006
상품명 단가 수량 금액
테스트밥(3,980 1 3,980
8801000000010
과세 물품 3,618
부 가 세 362
합 계 3,980
결제대상금액 3,980
카드결제 일시불 / 3,980
""")
        self.assertEqual(hard, [])
        self.assertEqual(len(r["items"]), 1)

    def test_wrong_numbers_are_not_silently_accepted(self):
        # 합계가 맞지 않는데 보정할 수 있는 조합도 없으면 실패로 남아야 한다
        r, hard = run("""[구 매]2024-01-07 10:00    POS:1001-0007
상품명 단가 수량 금액
테스트A 3,000 1 3,000
8801000000011
과세 물품 4,545
부 가 세 455
합 계 5,000
결제대상금액 5,000
카드결제 일시불 / 5,000
""")
        self.assertTrue(hard)


if __name__ == "__main__":
    unittest.main()
