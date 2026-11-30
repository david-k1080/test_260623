"""디자인 토큰 (Python 쪽) — HTML(showcase.template.html)의 CSS 변수와 값이 같아야 한다.
브랜드를 바꿀 때는 이 파일과 CSS 변수만 교체하고, validate_palette.js로 다시 검증한다."""
import json, pathlib

FONT = "Pretendard"          # PPT/Excel 지정 폰트. 미설치 PC에서는 맑은 고딕으로 대체되므로 납품 시 폰트 임베드/설치 안내 필요
DATA = pathlib.Path(__file__).parent / "data"

LIGHT = dict(down="#dc3c3d", page="#f3f3f2", decor=["#257de0", "#f47230"], surface="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", axis="#c2c2c2", mute="#b9b9b9",
             s=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"])
SEQ = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
       "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]   # 100→700


def nice_ticks(lo, hi, count=4):
    """깔끔한 축 눈금 (vizkit.js의 niceTicks와 같은 규칙) → (최소, 최대, 간격)."""
    import math
    raw = (hi - lo or 1) / count; mag = 10 ** math.floor(math.log10(raw)); step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    return math.floor(lo / step) * step, math.ceil(hi / step) * step, step


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexs(c): return "#%02x%02x%02x" % tuple(round(v) for v in c)


def mix(a, b, t):
    A, B = rgb(a), rgb(b); return hexs([x + (y - x) * t for x, y in zip(A, B)])


def seq_color(t):
    t = max(0, min(1, t)); p = t * (len(SEQ) - 1); i = int(p)
    return SEQ[-1] if i >= len(SEQ) - 1 else mix(SEQ[i], SEQ[i + 1], p - i)


def lum(h):
    def f(v):
        v /= 255; return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(v) for v in rgb(h)); return .2126 * r + .7152 * g + .0722 * b


def ink_on(h):
    """채움색 위 글자: 흰색/근검정 중 대비가 큰 쪽 (HTML의 inkOn과 동일)."""
    l = lum(h); return "#ffffff" if 1.05 / (l + .05) >= (l + .05) / .0533 else "#0b0b0b"


def squarify(items, x, y, w, h):
    """items: [{'v':..}] 내림차순. 각 항목에 x,y,w,h를 채워 반환 (vizkit.js와 동일 알고리즘)."""
    out, rest = [], list(items)
    while rest:
        rem = sum(i["v"] for i in rest); horiz = w >= h; side = h if horiz else w; scale = w * h / rem
        row, tot, prev = [], 0, float("inf")
        while rest:
            nx = rest[0]; ns = tot + nx["v"] * scale; cand = row + [nx]
            ratio = max(max(side * side * i["v"] * scale / (ns * ns), ns * ns / (side * side * i["v"] * scale)) for i in cand)
            if row and ratio > prev: break
            row, tot, prev = cand, ns, ratio; rest.pop(0)
        thick = tot / side; off = 0
        for i in row:
            ln = i["v"] * scale / thick
            i.update(dict(x=x, y=y + off, w=thick, h=ln) if horiz else dict(x=x + off, y=y, w=ln, h=thick))
            out.append(i); off += ln
        if horiz: x += thick; w -= thick
        else: y += thick; h -= thick
    return out


def load_spec(path=None):
    """해석된 스펙(spec/resolve.py 산출물). 모든 빌더가 이것 하나를 읽는다."""
    p = pathlib.Path(path) if path else DATA / "charts.resolved.json"
    return json.loads(p.read_text(encoding="utf8"))


def load_geo(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf8"))


def themes():
    return json.loads((DATA / "themes.json").read_text(encoding="utf8"))


DARK_CLASSIC = dict(down="#eb6263", page="#0b0b0b", surface="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030", axis="#474747", mute="#6b6b6b", decor=["#338ced", "#e76624"],
                    s=["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"])
_LIGHT0 = {k: (list(v) if isinstance(v, list) else v) for k, v in LIGHT.items()}
_SEQ0 = list(SEQ)


def use_theme(tid, dark=False):
    """LIGHT·SEQ를 테마 값으로 교체(제자리 수정 — 이미 import한 모듈에도 반영). 기본은 라이트, 다크는 선택(dark=True).
    다크에서는 순차 램프를 뒤집는다(값이 클수록 밝게)."""
    th = None if tid == "classic" else next(t for t in themes() if t["id"] == tid)
    if dark:
        src = DARK_CLASSIC if th is None else {**th["dark"], "decor": th["decor"]}
        s_list = src["s"] + DARK_CLASSIC["s"][len(src["s"]):]
    else:
        src = _LIGHT0 if th is None else th
        s_list = (src["s"] if th is None else th["s"] + _LIGHT0["s"][len(th["s"]):])
    LIGHT.update({k: src[k] for k in ("page", "surface", "ink", "ink2", "grid", "axis", "mute", "decor")}); LIGHT["s"] = s_list
    LIGHT["down"] = "#eb6263" if dark else "#dc3c3d"
    base = _SEQ0 if th is None else th["seq"]
    SEQ[:] = list(reversed(base)) if dark else list(base)
    return th
