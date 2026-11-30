# Pantone SS27 (Spring/Summer 2027) 색상 — 검색 기반 확보와 검증 상태

데이터: `code/data/ss27_palette.json` · 확인일 2026-11-29 · 보고서: **Pantone Fashion Color Trend Report, New York Fashion Week SS27 (2026-09-10 발표)** — 대표 10색 + 시즌리스 5색.

## 확보 방법과 한계 (먼저 읽을 것)

- 이 세션의 네트워크 허용 목록 때문에 pantone.com, fashionunited.com, w3schools.com **페이지에 직접 접속하지 못했다.** 모든 정보는 **웹 검색 결과 요약**에서 얻었다 (요약은 원문과 다를 수 있다).
- Pantone은 **공식 hex를 공개하지 않는다.** 웹의 색은 컴퓨터 시뮬레이션이다. 아래 hex는 서드파티 표를 검색으로 확인한 **근사치**다.
- 그래서 확인 수준을 둘로 나눴다.

| 항목 | 확인 수준 | 근거 |
|---|---|---|
| 색 **이름·코드** | ✅ 교차 확인 | 서로 다른 출처가 일치: Yahoo Shopping(WWD) 10색 코드, Substack(Fashion Theory Co) 10색 코드, DIARY directory 시즌리스 5색 코드. Pantone color-finder 페이지 존재로 7색(Daiquiri Green, Rosy Future, Langoustino, Dragon Fire, Hibiscus, Lavender Oil, Waterfall)의 이름·코드 재확인 |
| **hex** | ⚠️ 대부분 단일 출처 | W3Schools 'colors 2027' 표 (검색 요약 경유). **Waterfall만 2중 확인** (W3Schools + Hextoral TCX) |

## 대표 10색

| # | 이름 | Pantone 코드 | hex (근사) | hex 신뢰도 | 비고 |
|---|---|---|---|---|---|
| 1 | Anise Flower | 12-0717 TCX | `#F4E3B5` | 단일 출처 | 화이트 옐로 |
| 2 | Princess Blue | 19-4150 TCX | `#00539C` | 단일 출처 | 장엄한 블루 |
| 3 | Waterfall | 15-5516 TCX | `#3AB0A2` | **2중 확인** | 블루 그린. 같은 이름의 **TPG(종이) 값은 `#49B2A7`로 다름** — 라이브러리(TCX/TPG)를 구분할 것 |
| 4 | Langoustino | 16-1440 TCX | `#CA6C56` | 단일 출처 | 오션 코랄 |
| 5 | Chili Pepper | 19-1557 TCX | `#9B1B30` | 단일 출처 | 딥 레드 |
| 6 | Rosy Future | 15-1910 TCX | `#F37E9B` | 단일 출처 | 브라이트 핑크 |
| 7 | Dragon Fire | 16-1460 TCX | `#FD652D` | 단일 출처 | 비비드 오렌지 |
| 8 | Daiquiri Green | 12-0435 TCX | `#C9D77E` | 단일 출처 | 크리스프 라임 |
| 9 | Hibiscus | 18-1762 TCX | `#DE3848` | **단일 출처·낮음** | 대담한 레드 설명과는 방향 일치, 다른 출처로 확인 못 함 |
| 10 | Lavender Oil | 15-3615 TCX | `#C3A6CD` | **단일 출처·낮음** | W3Schools 목록에서 코드-이름 짝이 뒤섞여 보임 |

## 시즌리스 5색

| 이름 | 코드 | hex (근사) | 신뢰도 |
|---|---|---|---|
| Antique White | 11-0105 TCX | `#EEE5D3` | 단일 출처 |
| Tarragon | 15-0326 TCX | `#A4AE77` | 단일 출처 |
| Arrowwood | 16-0954 TCX | **미확보** | — |
| Blue Indigo | 19-3928 TCX | **미확보** | — |
| Dolphin | 16-2901 TCX | **미확보** | — |

## 출처별 불일치·유의

- Bay Area Fashionista는 대표색 3개(Princess Blue, Lavender Oil, Rosy Future)만 언급 — 전체 10색 목록과 **충돌이 아니라 부분 언급**으로 판단.
- T-Fashion의 "런웨이에서 가장 많이 보인 색(블랙·화이트·알몬드)"은 **Pantone 예측이 아니라 실제 쇼 분석**이다. 섞지 말 것.
- 검증 전 **필수**: 인쇄·브랜드 매칭 등 색 정확도가 필요하면 Pantone Connect / 공식 Color Finder / 실물 TCX 칩으로 확인. 이 스킬의 hex는 화면용 영감이다.
- 직접 확인하려면 세션의 허용 도메인에 `www.pantone.com`을 추가하면 공식 페이지로 대표 10색 코드를 재확인할 수 있다 (hex는 Pantone이 공개하지 않으므로 그래도 단일 출처 문제는 남는다).

## 스킬에서의 사용

- `ss27blue` (SS27 프린세스 블루): Princess Blue 주색 + Dragon Fire + Waterfall + Anise Flower + Lavender Oil, 페이지는 Antique White 앵커.
- `ss27citrus` (SS27 시트러스): Daiquiri Green(올리브 라임으로 lift) + Princess Blue + Dragon Fire + Waterfall + Rosy Future.
- 두 테마 모두 라이트·다크 **5슬롯 검증 통과** (`make_themes.py`가 s1을 고정하고 순서를 탐색해 통과하는 배열을 찾음). Pantone 원색을 그대로 쓰는 게 아니라 **색상(h)은 지키고 명도·채도만 조정**한 값이다 (예: Daiquiri Green `#C9D77E` → `#A1AE55`, Anise Flower `#F4E3B5` → `#C0A14A`).
- 미확보 hex(시즌리스 3색)는 테마에 쓰지 않았다.
