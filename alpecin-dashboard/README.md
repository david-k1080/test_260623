# 알페신 카페인 샴푸 남녀 반응 대시보드

`trend-dashboard`와 같은 구조의 정적 사이트입니다(빌드 없음, 외부 CDN 없음). 열기: `index.html`을 서버 웹 루트에 올리거나 `python3 -m http.server`로 확인합니다.

- 구분 필터(남성·여성·밈·유머 신호), 신뢰도 필터, 검색, 카드별 링크
- 근거 링크: 기사·유튜브·커뮤니티(검색에서 실제로 잡힌 URL) + 플랫폼별 직접 확인 링크
- PPT·Excel 내려받기, 링크 복사(필터 상태가 주소에 담김), 요약 복사, PDF 인쇄
- 내용 수정은 `assets/data.js` 한 파일에서 합니다(화면·PPT·Excel에 함께 반영). 화면 문구는 `ui` 항목에 있습니다.

## 게시 서버용 단일 HTML

```bash
python3 deploy/make_single.py
# dist/single/alpecin-reaction-report.html       (약 130KB, PPT/Excel 라이브러리는 cdnjs 에서 로드)
# dist/single/alpecin-reaction-report-full.html  (약 1.5MB, 라이브러리 내장)
```

## 내용상 주의
검색 결과 요약문(스니펫) 기반입니다. 후기는 개인 경험이고 수치 다수가 2차 인용이며, 효능을 보증하는 자료가 아닙니다. 링크의 본문은 열람하지 못했으니 열어서 확인하세요.
