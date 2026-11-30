// POST /api/analyze  { url, password, focus?, currentSkill? }
// 유튜브 URL을 Gemini에 전달해 영상을 분석하고, 결과를 SSE로 그대로 스트리밍한다.
// 환경변수: GEMINI_API_KEY (필수), APP_PASSWORD (필수), GEMINI_MODEL (선택)

const YT = /^https?:\/\/(www\.|m\.)?(youtube\.com\/(watch\?v=|shorts\/|live\/)|youtu\.be\/)[\w-]{6,}/;

const json = (obj: unknown, status = 400) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json" } });

function buildPrompt(focus: string, currentSkill: string) {
  return `당신은 Claude 스킬(SKILL.md) 설계 전문가입니다. 첨부된 영상을 직접 보고 들은 내용만으로 분석하세요.

규칙:
- 영상에서 실제로 나온 내용만 쓴다. 추측·일반론으로 채우지 않는다. 확인하지 못한 부분은 "영상에서 확인 못 함"이라고 쓴다.
- 모든 핵심 항목에 [mm:ss] 타임스탬프를 붙인다.
- "영상이 말한 것"과 "내 해석"을 구분한다.
- 영상에 나온 프롬프트·명령어·파일 구조·수치는 요약하지 말고 원문 그대로 옮긴다.
- 영상에 접근하지 못했으면 분석하지 말고 접근 못 했다고만 답한다.

분석 초점: ${focus || "Claude 스킬(SKILL.md) 설계에 도움이 되는 부분"}

출력 형식(마크다운):
# 영상 제목 / 채널 / 길이
## 한 줄 요지
## 구간별 핵심 내용 (타임스탬프)
## 스킬 설계에 도움이 되는 부분
(description·트리거 작성, SKILL.md 구조, 점진적 공개(references/scripts), 워크플로, 메모리·피드백 구조, 흔한 실수 등 항목별로)
## 영상 속 프롬프트·예시 원문
## 스킬 반영안
| # | 우선순위 | 반영 위치 | 제안 | 근거(mm:ss) | 위험 |
${currentSkill ? "\n아래 현재 SKILL.md와 비교해 중복은 제외하고, 항목마다 현재 문구→제안 문구(before/after)를 쓴다.\n\n<현재 SKILL.md>\n" + currentSkill + "\n</현재 SKILL.md>\n" : ""}
## 영상에서 확인 못 한 것`;
}

export default async (req: Request) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  const key = Netlify.env.get("GEMINI_API_KEY");
  const pw = Netlify.env.get("APP_PASSWORD");
  if (!key || !pw) return json({ error: "서버에 GEMINI_API_KEY / APP_PASSWORD 환경변수가 설정되지 않았습니다." }, 500);

  let b: any;
  try { b = await req.json(); } catch { return json({ error: "잘못된 요청" }); }
  if (b.password !== pw) return json({ error: "비밀번호가 올바르지 않습니다." }, 401);
  const url = String(b.url || "").trim();
  if (!YT.test(url)) return json({ error: "유튜브 영상 URL이 아닙니다." });
  const focus = String(b.focus || "").slice(0, 500);
  const currentSkill = String(b.currentSkill || "").slice(0, 20000);

  const model = Netlify.env.get("GEMINI_MODEL") || "gemini-2.5-flash";
  const upstream = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${model}:streamGenerateContent?alt=sse`,
    {
      method: "POST",
      headers: { "content-type": "application/json", "x-goog-api-key": key },
      body: JSON.stringify({
        contents: [{ parts: [{ fileData: { fileUri: url } }, { text: buildPrompt(focus, currentSkill) }] }],
        generationConfig: { temperature: 0.3 },
      }),
    },
  );
  if (!upstream.ok || !upstream.body) {
    const t = await upstream.text();
    return json({ error: `Gemini 오류 ${upstream.status}`, detail: t.slice(0, 1500) }, 502);
  }
  return new Response(upstream.body, {
    headers: { "content-type": "text/event-stream", "cache-control": "no-store" },
  });
};

export const config = { path: "/api/analyze" };
