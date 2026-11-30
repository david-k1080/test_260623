// 스타일별 예시 사진 생성 (Gemini 이미지 생성). 결과: photos/<id>.<확장자> + photos/index.json
// 실행: GEMINI_API_KEY=... node gen-photos.js [id ...]   (id를 주면 그 스타일만 다시 생성)
// 이미 있는 사진은 건너뛰어요. 비용이 드니 먼저 한두 개로 품질을 확인해 보세요: node gen-photos.js f1 m1
const fs = require('fs'), path = require('path'), vm = require('vm');

try {
  for (const line of fs.readFileSync(path.join(__dirname, '.env'), 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
} catch {}
const KEY = process.env.GEMINI_API_KEY, MODEL = process.env.GEMINI_MODEL || 'gemini-2.5-flash-image';
const BASE = process.env.GEMINI_BASE || 'https://generativelanguage.googleapis.com';
if (!KEY) { console.error('GEMINI_API_KEY가 필요해요 (.env 또는 환경변수).'); process.exit(1); }

// index.html에서 STYLES 배열만 꺼내 씀 (데이터 중복 방지)
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const m = html.match(/const STYLES = (\[[\s\S]*?\n\]);/);
if (!m) { console.error('index.html에서 STYLES를 찾지 못했어요.'); process.exit(1); }
const STYLES = vm.runInNewContext(`const T=['thin','normal','thick'];(${m[1]})`);

const dir = path.join(__dirname, 'photos'); fs.mkdirSync(dir, {recursive: true});
const idxFile = path.join(dir, 'index.json');
const index = fs.existsSync(idxFile) ? JSON.parse(fs.readFileSync(idxFile, 'utf8')) : {};
const only = process.argv.slice(2);
const who = {f: 'a young Korean woman', m: 'a young Korean man', u: 'a young Korean person'};
const len = {short: 'short', medium: 'medium-length', long: 'long'};
const bangs = {none: 'no bangs', side: 'side-swept bangs', full: 'full bangs', see: 'sheer see-through bangs'};
const ext = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp'};

(async () => {
  for (const st of STYLES) {
    if (only.length ? !only.includes(st.id) : index[st.id]) continue;
    const prompt = `Photorealistic studio portrait of ${who[st.g]}, head and shoulders, slightly angled front view, neutral light-grey background, soft natural lighting. ` +
      `The hairstyle is the focus: "${st.name}", ${len[st.len]} hair, ${bangs[st.bangs]}. Salon description: ${st.order} ` +
      `Natural hair color, realistic texture, calm expression, plain clothing. No text, no watermark, no logo.`;
    process.stdout.write(`${st.id} ${st.name} … `);
    try {
      const r = await fetch(`${BASE}/v1beta/models/${encodeURIComponent(MODEL)}:generateContent`, {
        method: 'POST', headers: {'Content-Type': 'application/json', 'x-goog-api-key': KEY},
        body: JSON.stringify({contents: [{parts: [{text: prompt}]}]})
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(`HTTP ${r.status} ${j?.error?.message || ''}`.trim());
      const out = (j?.candidates?.[0]?.content?.parts || []).map(p => p.inlineData || p.inline_data).find(Boolean);
      if (!out?.data) throw new Error('이미지 없음');
      const e = ext[out.mimeType || out.mime_type] || 'png', name = `${st.id}.${e}`;
      fs.writeFileSync(path.join(dir, name), Buffer.from(out.data, 'base64'));
      index[st.id] = name; fs.writeFileSync(idxFile, JSON.stringify(index, null, 2));
      console.log('저장', name);
    } catch (e) { console.log('실패:', e.message); }
  }
  console.log('끝. 사진은 photos/ 에 있어요.');
})();
