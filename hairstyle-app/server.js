// 로컬 테스트용 서버: 정적 파일 + Gemini 이미지 편집 프록시 (의존성 없음, Node 18+)
// 실행: GEMINI_API_KEY=... node server.js   (또는 .env 파일에 GEMINI_API_KEY=... 저장)
const http = require('http'), fs = require('fs'), path = require('path');

// .env 읽기 (있으면)
try {
  for (const line of fs.readFileSync(path.join(__dirname, '.env'), 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
} catch {}

const PORT = +process.env.PORT || 8787;
const KEY = process.env.GEMINI_API_KEY || '';
const MODEL = process.env.GEMINI_MODEL || 'gemini-2.5-flash-image';
const BASE = process.env.GEMINI_BASE || 'https://generativelanguage.googleapis.com';
const MAX_BODY = 24 * 1024 * 1024; // 사진 최대 5장 (각 1024px JPEG)
const MIME = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'};

const send = (res, code, obj) => { res.writeHead(code, {'Content-Type':'application/json; charset=utf-8'}); res.end(JSON.stringify(obj)); };

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', c => { size += c.length; if (size > MAX_BODY) { reject(new Error('too_large')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

async function tryon(req, res) {
  if (!KEY) return send(res, 503, {error: 'GEMINI_API_KEY가 설정되지 않았어요.'});
  let b;
  try { b = JSON.parse(await readBody(req)); } catch (e) { return send(res, e.message === 'too_large' ? 413 : 400, {error: '요청이 올바르지 않아요.'}); }
  const {image, mime, style, order, color, length, bangs, ref, refMime} = b || {};
  const okImg = (d, m) => typeof d === 'string' && /^[A-Za-z0-9+/=]+$/.test(d) && /^image\/(jpeg|png|webp)$/.test(m || '');
  if (!okImg(image, mime)) return send(res, 400, {error: '이미지 형식이 올바르지 않아요.'});
  const hasRef = ref != null;
  if (hasRef && !okImg(ref, refMime)) return send(res, 400, {error: '참고 사진 형식이 올바르지 않아요.'});
  const clip = (s, n) => String(s || '').slice(0, n);
  const keep = `Keep the person's face, identity, skin tone, expression, clothing, pose, background and lighting in image 1 exactly the same. Photorealistic result, natural hair texture and hairline, no text or watermark.`;
  const prompt = hasRef
    ? `Image 1 is the person to edit. Image 2 is a hairstyle reference photo of a different person. ` +
      `Edit image 1: give the person in image 1 the same hairstyle as in image 2 (cut, length, bangs, parting, layers, texture, volume and hair color). ` +
      `Hint about the intended style: "${clip(style, 40)}". Do NOT copy the face, identity, skin, clothing or background of image 2. ${keep}`
    : `Edit this photo of a person: change ONLY the hairstyle. New hairstyle: "${clip(style, 40)}" (${clip(length, 20)} length, ${clip(bangs, 30)}). ` +
      `Stylist description (Korean): ${clip(order, 200)} Hair color: ${clip(color, 30)}. ${keep}`;
  const reqParts = [{text: prompt}, {inline_data: {mime_type: mime, data: image}}];
  if (hasRef) reqParts.push({inline_data: {mime_type: refMime, data: ref}});
  try {
    const r = await fetch(`${BASE}/v1beta/models/${encodeURIComponent(MODEL)}:generateContent`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'x-goog-api-key': KEY},
      body: JSON.stringify({contents: [{parts: reqParts}]})
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) return send(res, 502, {error: `이미지 생성 서비스 오류(${r.status})`, detail: clip(j?.error?.message, 200)});
    const parts = j?.candidates?.[0]?.content?.parts || [];
    const out = parts.map(p => p.inlineData || p.inline_data).find(Boolean);
    if (!out?.data) return send(res, 502, {error: '이미지를 만들지 못했어요. 다른 사진이나 스타일로 다시 시도해 주세요.'});
    send(res, 200, {mime: out.mimeType || out.mime_type || 'image/png', image: out.data});
  } catch (e) { console.error('tryon error:', e.message, e.cause?.code || ''); send(res, 502, {error: '이미지 생성 서비스에 연결하지 못했어요.'}); }
}


// ---- 전문가 컨설팅 (Anthropic) ----
let consultMod = null;
function consultReady() {
  if (!process.env.ANTHROPIC_API_KEY) return false;
  try { consultMod = consultMod || require('./consult'); require.resolve('@anthropic-ai/sdk'); require.resolve('zod'); return true; } catch { return false; }
}
async function consultRoute(req, res) {
  if (!consultReady()) return send(res, 503, {error: 'ANTHROPIC_API_KEY가 없거나 npm install이 필요해요.'});
  let b;
  try { b = JSON.parse(await readBody(req)); } catch (e) { return send(res, e.message === 'too_large' ? 413 : 400, {error: '요청이 올바르지 않아요.'}); }
  const r = await consultMod.consult(b);
  send(res, r.status, r.json);
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  if (url.pathname === '/api/status' && req.method === 'GET') return send(res, 200, {tryon: !!KEY, consult: consultReady()});
  if (url.pathname === '/api/consult' && req.method === 'POST') return consultRoute(req, res);
  if (url.pathname === '/api/tryon' && req.method === 'POST') return tryon(req, res);
  if (req.method !== 'GET') return send(res, 405, {error: 'method_not_allowed'});
  let p; try { p = decodeURIComponent(url.pathname); } catch { return send(res, 400, {error: 'bad_request'}); }
  if (p === '/') p = '/index.html';
  const rel = path.normalize(p).replace(/^[\\/]+/, '');
  const ok = ['index.html', 'manifest.webmanifest', 'icon.svg', 'sw.js'].includes(rel) || /^photos[\\/][A-Za-z0-9_.-]+$/.test(rel);
  if (!ok) return send(res, 404, {error: 'not_found'});
  const file = path.join(__dirname, rel);
  fs.readFile(file, (err, data) => {
    if (err) return send(res, 404, {error: 'not_found'});
    res.writeHead(200, {'Content-Type': MIME[path.extname(file)] || 'application/octet-stream'}); res.end(data);
  });
}).listen(PORT, '127.0.0.1', () => console.log(`http://localhost:${PORT}  (실사 합성: ${KEY ? '켜짐' : 'GEMINI_API_KEY 없음 → 꺼짐'}, 모델 ${MODEL})`));
