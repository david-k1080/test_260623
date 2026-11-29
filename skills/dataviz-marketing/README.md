# dataviz-marketing

마케팅 제안서용 차트 스킬셋. 같은 샘플 데이터로 **HTML 장표 · PPT · 엑셀** 세 타깃을 동시에 만든다.

```
SKILL.md                       스킬 진입점 (절차, 형태 매핑, 검증 상태)
references/
  polish-checklist.md          시각적 완성도 디테일 규칙 (이 스킬의 차별화 핵심)
  cookbook.md                  목적 × 타깃 매트릭스, 한계와 우회
  external-libs.md             Chart.js/ECharts 등 비교 + 초기 조사 코드 정정 (미실행)
code/
  tokens.py                    색·폰트·squarify (HTML CSS 변수와 동일 값)
  data/                        sample.json, korea_provinces.json
  html/                        vizkit.js, showcase.template.html, build_html.py, shoot.js
  pptx/build_pptx.py
  xlsx/build_xlsx.py
showcase/                      산출물 + previews/ (렌더 확인용 PNG)
```

## 빌드

```bash
python3 code/html/build_html.py   # → showcase/showcase.html  (단독 실행, 오프라인 가능)
python3 code/pptx/build_pptx.py   # → showcase/showcase.pptx  (python-pptx)
python3 code/xlsx/build_xlsx.py   # → showcase/showcase.xlsx  (xlsxwriter)
node code/html/shoot.js showcase/showcase.html showcase/previews light   # 슬라이드별 스크린샷 (playwright)
```

## 로드맵 (다음 티키타카 후보)

1. 차트 유형 추가: 퍼널, 덤벨(전→후), 버블/산점도, 100% 누적 막대, 워터폴(예산 증감), 간트(캠페인 일정)
2. 데이터 어댑터: 엑셀/CSV 입력 → 차트 형태 자동 추천 → 세 타깃 동시 출력
3. 브랜드 테마: 이노레드 팔레트를 `tokens.py` + CSS 변수에 주입하고 `validate_palette.js`로 순서 재검증
4. PPT 정밀화: 실제 PowerPoint 렌더 확인, 도형 차트의 데이터 연동(그룹·명명 규칙 유지)
5. 자동 검증: 라벨 겹침·잘림 감지, 호버/키보드 E2E 테스트, 접근성 스캔
6. 폰트 임베드 / 대체 폰트 줄바꿈 점검
