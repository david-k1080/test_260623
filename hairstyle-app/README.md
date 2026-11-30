# 나에게 맞는 헤어

얼굴형·모질·취향으로 헤어스타일을 추천하는 웹앱.

## 실행
- **기본 기능**(추천, 도형 미리보기): `index.html`을 브라우저로 열기만 하면 돼요.
- **실사 합성**(Gemini 이미지 편집): 로컬 서버가 필요해요.
  1. [Google AI Studio](https://aistudio.google.com/)에서 API 키를 발급받아요.
  2. `hairstyle-app/.env` 파일에 `GEMINI_API_KEY=발급키` 를 저장해요. (git에는 올라가지 않아요)
  3. `node server.js` 실행 후 http://localhost:8787 접속.
  4. 사진으로 재보기 → 추천 결과 → "내 사진에 입혀보기" → "실사로 만들기".

모델은 `GEMINI_MODEL` 환경변수로 바꿀 수 있어요(기본 `gemini-2.5-flash-image`).

## 개인정보
실사 합성을 누르면 사진이 서버를 거쳐 Google 이미지 생성 API로 전송돼요. 앱은 사진을 저장하지 않아요. 도형 미리보기와 추천은 사진을 전송하지 않아요.
