"""OKLCH 유틸 + '팬톤 앵커 → 검증 통과 데이터 잉크' 보정기.
팬톤 색은 대체로 채도가 낮고 파스텔이라 범주 데이터색의 채도 하한(C>=0.10)·명도 대역(L 0.43~0.78)을 못 넘는다.
→ 앵커의 색상(h)은 지키고, L/C만 대역 안으로 끌어올린다(lift)."""
import glob, math, os, subprocess, pathlib

def _lin(v): v /= 255; return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
def _gam(v): v = max(0, min(1, v)); return 255 * (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)

def hex2oklch(h):
    h = h.lstrip('#'); r, g, b = (_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    l = .4122214708 * r + .5363325363 * g + .0514459929 * b
    m = .2119034982 * r + .6806995451 * g + .1073969566 * b
    s = .0883024619 * r + .2817188376 * g + .6299787005 * b
    l, m, s = l ** (1 / 3), m ** (1 / 3), s ** (1 / 3)
    L = .2104542553 * l + .7936177850 * m - .0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s
    B = .0259040371 * l + .7827717662 * m - .8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360

def oklch2rgb(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l = (L + .3963377774 * a + .2158037573 * b) ** 3; m = (L - .1055613458 * a - .0638541728 * b) ** 3; s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.7076147010 * s)

def to_hex(L, C, H):
    lo, hi = 0, C
    for _ in range(30):                                   # 감마트 밖이면 채도를 줄여 맞춘다
        mid = (lo + hi) / 2; r = oklch2rgb(L, mid, H)
        if all(-1e-4 <= v <= 1 + 1e-4 for v in r): lo = mid
        else: hi = mid
    r = oklch2rgb(L, lo, H); return '#%02x%02x%02x' % tuple(round(_gam(_lin2(v))) if False else round(_gam(v)) for v in r)

def lift(hexv, minC=.108, Lmin=.46, Lmax=.72):
    L, C, H = hex2oklch(hexv); return to_hex(min(max(L, Lmin), Lmax), max(C, minC), H)

def find_validator():
    """dataviz 스킬의 validate_palette.js 위치를 찾는다 (사용자 컴퓨터·클라우드 어디서든).
    우선순위: 환경변수 DATAVIZ_VALIDATOR → 프로젝트의 .claude/skills/dataviz → ~/.claude/skills/dataviz → 클라우드 번들 경로. 없으면 None."""
    if os.environ.get('DVM_NO_VALIDATOR'): return None                      # 테스트용: 검증기가 없는 환경을 흉내
    here = pathlib.Path(__file__).resolve(); rel = pathlib.Path('.claude') / 'skills' / 'dataviz' / 'scripts' / 'validate_palette.js'
    cands = [os.environ.get('DATAVIZ_VALIDATOR', ''), str(here.parents[5] / rel), str(pathlib.Path.home() / rel)]
    cands += glob.glob('/tmp/claude-*/bundled-skills/*/*/dataviz/scripts/validate_palette.js')
    return next((c for c in cands if c and os.path.isfile(c)), None)


def validate(colors, surface, mode='light'):
    V = find_validator()
    if not V: raise RuntimeError('팔레트 검증기(dataviz 스킬의 validate_palette.js)를 찾지 못했습니다. dataviz 스킬을 설치하거나 DATAVIZ_VALIDATOR 환경변수에 경로를 지정하세요. (테마를 다시 만들지 않는다면 필요 없습니다 — data/themes.json이 이미 있습니다)')
    out = subprocess.run(['node', V, ','.join(colors), '--mode', mode, '--surface', surface], capture_output=True, text=True).stdout
    return [l.strip() for l in out.splitlines() if 'PASS' in l or 'FAIL' in l or 'WARN' in l or 'ALL' in l]
