#!/usr/bin/env node
/* deploy/base_data.js(2026-11-28 판) → assets/data.js(2026-12-07 판) 변환.
 * 실행: node deploy/build_data.js   (신규·수정 내용은 이 파일이 원본, assets/data.js는 생성물)
 */
const fs = require('fs'), path = require('path');
global.window = {};
require('./base_data.js');
const R = window.REPORT;
const S = (label, url, note) => ({ t: 'src', label, url, note: note || '' });
const Y = (label, url, note) => ({ t: 'yt', label, url, note: note || '' });
const C = (label, url, note) => ({ t: 'com', label, url, note: note || '' });
const D = (label, url, note) => ({ t: 'db', label, url, note: note || '' });
const T = id => R.trends.find(t => t.id === id);

/* ── meta / 헤드라인 ── */
R.meta.asOf = '2026-12-07';
R.meta.title = '세대별 밈 트렌드';
R.meta.subtitle = '한국 중심(글로벌 보조) · 알파 · Z · 밀레니얼 · X/시니어 · 2026-12-07 기준';
R.meta.method = '검색 결과 요약문(스니펫) 기반. 외부 원문 열람이 막혀 있어 수치 다수가 2차 인용이다. 항목마다 신뢰도를 표시했다. 12-07 갱신분(줴줴이야·human·편의점 속도전 등)도 같은 기준이다.';
R.headline = '밈은 세대를 건너며 의미를 갈아입는다';
R.bluf[0] = '2026년 12월, 한국 밈의 지도에는 선이 두 개 그어져 있다. 하나는 속도다. 두바이 쫀득쿠키는 2026년 1월 13일 정점 뒤 17일 만에 검색량이 반토막 났고, 편의점 유행 주기는 3~4개월로 보도됐다. 다른 하나는 사람 냄새다. 케임브리지 사전은 2026 올해의 단어로 ‘human’을 골랐고, AI slop 반감과 밈 리셋이 같은 방향을 가리킨다. 게임 인사말에서 나온 ‘줴줴이야’처럼 뜻보다 말맛으로 번지는 말이 아이들 입에서 먼저 돈다.';
R.kpis[3] = { v: 'human', l: '케임브리지 사전 2026 올해의 단어 (AI 불안에 대한 반응)', conf: 'ok', src: S('ITV News 2026-11-18', 'https://www.itv.com/news/2026-11-18/cambridge-dictionary-names-human-as-2026-word-of-the-year') };

/* ── 기존 트렌드 보강 ── */
const sg = T('slang-global');
sg.name = '2026 글로벌 올해의 단어 (mogging · maxxing · human)';
sg.conf = 'ok'; sg.status = 'peak'; sg.period = '2026-11 (Collins·Dictionary.com·Cambridge 발표)';
sg.summary = '콜린스는 mogging, Dictionary.com은 maxxing, 케임브리지는 human을 올해의 단어로 골랐다. 외모·성과를 끌어올린다는 슬랭 두 개와, AI 불안에 사람으로 응답하는 단어 하나가 한 달 안에 나란히 나온 셈이다. 한국 Z세대·알파의 사용 실태는 확인하지 못했다.';
sg.why = '자기 최적화 유머(mog·maxx)와 사람다움 회귀(human)가 같은 해에 선정됐다. 겉은 정반대처럼 보이나 둘 다 AI 이후 나를 어떻게 증명하느냐는 질문의 답이다(조사자 해석).';
sg.ev = [
  S('NBC Chicago — Collins 2026 mogging', 'https://www.nbcchicago.com/entertainment/entertainment-news/collins-dictionary-mogging-2026-word-of-the-year/4011387/'),
  S('WDBO — Cambridge ‘human’', 'https://www.wdbo.com/news/trending/cambridge-dictionary-selects-human-word-year/644YUO7IVZFNLBTFY3C4U4EPH4'),
  S('ITV News — Cambridge ‘human’', 'https://www.itv.com/news/2026-11-18/cambridge-dictionary-names-human-as-2026-word-of-the-year'),
  S('The Next Web — Cambridge ‘human’', 'https://thenextweb.com/news/cambridge-dictionary-names-human-its-word-of-the-year-as-ai-spreads')
];
const mr = T('meme-reset');
mr.summary += ' 12월 갱신: Daily Dot·Fast Company·Ypulse가 같은 흐름을 다뤘다. Gen Z가 2026년에는 밈판을 비우고 다시 시작한다는 Ypulse 보도가 출발점이다(스니펫).';
mr.ev = mr.ev.concat([
  S('Daily Dot — Great Meme Reset', 'https://dailydot.com/great-meme-reset-of-2026-tiktok'),
  S('Ypulse — Gen Z가 밈판을 비운다(2025-11-12)', 'https://www.ypulse.com/newsfeed/2025/11/12/gen-z-is-planning-to-wipe-the-meme-slate-clean-in-2026/'),
  S('Fast Company — TikTok meme reset', 'https://www.fastcompany.com/91442520/tiktok-meme-depression-reset'),
  S('InsideHook — 좋은 밈은 다 어디 갔나', 'https://www.insidehook.com/internet/have-all-good-memes-gone/amp')
].filter(e => !mr.ev.some(x => x.url === e.url)));
const n16 = T('new2016');
n16.ev = n16.ev.concat([
  S('Creative Bloq — 인터넷의 최근 향수 여행', 'https://www.creativebloq.com/creative-inspiration/what-the-internets-recent-nostalgia-trip-can-teach-creatives'),
  S('Ypulse — Gen Z가 밀레니얼 cringe를 끌어안는다(2026-01-05)', 'https://www.ypulse.com/newsfeed/2026/01/05/gen-z-spent-years-mocking-millennial-cringe-now-theyre-fully-embracing-it/')
].filter(e => !n16.ev.some(x => x.url === e.url)));
const ch = T('challenges');
ch.name = '챌린지·밈 (윤정아 챌린지 · 딸깍 · 야르 vs 쌰갈)';
ch.summary = '캐릿 연말 회고는 ‘딸깍’을 올해 언급량 1위 밈으로, ‘야르 vs 쌰갈’을 함께 꼽았다. 상반기에는 윤정아 챌린지(초6 두 명이 2026-01-05 시작), 좋다 쑥부르스, 난리자베스가 있었다. 블로그·리스티클 기반이 많아 날짜 교차확인이 필요하다.';
ch.ev = ch.ev.concat([
  S('캐릿 — 야르 vs 쌰갈, 올해 언급량 1위는? 2026 밈 총정리', 'https://www.careet.net/2017', '스니펫 기준'),
  S('Louis — 2026 상반기 유행 밈 총정리', 'https://oflouis.dev/trends/trending-memes-2026-h1/', '블로그')
]);
const jup = T('jeonup');
jup.ev = jup.ev.concat([S('캐릿 — 2026 밈 회고(전업자녀)', 'https://www.careet.net/2017', '스니펫 기준')]);
const sx = T('six-seven');
sx.ev = sx.ev.concat([S('KTN 코리아타운뉴스 — 67부터 언크까지, 알파세대 폭주', 'https://koreatownnews.com/%EA%B5%90%EC%9C%A1-67%EB%B6%80%ED%84%B0-%EC%96%B8%ED%81%AC%EA%B9%8C%EC%A7%80-%EC%95%8C%ED%8C%8C%EC%84%B8%EB%8C%80-%ED%8F%AD%EC%A3%BC/', '언크·늙크크 언급(스니펫)')]);
const mz = T('mil-vs-z');
mz.ev = mz.ev.concat([S('한경매거진 — Z세대 말투 쓰기 시작한 글로벌 브랜드(2026-05)', 'https://magazine.hankyung.com/business/article/202605121726b', '스니펫 기준')]);

/* ── 신규 트렌드 ── */
R.trends.push(
{
  id: 'jwejwe', name: '줴줴이야', gens: ['alpha', 'z'], scope: 'KR', status: 'rising', conf: 'sec',
  period: '2025 초 시작(나무위키 서술) · 2026 숏폼으로 확산 · 정확한 시점 미확인',
  origin: '게임 인사말 GG(Good Game)를 길게 늘여 발음한 말. SOOP 스트리머 저라뎃이 LoL 대회 관전 중 승패가 기운 장면에서 반복해 외친 것이 시초라는 서술이 있다(나무위키 스니펫). 다른 기사는 인터넷 방송에서 시작됐다고만 적는다.',
  platform: 'SOOP·치지직 → 인스타 릴스·틱톡·유튜브 쇼츠(#줴줴이야, GG EZ 챌린지 결합)',
  summary: '이길 수 없다, 망했다는 체념을 늘어지는 말투와 표정으로 웃어넘기는 말. 시험을 망쳤을 때, 약속에 늦을 게 확실할 때, 친한 사이에서 놀리는 농담으로 쓴다. 초성 ㅈㅈㅇㅇ로도 쓴다. 배우 고수가 SNS에 쓴 사례를 위키트리가 풀이했고, 인플루언서의 학부모 컨퍼런스 영상이 릴스 조회수 1천만을 넘었다는 서술은 나무위키 스니펫에만 있다.',
  why: '패배를 선언하는 말이 오히려 가볍고 웃긴 말이 된다. 뜻보다 말투가 밈이라 따라 하기 쉽다(조사자 해석).',
  brand: '게임·스트리밍 맥락의 말이라 브랜드가 억지로 쓰면 어색하다. 사과·품절·지연 안내처럼 체념 톤이 어울리는 상황이 안전하다(추정).',
  q: '줴줴이야', tag: '줴줴이야',
  hook: '줴줴이야, 게임 인사가 일상어가 됐다', hot: ['줴줴이야'],
  ev: [
    S('나무위키 — 줴줴이야', 'https://namu.wiki/w/%EC%A4%B4%EC%A4%B4%EC%9D%B4%EC%95%BC', '검색 스니펫만 확인, 원문 열람 못 함'),
    S('Daum — 줴줴이야 뜻, 요즘 아이들이 자주 쓰는 유행어', 'https://v.daum.net/v/7EoUAfd88p', '검색 스니펫만 확인, 원문 열람 못 함'),
    S('위키트리 — 고수가 SNS에 남긴 말, 뜻 유래', 'https://www.wikitree.co.kr/articles/1175274', '스니펫 기준'),
    S('유니디지털노마드 — 줴줴이야·알잘딱깔센 총정리', 'https://unidigitalnomad.com/228', '블로그'),
    Y('GGEZ 챌린지... 아 줴줴이야 접으센 #shorts', 'https://www.youtube.com/shorts/HdCYRZiRgIQ', '제목만 확인, 영상 내용 못 봄')
  ]
},
{
  id: 'human-made', name: '휴먼메이드 · AI slop 반감', gens: ['z', 'm'], scope: 'Global', status: 'rising', conf: 'sec',
  period: '2025-12 Merriam-Webster slop · 2026-11 Cambridge human',
  origin: 'slop(2025 올해의 단어) → anti-slop → human(2026 올해의 단어)으로 이어진 흐름. AI가 만든 것이 넘칠수록 손으로 만들고 직접 만나는 감각이 주목받는다.',
  platform: '틱톡·릴스 · 사전 올해의 단어 · 브랜드 캠페인',
  summary: '케임브리지는 AI 확산 속에서 human을 올해의 단어로 골랐다. IAB 자료는 Gen Z의 AI 광고 부정 정서가 39%로 밀레니얼 20%의 약 두 배라고 하나 2차 인용이다. 반대 시각도 있다. 2026-06 arXiv 논문은 slop 담론의 한계를 지적한다(스니펫, 원문 미확인).',
  why: 'AI 결과물이 평준화될수록 사람의 흔적이 희소해진다. 밈 리셋과 2016 향수가 같은 뿌리다(조사자 해석).',
  brand: '손으로 만든 과정, 실명 제작자, 오프라인 접점을 보여 주는 쪽이 안전하다. ‘AI 안 썼다’ 선언은 검증 부담이 따른다(추정).',
  q: 'AI slop 반감 휴먼메이드', tag: '',
  hook: '2026 올해의 단어는 ‘human’', hot: ['human'],
  ev: [
    S('ITV News — Cambridge ‘human’', 'https://www.itv.com/news/2026-11-18/cambridge-dictionary-names-human-as-2026-word-of-the-year'),
    S('The Next Web — Cambridge ‘human’', 'https://thenextweb.com/news/cambridge-dictionary-names-human-its-word-of-the-year-as-ai-spreads'),
    S('PBS — slop 2025 올해의 단어', 'https://www.pbs.org/newshour/nation/merriam-websters-word-of-the-year-for-2025-is-ais-slop'),
    S('Digiday — AI slop 반발(IAB 39 vs 20)', 'https://digiday.com/marketing/backlash-grows-against-ai-slop-but-marketers-remain-unfazed/', '2차 인용')
  ]
},
{
  id: 'convenience-speed', name: '편의점 속도전 (3~4개월 주기)', gens: ['z', 'm'], scope: 'KR', status: 'steady', conf: 'sec',
  period: '2026 상반기~11월 (피자설기·버터떡·피자절편 등)',
  origin: '두쫀쿠 이후 편의점 PB 디저트가 유행을 받아 빠르게 출시하고 빠르게 거둔다. GS25의 유행 주기가 3~4개월로 보도됐다.',
  platform: 'GS25 · CU · 편의점 앱 · 숏폼 후기',
  summary: '기사 제목·스니펫 기준으로 유행 주기와 후속 상품이 확인된다. 개별 문장 단위의 일치는 원문과 대조하지 못했다.',
  why: '유행을 오래 끌기보다 짧게 여러 번 만드는 쪽이 이익이다. 소비자도 맛보다 먼저 먹어 봤다는 증거를 산다(조사자 해석).',
  brand: '한정 SKU와 짧은 재고 주기, 후속 상품 파이프라인을 미리 설계한다(추정).',
  q: '편의점 디저트 유행 주기', tag: '',
  hook: '편의점 유행, 한 바퀴 3~4개월', hot: ['3~4개월'],
  ev: [
    S('세계일보', 'https://segye.com/newsView/20261025502072', '스니펫 기준'),
    S('한국경제', 'https://www.hankyung.com/article/202610064604g', '스니펫 기준'),
    S('비즈워치 2026-04-07', 'https://news.bizwatch.co.kr/article/consumer/2026/04/07/0027', '스니펫 기준')
  ]
},
{
  id: 'nyanya-2026', name: '냐냐냥 재유행 · 집안일 효능감', gens: ['z'], scope: 'KR', status: 'unknown', conf: 'unv',
  period: '2026-03 재유행 언급(미확인)',
  origin: '과거 유행 말투가 다시 돌아온 사례로 거론된다. 출처가 블로그 중심이다.',
  platform: '릴스·커뮤니티',
  summary: '말투 재유행과 집안일에서 효능감을 찾는 정서(전업자녀 담론과 연결)가 같이 거론된다. 원문 교차확인이 필요하다.',
  why: '취업난 속 작은 성취의 맛(조사자 해석).', brand: '근거 부족으로 제안하지 않는다.',
  q: '냐냐냥 말투 재유행', tag: '',
  hook: '냐냐냥이 돌아왔다(확인 필요)', hot: ['냐냐냥'],
  ev: [
    S('브런치 mobiinside', 'https://brunch.co.kr/@mobiinside/7117', '블로그'),
    S('캐릿 — 2026 밈 회고', 'https://www.careet.net/2017', '스니펫 기준'),
    S('아이보스', 'https://www.i-boss.co.kr/ab-74668-5824', '블로그')
  ]
}
);

/* ── 기존 트렌드 hook / hot ── */
const H = {
  'six-seven': ['67, 뜻이 없어서 더 퍼졌다', ['67']],
  'it-brainrot': ['AI 브레인롯, 피크는 지났다', ['피크']],
  'roblox': ['로블록스 동접 4,740만', ['4,740만']],
  'kdh': ['케데헌, 굿즈까지 번진 한 해', ['케데헌']],
  'dduzzonku': ['두쫀쿠, 정점 후 17일 만에 반토막', ['17일']],
  'dessert-relay': ['버터떡 → 머랭롤, 디저트 릴레이', ['릴레이']],
  'shortform3': ['따라 하고, 다시 만든다', ['다시 만든다']],
  'labubu': ['라부부 검색량 100에서 4로', ['100에서 4']],
  'challenges': ['올해 밈 1위는 ‘딸깍’', ['딸깍']],
  'slang-global': ['올해의 단어: mogging · maxxing · human', ['human']],
  'tiktok-next': ['TikTok Next 2026', ['2026']],
  'new2016': ['2026은 새로운 2016', ['2016']],
  'meme-reset': ['밈판을 비우고 다시 시작', ['비우고']],
  'mil-vs-z': ['밀레니얼 PR팀 vs Z세대 소셜팀', ['vs']],
  'running': ['러닝은 밈이 아니라 습관', ['습관']],
  'feelconomy': ['필코노미, 기분을 산다', ['기분']],
  'jeonup': ['전업자녀, 집안일에서 찾는 효능감', ['전업자녀']],
  'senior-yt-ai': ['5060, 유튜브에서 AI까지', ['AI']],
  'trot': ['트로트 팬덤, 소비에서 제작으로', ['제작']],
  'senior-creator': ['시니어 크리에이터의 등장', ['크리에이터']],
  'youngforty': ['꼰대의 자리에 ‘영포티’', ['영포티']],
  'genx-global': ['X세대 밈, 한국 고유 근거는 없다', ['없다']]
};
R.trends.forEach(t => { if (H[t.id]) { t.hook = H[t.id][0]; t.hot = H[t.id][1]; } if (!t.hook) t.hook = t.name; if (!t.hot) t.hot = []; });

/* ── 확산·타임라인·AI slop ── */
R.diffusion.timeline.push(
  { when: '2025-09', ev: 'The Great Meme Reset 논의 시작. Ypulse(2025-11)는 Gen Z가 밈판을 비우려 한다고 보도.', conf: 'ok', src: S('Know Your Meme', 'https://knowyourmeme.com/memes/the-great-meme-reset-of-2026') },
  { when: '2026-11', ev: '올해의 단어 발표 — Collins mogging, Dictionary.com maxxing, Cambridge human.', conf: 'ok', src: S('NBC Chicago', 'https://www.nbcchicago.com/entertainment/entertainment-news/collins-dictionary-mogging-2026-word-of-the-year/4011387/') },
  { when: '2026-12', ev: '‘줴줴이야’가 알파·Z 사이 일상어로 거론된다(나무위키·Daum 스니펫, 원문 미확인).', conf: 'sec', src: S('Daum', 'https://v.daum.net/v/7EoUAfd88p', '스니펫') }
);
R.diffusion.aiSlop.text = '2025년 Merriam-Webster는 slop을, 2026년 Cambridge는 human을 올해의 단어로 골랐다. 한 해 사이 AI가 만든 저품질물에 대한 조롱이 사람다움에 대한 호소로 바뀐 셈이다. 글로벌 밈에서는 Great Meme Reset이 알고리즘·AI 피로에 대한 반동으로 2010년대식 밈 회귀를 내세웠다. IAB 2026 자료는 Gen Z의 AI 광고 부정 정서가 39%로 밀레니얼 20%의 약 두 배라고 하며 이는 Digiday 계열 2차 인용이다. 한국에서는 2026-01-22 AI기본법이 시행되어 생성형 AI 사업자의 사전 고지와 워터마크 표시 의무가 생겼다. 반론도 있다. slop 담론이 과장됐다는 2026-06 논문이 있으나 원문은 열람하지 못했다. 세대 차이는 가설로만 남는다.';
R.diffusion.aiSlop.src = R.diffusion.aiSlop.src.concat([
  S('ITV News — Cambridge ‘human’', 'https://www.itv.com/news/2026-11-18/cambridge-dictionary-names-human-as-2026-word-of-the-year'),
  S('Daily Dot — Great Meme Reset', 'https://dailydot.com/great-meme-reset-of-2026-tiktok')
]);

R.diffusion.timeline.sort((a, b) => String(a.when).localeCompare(String(b.when)));
R.deckBullets[0] = '속도: 두쫀쿠는 정점(2026.1.13) 뒤 17일 만에 검색량이 반토막, 편의점 유행 주기는 3~4개월(GS25 보도). 1~3개월이면 다른 것으로 바뀐다';
R.deckBullets[1] = '사람 냄새: 케임브리지 2026 올해의 단어 human, slop 반감, Great Meme Reset. 직접 만지고 듣고 줄 서는 감각이 주목받는다';
R.deckBullets[2] = '알파·Z: 67·브레인롯은 뜻이 없어서 통하는 암호, 줴줴이야는 게임 인사말이 일상어로 번진 사례(2차 출처, 원문 미확인)';
/* ── 한계·할 일 ── */
R.limits.push(
  '줴줴이야는 나무위키·Daum 원문을 열람하지 못해 검색 스니펫과 2차 기사에 의존한다. 시초(저라뎃, 2025 초), 조회수 1천만, 페이커 사용설은 교차확인되지 않았다.',
  'Google Year in Search 2026과 Know Your Meme 연말 결산은 2026-12-07 시점에 찾지 못했다. 공개되면 교체해야 한다.',
  '알파세대(초등) 실사용 유행어는 뉴스·교사 커뮤니티 확인이 부족하다. 리스티클의 이해율 수치는 인용하지 않았다.'
);
R.todo.push('namu.wiki·v.daum.net 허용 후 줴줴이야 원문 확인(시초·시점·조회수)', 'Google Year in Search 2026, KYM 연말 결산 공개 시 알파·Z 항목 교차 검증');
R.frames.push({ name: '올해의 단어 2026 (Collins·Dictionary.com·Cambridge)', body: 'mogging, maxxing, human.', conf: 'ok', src: S('NBC Chicago', 'https://www.nbcchicago.com/entertainment/entertainment-news/collins-dictionary-mogging-2026-word-of-the-year/4011387/') });

/* ── 세대 색(S1 팔레트) ── */
const col = { alpha: '#1FA37A', z: '#E2307B', m: '#2F54FF', x: '#E8860C' };
R.generations.forEach(g => { g.color = col[g.id]; });
R.generations.find(g => g.id === 'alpha').insight += ' 12월 갱신: 줴줴이야처럼 게임·방송 말투가 학교와 가족 대화로 번지는 흐름이 보도됐다(스니펫).';
R.generations.find(g => g.id === 'alpha').insightSrc.push(S('Daum — 줴줴이야 요즘 아이들이 자주 쓰는 유행어', 'https://v.daum.net/v/7EoUAfd88p', '스니펫'));

const out = '/* 세대별 밈 트렌드 — 데이터 (생성물: node deploy/build_data.js)\n * 근거 유형: src=기사·자료 / yt=유튜브 / com=커뮤니티 / db=밈 DB\n * 신뢰도: ok=확인, sec=2차 인용, unv=미검증 (검색 결과 요약문 기준)\n */\nwindow.REPORT = ' + JSON.stringify(R, null, 1) + ';\n';
fs.writeFileSync(path.join(__dirname, '..', 'assets', 'data.js'), out);
console.log('trends', R.trends.length, 'bytes', out.length);
