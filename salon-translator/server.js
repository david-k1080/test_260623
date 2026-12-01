// 미용실 번역기 서버: 정적 파일 + (선택) Claude 기반 자유 문장 번역
// 실행: ANTHROPIC_API_KEY=... node server.js   (또는 .env 파일에 저장). 키가 없어도 규칙 기반 번역은 index.html만으로 동작해요.
const http = require('http'), fs = require('fs'), path = require('path');

try {
  for (const line of fs.readFileSync(path.join(__dirname, '.env'), 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
} catch {}

const PORT = +process.env.PORT || 8790;
const MODEL = process.env.TRANSLATE_MODEL || 'claude-sonnet-5-5';
const MAX_BODY = 8 * 1024 * 1024; // 사진 최대 5장(각 640px JPEG)
const send = (res, code, obj) => { res.writeHead(code, {'Content-Type': 'application/json; charset=utf-8'}); res.end(JSON.stringify(obj)); };

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', c => { size += c.length; if (size > MAX_BODY) { reject(new Error('too_large')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

let mod = null;
function ready() {
  if (!process.env.ANTHROPIC_API_KEY) return false;
  try { mod = mod || require('./translate'); require.resolve('@anthropic-ai/sdk'); require.resolve('zod'); return true; } catch { return false; }
}

async function translateRoute(req, res) {
  if (!ready()) return send(res, 503, {error: 'ANTHROPIC_API_KEY가 없거나 npm install이 필요해요.'});
  let b;
  try { b = JSON.parse(await readBody(req)); } catch (e) { return send(res, e.message === 'too_large' ? 413 : 400, {error: '요청이 올바르지 않아요.'}); }
  const r = await mod.translate(b, MODEL);
  send(res, r.status, r.json);
}

const MIME = {'.html': 'text/html; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml'};
http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  if (url.pathname === '/api/status' && req.method === 'GET') return send(res, 200, {translate: ready()});
  if (url.pathname === '/api/translate' && req.method === 'POST') return translateRoute(req, res);
  if (req.method !== 'GET') return send(res, 405, {error: 'method_not_allowed'});
  if (url.pathname !== '/' && url.pathname !== '/index.html') return send(res, 404, {error: 'not_found'});
  fs.readFile(path.join(__dirname, 'index.html'), (err, data) => {
    if (err) return send(res, 404, {error: 'not_found'});
    res.writeHead(200, {'Content-Type': MIME['.html']}); res.end(data);
  });
}).listen(PORT, '127.0.0.1', () => console.log(`http://localhost:${PORT}  (AI 풀이: ${ready() ? '켜짐' : 'ANTHROPIC_API_KEY 없음 → 꺼짐, 규칙 기반만 사용'}, 모델 ${MODEL})`));
