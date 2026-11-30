# 영상 스킬 분석기 (Netlify + Gemini)
유튜브 URL → Gemini가 영상을 직접 분석 → 스킬 반영안 출력.

## 배포
1. Netlify에서 이 저장소로 새 사이트 생성 (https://app.netlify.com/start)
2. Base directory: `video-analyzer`, Branch: `ccr-1416568a-71m3je`
3. Site configuration → Environment variables:
   - `GEMINI_API_KEY`: https://aistudio.google.com/apikey 에서 발급
   - `APP_PASSWORD`: 임의의 비밀번호 (공개 URL이므로 필수. 없으면 서비스가 동작하지 않음)
   - `GEMINI_MODEL`: (선택) 기본 gemini-2.5-flash
4. 배포 후 사이트 접속 → URL·비밀번호 입력 → 분석 시작

## 주의
- 공개 영상만 가능. 비공개/연령제한 영상은 실패할 수 있음.
- Gemini API 사용량은 본인 키로 과금되므로 비밀번호를 공유하지 마세요.
