"""팬톤 앵커 → 테마 JSON (code/data/themes.json). 실행: python3 make_themes.py
단계: ①범주 데이터색 = 팬톤 동반색의 색상(h)을 지키며 L/C를 검증 대역으로 lift  ②validate_palette.js로 4·5슬롯 검증
      ③순차 램프 13단 = 앵커 틴트 → 대표색 → 딥 (OKLCH 보간, 명도 단조)  ④중립(잉크·그리드)은 팬톤 페이지색의 색상에 미세 채도
※ 팬톤은 공식 hex를 공개하지 않는다. 아래 hex는 공개 자료의 근사치이며 '영감(inspired)'용이다. 인쇄·브랜드 매칭에는 정식 Pantone 라이선스 값을 쓴다."""
import itertools, json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from oklch import hex2oklch, to_hex, lift, validate

OUT = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'themes.json'

def lerp_h(a, b, t):
    d = ((b - a + 180) % 360) - 180; return (a + d * t) % 360

def ramp(tint, base, deep, n=13, mid=7):
    T, B, D = hex2oklch(tint), hex2oklch(base), hex2oklch(deep); out = []
    for i in range(n):
        if i <= mid: t = i / mid; a, b = T, B
        else: t = (i - mid) / (n - 1 - mid); a, b = B, D
        out.append(to_hex(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, lerp_h(a[2], b[2], t)))
    return out

def neutrals(h, ch=.012):                                     # 중립 5종: 팬톤 페이지색의 색상 쪽으로 살짝 기울인 회색
    return dict(ink=to_hex(.23, ch, h), ink2=to_hex(.50, ch, h), grid=to_hex(.925, ch * .8, h), axis=to_hex(.83, ch, h), mute=to_hex(.78, ch, h))

# id, 이름, 팬톤 메타, 페이지/서피스 앵커(색상 기준), 범주 후보(앵커 동반색), 순차 틴트/딥, 장식 타원 색
THEMES = [
 dict(id='cloud', name='클라우드 댄서', pantone='PANTONE 11-4201 Cloud Dancer (2026 올해의 색)', approx='#F0EEE9', note='hex는 Vistaprint 가이드 인용(Pantone 미공개). 동반색: Regatta 18-4039, Caramel 16-1439, Almost Aqua 13-6006, Dusky Citron 14-0827, Orchid Tint 13-3802',
      page='#F0EEE9', surface='#FBFAF8', cat=['#2f6da3', '#c27a45', '#3a9a8d', '#d2a22a', '#a5689e'], tint='#e4edf4', deep='#16385a'),
 dict(id='mocha', name='모카 무스', pantone='PANTONE 17-1230 Mocha Mousse (2025)', approx='#A47864', note='hex는 W3Schools 인용. 모카 자체는 채도가 낮아 순차 램프/워시에 사용, 범주색은 번트시에나·딥틸 등으로 lift',
      page='#EFE5DB', surface='#FBF7F2', cat=['#b8603f', '#5f8a8f', '#d2a22a', '#8e5a8c', '#7a8b3a'], tint='#f3e6dd', deep='#4a2a1c', seq_base='#a47864'),
 dict(id='peach', name='피치 퍼즈', pantone='PANTONE 13-1023 Peach Fuzz (2024)', approx='#FEBE98', note='hex는 Pantone 2024 페이지 인용 데이터셋. 파스텔이라 면/워시에 쓰고 데이터 잉크는 코랄로 lift',
      page='#FBE9DC', surface='#FFFBF8', cat=['#e2673f', '#2c8c8a', '#d79a1e', '#8a4f8c', '#5c7fb5'], tint='#ffe6d4', deep='#7a2a14'),
 dict(id='peri', name='베리 페리', pantone='PANTONE 17-3938 Very Peri (2022)', approx='#6667AB', note='일반적으로 인용되는 근사값(이번 조사에서 출처 미확인)',
      page='#ECECF8', surface='#FAFAFE', cat=['#6667ab', '#e07a3e', '#2e9e8a', '#d4a21f', '#c9507a'], tint='#e6e6f6', deep='#26275f'),
 dict(id='viva', name='비바 마젠타', pantone='PANTONE 18-1750 Viva Magenta (2023)', approx='#BB2649', note='hex는 W3Schools 인용',
      page='#F6E8EA', surface='#FFFBFB', cat=['#bb2649', '#2b6f8e', '#d9992b', '#3a8e6c', '#7a5bb0'], tint='#fbe3e8', deep='#52102a'),

 dict(id='ss27blue', name='SS27 프린세스 블루', pantone='PANTONE SS27 NYFW: 19-4150 Princess Blue + 15-5516 Waterfall + 16-1460 Dragon Fire (+ 11-0105 Antique White)', approx='#00539C',
      note='hex는 W3Schools 단일 출처(Waterfall만 2중 확인). 상세: references/ss27-colors.md', page='#EEE5D3', surface='#FBF8F2',
      cat=['#00539c', '#fd652d', '#3ab0a2', '#f4e3b5', '#c3a6cd'], tint='#dde9f5', deep='#022a52'),
 dict(id='ss27citrus', name='SS27 시트러스', pantone='PANTONE SS27 NYFW: 12-0435 Daiquiri Green + 16-1460 Dragon Fire + 15-1910 Rosy Future + 19-4150 Princess Blue', approx='#C9D77E',
      note='hex는 W3Schools 단일 출처. 라임은 채도·명도를 올려 올리브 라임으로 사용', page='#F5F7E6', surface='#FDFEF8',
      cat=['#c9d77e', '#00539c', '#fd652d', '#f37e9b', '#3ab0a2'], tint='#eef3cf', deep='#35440c', seq_base='#c9d77e'),
]

def pick(cs, surface, mode='light'):
    """검증 통과 순서 탐색: 주어진 순서 → (s1 고정) 순열 → 5슬롯 우선, 안 되면 4슬롯. 반환 (순서, 검증 슬롯 수)."""
    okn = lambda c, n: any('ALL CHECKS PASS' in l for l in validate(c[:n], surface, mode))
    for n in (5, 4):
        if okn(cs, n): return cs, n
        for perm in itertools.permutations(cs[1:]):
            c = [cs[0], *perm]
            if okn(c, n): return c, n
    return cs, 0

def dark_variant(t):
    """다크 선택용 변형: 페이지/서피스는 앵커 색상의 어두운 중립, 데이터색은 다크 명도 대역(L .52~.70)으로 lift 후 --mode dark 검증."""
    h = hex2oklch(t['page'])[2]
    d = dict(page=to_hex(.14, .012, h), surface=to_hex(.19, .012, h), ink=to_hex(.94, .008, h), ink2=to_hex(.70, .01, h),
             grid=to_hex(.29, .01, h), axis=to_hex(.40, .01, h), mute=to_hex(.52, .008, h))
    d['s'], d['validated_slots'] = pick([lift(c, minC=.118, Lmin=.52, Lmax=.685) for c in t['cat']], d['surface'], 'dark')
    return d

def build(t):
    lifted, n = pick([lift(c, minC=.112) for c in t['cat']], t['surface'])
    v4 = validate(lifted[:4], t['surface']); v5 = validate(lifted[:5], t['surface'])
    ok4 = n >= 4; ok5 = n >= 5
    base = lift(t.get('seq_base', lifted[0]), minC=.05, Lmin=.4, Lmax=.7)
    h = hex2oklch(t['page'])[2]
    d = dict(id=t['id'], name=t['name'], pantone=t['pantone'], approx=t['approx'], note=t['note'], page=t['page'], surface=t['surface'], **neutrals(h),
             s=lifted, seq=ramp(t['tint'], base, t['deep']), validated_slots=5 if ok5 else (4 if ok4 else 0),
             decor=[t['approx'] if hex2oklch(t['approx'])[1] > .05 else lifted[0], lifted[1]], accent_soft=t['page'], dark=dark_variant(t))
    return d, (ok4, ok5, v5)

if __name__ == '__main__':
    out = []
    for t in THEMES:
        d, (ok4, ok5, v5) = build(t); out.append(d)
        print(f"{t['id']:10} s={d['s']}  라이트 4슬롯:{'PASS' if ok4 else 'FAIL'} 5슬롯:{'PASS' if ok5 else 'FAIL'} | 다크 검증슬롯:{d['dark']['validated_slots']}")
        if not ok5: [print('    ', l[:150]) for l in v5]
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8'); print('->', OUT)
