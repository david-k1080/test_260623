# 세대별 밈 트렌드 (숏츠형 대시보드)

2026-12-07 기준 세대별(알파·Z·밀레니얼·X/시니어) 밈 트렌드를 숏츠처럼 한 컷씩 넘겨 보는 정적 사이트. 빌드 도구 없음, PPT·Excel은 브라우저에서 생성.

- 컷 넘기기: 탭·스와이프·방향키, Space = 자동 재생, 오른쪽 레일 = 출처/링크/목차/재생/목록
- 컷마다 신뢰도(확인·2차 인용·미검증)와 근거 링크(기사·유튜브·커뮤니티), 직접 검색 링크
- 공유: `#k=<컷id>&c=<신뢰도>&q=<검색어>` 형태로 현재 컷이 주소에 담김
- 목록으로 읽기(인쇄·PDF 가능), PPT·Excel 내려받기

## 파일
- `index.html` + `assets/` — 그대로 올리면 동작(폰트 `assets/fonts` 포함)
- `dist/single/meme-trend-report.html` — 단일 파일(PPT/Excel 라이브러리는 cdnjs), `-full.html` — 라이브러리까지 전부 인라인(약 2.3MB)
- 데이터 수정: `deploy/build_data.js`(원본은 `deploy/base_data.js`) → `node deploy/build_data.js` → `python3 deploy/make_single.py`
- 서버 게시 스크립트(`deploy/deploy.sh` 등)는 기존 trend-dashboard 와 동일하게 사용 가능(단일 파일 이름만 다름)

## 한계
검색 결과 요약문(스니펫) 기반이라 원문 미확인 항목이 많다. 줴줴이야는 나무위키·Daum 원문을 열람하지 못해 2차 출처 등급이다.
