"""차트 스펙 해석기: 검증 → 파생 지표 → 제목 템플릿 치환 → 주장 검증(checks) → 표 생성.

한 스펙(charts.json)이 HTML·PPT·엑셀을 모두 구동한다. 제목·부제·주석의 숫자는 {{자리표시자}}로 쓰면 데이터에서 계산되어
데이터와 어긋나지 않는다. "연령이 오를수록 …" 같은 주장은 checks로 적어 두면 데이터와 대조하고, 어긋나면 빌드를 멈춘다.

  python3 resolve.py [입력.json] [출력.json] [--lenient] [--strict]   (--lenient: 주장 불일치를 경고로, --strict: 경고가 있으면 실패)     # 기본: spec/charts.json → data/charts.resolved.json

자리표시자 문법:  {{키}}  {{키:서식}}  {{키@조사}}  {{키:서식@조사}}
  서식: pct0 pct1 spct0(부호 포함 %) n n1 x1 floor1 ko(만/억) krw(…만원) kdate(2026년 11월 30일) raw      조사: 이/가 은/는 을/를 와/과 으로/로
"""
import json, math, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TYPES = {"line", "heatmap", "bubbles", "bars", "funnel", "donut", "treemap", "tree", "map", "waterfall", "wing", "quadrant", "bullet", "bump"}


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- 한국어 조사
_DIGIT_BATCHIM = {"0": True, "1": True, "2": False, "3": True, "4": False, "5": False, "6": True, "7": True, "8": True, "9": False}   # 영·일·이·삼·사·오·육·칠·팔·구
_PAIRS = {"이/가": ("이", "가"), "은/는": ("은", "는"), "을/를": ("을", "를"), "와/과": ("과", "와"), "으로/로": ("으로", "로")}   # (받침 있음, 없음)


def _batchim(word):
    """(받침 여부, ㄹ받침 여부). 영문은 받침 없음으로 간주(한계)."""
    for ch in reversed(word.strip()):
        if "가" <= ch <= "힣":
            j = (ord(ch) - 0xAC00) % 28; return j != 0, j == 8
        if ch in _DIGIT_BATCHIM: return _DIGIT_BATCHIM[ch], ch in "178"
        if ch == "%": return False, False                      # 퍼센트
    return False, False


def josa(word, pair):
    if pair not in _PAIRS: raise SpecError(f"알 수 없는 조사 '{pair}' (사용 가능: {', '.join(_PAIRS)})")
    with_b, without_b = _PAIRS[pair]; b, rieul = _batchim(word)
    if pair == "으로/로": return with_b if (b and not rieul) else without_b
    return with_b if b else without_b


# ---------------------------------------------------------------- 서식
def _ko(v):
    if v >= 1e8: return f"{v / 1e8:,.1f}".rstrip("0").rstrip(".") + "억"
    if v >= 1e4: return f"{v / 1e4:,.0f}만"
    return f"{v:,.0f}"


FMT = {
    "pct0": lambda v: f"{v * 100:.0f}%", "pct1": lambda v: f"{v * 100:.1f}%",
    "spct0": lambda v: ("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v) * 100:.0f}%",
    "n": lambda v: f"{v:,.0f}", "n1": lambda v: f"{v:,.1f}", "x1": lambda v: f"{v:.1f}x", "floor1": lambda v: f"{math.floor(v * 10 + 1e-9) / 10:.1f}",
    "ko": _ko, "krw": lambda v: _ko(v) + "원", "kdate": lambda v: _kdate(v), "raw": lambda v: str(v),
}


def _kdate(v):
    """'2026-11-30' → '2026년 11월 30일'"""
    y, m, d = str(v)[:10].split("-"); return f"{int(y)}년 {int(m)}월 {int(d)}일"


def _default(v):
    if isinstance(v, float): return f"{v:g}"
    return str(v)


_PH = re.compile(r"\{\{\s*([\w.]+)\s*(?::(\w+))?\s*(?:@([^}\s]+))?\s*\}\}")


def render(text, ctx, where):
    def sub(m):
        key, fmt, jo = m.groups()
        if key not in ctx: raise SpecError(f"{where}: 자리표시자 '{{{{{key}}}}}' 값이 없습니다. 사용 가능: {', '.join(sorted(ctx))}")
        v = ctx[key]
        if fmt:
            if fmt not in FMT: raise SpecError(f"{where}: 알 수 없는 서식 ':{fmt}' (사용 가능: {', '.join(FMT)})")
            s = FMT[fmt](v)
        else: s = _default(v)
        return s + (josa(s, jo) if jo else "")
    return _PH.sub(sub, text)


def render_deep(o, ctx, where):
    if isinstance(o, str): return render(o, ctx, where) if "{{" in o else o
    if isinstance(o, list): return [render_deep(x, ctx, where) for x in o]
    if isinstance(o, dict): return {k: render_deep(v, ctx, f"{where}.{k}") for k, v in o.items()}
    return o


# ---------------------------------------------------------------- 검증
def _need(cond, cid, msg):
    if not cond: raise SpecError(f"[{cid}] {msg}")


def validate(ch):
    cid = ch.get("id", "?")
    for k in ("id", "type", "title", "data"):
        _need(k in ch, cid, f"필수 항목 '{k}'가 없습니다")
    _need(ch["type"] in TYPES, cid, f"지원하지 않는 type '{ch['type']}' (지원: {', '.join(sorted(TYPES))})")
    d, t = ch["data"], ch["type"]
    if t == "line":
        _need("x" in d and "series" in d, cid, "line.data에는 x[]와 series[{name,values}]가 필요합니다")
        for s in d["series"]: _need(len(s["values"]) == len(d["x"]), cid, f"series '{s.get('name')}'의 값 개수({len(s['values'])})가 x 개수({len(d['x'])})와 다릅니다")
        o_ = ch.get("options", {}); tr = o_.get("trend")
        if tr: _need(2 <= tr.get("window", 0) <= len(d["x"]), cid, f"trend.window는 2 이상 x 개수({len(d['x'])}) 이하여야 합니다")
        for r_ in o_.get("refs", []): _need(r_.get("kind") == "hline" and "value" in r_, cid, "refs 항목은 {kind:'hline', value, label?} 형태여야 합니다 (현재 hline만 지원)")
    elif t in ("heatmap", "bubbles"):
        _need(all(k in d for k in ("rows", "cols", "values")), cid, f"{t}.data에는 rows, cols, values가 필요합니다")
        _need(len(d["values"]) == len(d["rows"]) and all(len(r) == len(d["cols"]) for r in d["values"]), cid, "values의 행·열 크기가 rows·cols와 다릅니다")
    elif t in ("bars", "donut"):
        _need("items" in d and all(len(i) == 2 for i in d["items"]), cid, f"{t}.data.items는 [[이름, 값], …] 형태여야 합니다")
    elif t == "funnel":
        _need("stages" in d and len(d["stages"]) >= 2, cid, "funnel.data.stages는 [[이름, 값], …] 2개 이상이어야 합니다")
        v = [s[1] for s in d["stages"]]; _need(all(v[i] >= v[i + 1] for i in range(len(v) - 1)), cid, "퍼널 단계 값은 뒤로 갈수록 같거나 작아야 합니다")
    elif t == "treemap": _need("groups" in d, cid, "treemap.data.groups가 필요합니다")
    elif t == "tree": _need("tree" in d, cid, "tree.data.tree가 필요합니다")
    elif t == "map": _need("values" in d and ch.get("geo"), cid, "map에는 data.values와 최상위 geo(예: 'korea_provinces')가 필요합니다")
    elif t == "waterfall":
        st = d.get("steps"); _need(st and len(st) >= 3, cid, "waterfall.data.steps는 [[이름, 값, 'total'?],…] 3개 이상이어야 합니다")
        _need(len(st[0]) > 2 and st[0][2] == "total" and len(st[-1]) > 2 and st[-1][2] == "total", cid, "워터폴은 첫 단계와 마지막 단계가 'total'이어야 합니다")
        a, b = st[0][1], st[-1][1]; sm = sum(x[1] for x in st[1:-1])
        _need(abs(a + sm - b) < 1e-6, cid, f"워터폴 합계가 맞지 않습니다: 시작 {a} + 증감 {sm:g} = {a + sm:g}인데 끝은 {b}")
    elif t == "wing":
        _need(all(k in d for k in ("rows", "left", "right")), cid, "wing.data에는 rows, left{name,values}, right{name,values}가 필요합니다")
        _need(len(d["left"]["values"]) == len(d["rows"]) == len(d["right"]["values"]), cid, "wing의 rows·left·right 길이가 서로 다릅니다")
    elif t == "quadrant":
        _need(d.get("points") and all(all(k in p for k in ("name", "x", "y")) for p in d["points"]), cid, "quadrant.data.points는 [{name,x,y,size?},…] 형태여야 합니다")
    elif t == "bullet":
        _need(d.get("items") and all(all(k in i for k in ("name", "actual", "target")) for i in d["items"]), cid, "bullet.data.items는 [{name,actual,target,unit?,lower_is_better?},…] 형태여야 합니다")
    elif t == "bump":
        _need("x" in d and "series" in d, cid, "bump.data에는 x[]와 series[{name,ranks[]}]가 필요합니다")
        n = len(d["series"])
        for j in range(len(d["x"])):
            rk = sorted(s_["ranks"][j] for s_ in d["series"]); _need(rk == list(range(1, n + 1)), cid, f"'{d['x'][j]}' 시점의 순위가 1..{n}의 순열이 아닙니다: {rk}")


# ---------------------------------------------------------------- 불확실성 (v1.1: 구간·확률·표본·정의·판정 상태)
STATUS = {"hold": "판정 보류", "lack": "데이터 부족"}            # 속 빈 점·막대로 그린다 (hold = 실선 테두리, lack = 점선 테두리·회색)
UNC_TYPES = ("bars", "bullet", "quadrant")
STAT_KINDS = ("prob_at_least", "ci_excludes_ref", "min_volume", "robust_top_is", "same_definition")


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def _a(v): return f"{v:,.2f}".rstrip("0").rstrip(".")               # 값 그대로(소수 최대 2자리) + 쉼표


def _defn(v):
    """지표 정의 태그 → (키, 확인 여부). 문자열 = 확인된 정의, {key, confirmed} = 명시, 없음 = (None, False)."""
    if v is None: return None, False
    if isinstance(v, dict): return v.get("key"), bool(v.get("confirmed", False))
    return str(v), True


def item_meta(ch):
    """항목별 불확실성 정보 {이름: {v, lo, hi, p, n, def, status}}.
    bars: data.meta{이름:{lo,hi,p,n,def,status}} · bullet: 항목에 lo·hi(실적 단위)·p·n·def·status · quadrant: 점에 y_lo·y_hi(x_lo·x_hi는 그리기만)·p·n·def·status."""
    t, d = ch["type"], ch["data"]; out = {}
    pick = lambda m, lo="lo", hi="hi": {"lo": m.get(lo), "hi": m.get(hi), "p": m.get("p"), "n": m.get("n"), "def": m.get("def"), "status": m.get("status")}
    if t == "bars":
        M = d.get("meta", {})
        for name, v in d["items"]: out[name] = {"v": v, **pick(M.get(name, {}))}
    elif t == "bullet":
        for it in d["items"]: out[it["name"]] = {"v": it["actual"], **pick(it), "ref": it["target"], "lower": bool(it.get("lower_is_better"))}
    elif t == "quadrant":
        for p_ in d["points"]: out[p_["name"]] = {"v": p_["y"], **pick(p_, "y_lo", "y_hi")}
    return out


def validate_unc(ch):
    """구간·확률·표본·상태 값의 모양 검사. 틀리면 멈추고, 점 추정이 구간 밖이면 경고만 돌려준다."""
    t, cid, warns = ch["type"], ch["id"], []
    if t not in UNC_TYPES: return warns
    o = ch.get("options", {}); _need(o.get("better", "higher") in ("higher", "lower"), cid, "options.better는 'higher' 또는 'lower'여야 합니다")
    if t == "bars":
        names = {i[0] for i in ch["data"]["items"]}; extra = [k for k in ch["data"].get("meta", {}) if k not in names]
        _need(not extra, cid, f"data.meta에 items에 없는 이름이 있습니다: {', '.join(extra)}")
    pairs = [("lo", "hi")] + ([("x_lo", "x_hi")] if t == "quadrant" else [])
    raw = {i[0]: ch["data"].get("meta", {}).get(i[0], {}) for i in ch["data"]["items"]} if t == "bars" else {x["name"]: x for x in ch["data"]["items" if t == "bullet" else "points"]}
    for nm, m in item_meta(ch).items():
        for a, b in pairs:
            ka, kb = (("y_lo", "y_hi") if (t == "quadrant" and a == "lo") else (a, b)); lo, hi = raw[nm].get(ka), raw[nm].get(kb)
            if lo is None and hi is None: continue
            _need(_num(lo) and _num(hi), cid, f"'{nm}'의 구간은 {ka}·{kb} 둘 다 숫자여야 합니다")
            _need(lo <= hi, cid, f"'{nm}'의 구간 하한 {lo:g}이(가) 상한 {hi:g}보다 큽니다")
            v = raw[nm]["x"] if ka == "x_lo" else m["v"]
            if not lo <= v <= hi: warns.append(f"'{nm}'의 값 {v:g}이(가) 구간 {lo:g}~{hi:g} 밖에 있습니다 (사후 구간이면 정상일 수 있음)")
        if t == "bullet" and m["lower"] and m["lo"] is not None: _need(m["lo"] > 0, cid, f"'{nm}'은(는) 낮을수록 좋은 지표라 구간 하한이 0보다 커야 합니다")
        if m["p"] is not None: _need(_num(m["p"]) and 0 <= m["p"] <= 1, cid, f"'{nm}'의 확률 p는 0~1이어야 합니다")
        if m["n"] is not None: _need(_num(m["n"]) and m["n"] >= 0, cid, f"'{nm}'의 표본 n은 0 이상의 숫자여야 합니다")
        _need(m["status"] in (None, "ok", *STATUS), cid, f"'{nm}'의 status는 {', '.join(STATUS)} 중 하나여야 합니다 (현재 {m['status']})")
    return warns


def _score(ch, m, better):
    """(점수, 하한, 상한) — 높을수록 좋은 방향. bullet은 달성률, 그 밖에는 better 방향으로 뒤집는다."""
    v, lo, hi = m["v"], m["lo"], m["hi"]
    if ch["type"] == "bullet":
        r = m["ref"]
        if m["lower"]: return r / v, (None if hi is None else r / hi), (None if lo is None else r / lo)
        return v / r, (None if lo is None else lo / r), (None if hi is None else hi / r)
    if better == "lower": return -v, (None if hi is None else -hi), (None if lo is None else -lo)
    return v, lo, hi


def _names_of(k, M): return k["names"] if "names" in k else ([k["name"]] if "name" in k else list(M))


def stat_check(ch, k):
    """통계 checks: 점 추정만이 아니라 구간·확률·표본·정의가 주장을 받쳐 주는지 본다."""
    t, kind, cid = ch["type"], k["kind"], ch["id"]
    if kind == "robust_top_is" and t == "bump":
        S = {s_["name"]: s_["ranks"] for s_ in ch["data"]["series"]}; _need(k["name"] in S, cid, f"robust_top_is: '{k['name']}' 항목이 없습니다")
        r = S[k["name"]]; return all(x == 1 for x in r), f"'{k['name']}'의 순위가 {r}(이)라 모든 시점·기준에서 1위가 아님"
    _need(t in UNC_TYPES, cid, f"{kind}는 bars·bullet·quadrant{'·bump' if kind == 'robust_top_is' else ''}에서만 쓸 수 있습니다")
    M = item_meta(ch); names = _names_of(k, M)
    for nm in names: _need(nm in M, cid, f"{kind}: '{nm}' 항목이 없습니다 (있는 항목: {', '.join(M)})")
    better = k.get("better", ch.get("options", {}).get("better", "higher"))
    if kind == "prob_at_least":
        th = k["min"]; bad = [f"{nm} {'없음' if M[nm]['p'] is None else format(M[nm]['p'], '.2f')}" for nm in names if M[nm]["p"] is None or M[nm]["p"] < th]
        return not bad, f"확률이 문턱 {th:g} 미만이거나 없음: {', '.join(bad)}"
    if kind == "min_volume":
        th = k["min"]; bad = [f"{nm} {'없음' if M[nm]['n'] is None else _a(M[nm]['n'])}" for nm in names if M[nm]["n"] is None or M[nm]["n"] < th]
        return not bad, f"표본 n이 {_a(th)} 미만이거나 없음: {', '.join(bad)}"
    if kind == "same_definition":
        ds = {nm: _defn(M[nm]["def"]) for nm in names}; keys = {d_[0] for d_ in ds.values()}
        ok = len(keys) == 1 and None not in keys and all(d_[1] for d_ in ds.values())
        return ok, "지표 정의가 다르거나 확인되지 않음: " + ", ".join(f"{nm}={d_[0] or '없음'}{'' if d_[1] else '(미확인)'}" for nm, d_ in ds.items())
    if kind == "ci_excludes_ref":
        nm = k["name"]; m = M[nm]
        if m["lo"] is None: return False, f"'{nm}'에 구간(lo·hi)이 없어 기준과 비교할 수 없음"
        if t == "bullet": ref, better = k.get("ref", m["ref"]), ("lower" if m["lower"] else "higher")
        else: ref = k.get("ref", (ch.get("options", {}).get("ref") or {}).get("value") if t == "bars" else derive(ch)["y_ref"])
        _need(_num(ref), cid, "ci_excludes_ref: 기준값이 없습니다 (check의 ref 또는 bars options.ref)")
        ok = m["hi"] < ref if better == "lower" else m["lo"] > ref
        return ok, f"'{nm}' 구간 {_a(m['lo'])}~{_a(m['hi'])}이(가) 기준 {_a(ref)}보다 {'낮은' if better == 'lower' else '높은'} 쪽에 다 있지 않음"
    if kind == "robust_top_is":
        sc = {x: _score(ch, M[x], better) for x in M}; nm = k["name"]; top = max(sc, key=lambda x: sc[x][0])
        if top != nm: return False, f"점 추정 1위는 '{top}'인데 '{nm}'(이)라고 주장함"
        if sc[nm][1] is None: return False, f"'{nm}'에 구간이 없어 견고한 1위인지 확인할 수 없음"
        rivals = [x for x in sc if x != nm and (sc[x][2] if sc[x][2] is not None else sc[x][0]) >= sc[nm][1]]
        return not rivals, f"'{nm}'의 구간이 {', '.join(rivals)}와(과) 겹침 (견고한 1위 아님)"
    raise SpecError(f"[{cid}] 알 수 없는 통계 check '{kind}'")


def _resolve_ref(ch):
    """bars 기준선: {auto:'mean'|'median'} 또는 {value:숫자, label}. 비율 지표는 '비율의 평균' 대신 합계로 계산한 값을 value로 넣는다."""
    o = ch["options"]; r = o.get("ref")
    if not r or ch["type"] != "bars": return
    vals = sorted(x[1] for x in ch["data"]["items"]); dg = o.get("digits", 1); n = len(vals)
    if r.get("auto") == "mean": o["ref"] = {"value": round(sum(vals) / n, dg), "label": r.get("label", "평균 {{mean:x1}}"), "kind": "mean"}
    elif r.get("auto") == "median": o["ref"] = {"value": round((vals[n // 2] + vals[(n - 1) // 2]) / 2, dg), "label": r.get("label", "중앙값 {{ref_value}}"), "kind": "median"}
    else:
        _need(_num(r.get("value")), ch["id"], "bars options.ref는 {auto:'mean'|'median'} 또는 {value:숫자, label}이어야 합니다")
        r.setdefault("label", "기준 {{ref_value}}"); r.setdefault("kind", "value")


def _unc_derived(ch):
    M = item_meta(ch); hold = [k for k, m in M.items() if m["status"] == "hold"]; lack = [k for k, m in M.items() if m["status"] == "lack"]
    return {"n_hold": len(hold), "hold_join": _join(hold) if hold else "없음", "n_lack": len(lack), "lack_join": _join(lack) if lack else "없음"}


# ---------------------------------------------------------------- 파생 지표
def _join(names): return "·".join(names)


def _flat_treemap(groups): return [(c[0], c[1]) for g in groups for c in g["children"]]


def derive(ch):
    t, d, o = ch["type"], ch["data"], ch.get("options", {})
    if t == "line":
        s = d["series"]; nn = lambda v: [x for x in v if x is not None]; v0 = nn(s[0]["values"])            # 결측(None)은 건너뛰고 마지막·처음 유효값을 쓴다
        li = max(i for i, x in enumerate(s[0]["values"]) if x is not None)
        out = {"last_label": d["x"][li], "s0_name": s[0]["name"], "s0_last": v0[-1]}
        if len(s) > 1 and s[1]["values"][li] is not None: out["yoy_last"] = v0[-1] / s[1]["values"][li] - 1
        out["s0_first"] = v0[0]; out["growth_total"] = v0[-1] / v0[0] - 1
        hl = [r for r in o.get("refs", []) if r.get("kind") == "hline"]
        if hl:                                                         # 기준선을 처음 넘은 시점 (넘은 적이 없으면 '미달')
            ref = hl[0]["value"]; ix = next((i for i, v in enumerate(s[0]["values"]) if v is not None and v >= ref), None)
            out["ref_value"] = ref; out["cross_label"] = d["x"][ix] if ix is not None else "미달"
        b = o.get("band")
        if b: out.update(band_label=b["label"], band_from_label=d["x"][b["from"]], band_to_label=d["x"][b["to"]])
        return out
    if t in ("heatmap", "bubbles"):
        v = d["values"]; flat = [(v[i][j], i, j) for i in range(len(v)) for j in range(len(v[0]))]; mx = max(flat)
        return {"max_val": mx[0], "best_row": d["rows"][mx[1]], "best_col": d["cols"][mx[2]], "best_pair": f"{d['rows'][mx[1]]} × {d['cols'][mx[2]]}", "mean": sum(a for a, _, _ in flat) / len(flat)}
    if t == "bars":
        it = sorted(d["items"], key=lambda r: -r[1]); mean = sum(r[1] for r in it) / len(it)
        out = {"mean": mean, "top1_name": it[0][0], "top1": it[0][1], "top2_join": _join([r[0] for r in it[:2]]), "top2_min_ratio": it[1][1] / mean, "bottom3_join": _join([r[0] for r in it[-3:]]), "n": len(it)}
        th = o.get("threshold")
        if th: ab = [r[0] for r in it if r[1] >= th["value"]]; out.update(n_above=len(ab), above_join=_join(ab) if ab else "없음", threshold_value=th["value"])
        rf = o.get("ref")
        if rf and _num(rf.get("value")):                              # 기준선 기준 위·아래 (better가 lower면 '아래'가 좋은 쪽)
            v = rf["value"]; ab = [r[0] for r in it if r[1] > v]; be = [r[0] for r in it if r[1] < v]
            out.update(ref_value=v, n_above_ref=len(ab), above_ref_join=_join(ab) if ab else "없음", n_below_ref=len(be), below_ref_join=_join(be) if be else "없음", top1_vs_ref=it[0][1] / v if v else 0)
        return {**out, **_unc_derived(ch)}
    if t == "funnel":
        st = d["stages"]; conv = [None] + [st[i][1] / st[i - 1][1] for i in range(1, len(st))]
        w = min(range(1, len(st)), key=lambda i: conv[i]); out = {"worst_index": w, "worst_name": st[w][0], "worst_prev_name": st[w - 1][0], "worst_conv": conv[w], "worst_leak": 1 - conv[w],
              "worst_leak10": round((1 - conv[w]) * 10), "worst_leak_count": st[w - 1][1] - st[w][1], "overall": st[-1][1] / st[0][1], "first_name": st[0][0], "last_name": st[-1][0]}
        if d.get("lead"): out.update(lead_label=d["lead"]["label"], lead_value=d["lead"]["value"], ctr=st[0][1] / d["lead"]["value"])
        return out
    if t == "donut":
        it = sorted(d["items"], key=lambda r: -r[1]); tot = sum(r[1] for r in it)
        return {"total": tot, "top1_name": it[0][0], "top2_join": _join([r[0] for r in it[:2]]), "top2_share": (it[0][1] + it[1][1]) / tot}
    if t == "treemap":
        fl = sorted(_flat_treemap(d["groups"]), key=lambda r: -r[1]); tot = sum(r[1] for r in fl)
        return {"total": tot, "top1_name": fl[0][0], "top1_share": fl[0][1] / tot, "top3_share": sum(r[1] for r in fl[:3]) / tot}
    if t == "tree":
        root = d["tree"]; path, n = [], root
        while n.get("children"):
            h = [c for c in n["children"] if c.get("hl")]
            if not h: break
            n = h[0]; path.append(n["name"])
        return {"root_name": root["name"], "root_value": root["value"], "hl_path": " › ".join(path)}
    if t == "map":
        it = sorted(d["values"].items(), key=lambda r: -r[1])
        return {"top3_join": _join([r[0] for r in it[:3]]), "bottom3_join": _join([r[0] for r in reversed(it[-3:])]), "top1_name": it[0][0], "max_val": it[0][1], "min_val": it[-1][1]}
    if t == "waterfall":
        st = d["steps"]; mid = st[1:-1]; up = max(mid, key=lambda r: r[1]); dn = min(mid, key=lambda r: r[1])
        return {"start_name": st[0][0], "start": st[0][1], "end_name": st[-1][0], "end": st[-1][1], "change": st[-1][1] - st[0][1], "change_pct": st[-1][1] / st[0][1] - 1,
                "up_name": up[0], "up_value": up[1], "down_name": dn[0], "down_value": dn[1], "n_up": sum(1 for r in mid if r[1] > 0), "n_down": sum(1 for r in mid if r[1] < 0)}
    if t == "wing":
        gaps = [r - l for l, r in zip(d["left"]["values"], d["right"]["values"])]; i = max(range(len(gaps)), key=lambda k: abs(gaps[k]))
        return {"left_name": d["left"]["name"], "right_name": d["right"]["name"], "max_gap_row": d["rows"][i], "max_gap": abs(gaps[i]), "max_gap_index": i,
                "max_gap_side": d["right"]["name"] if gaps[i] > 0 else d["left"]["name"]}
    if t == "quadrant":
        P = d["points"]; xr, yr = _quad_refs(P, o)
        q = lambda p: ("t" if p["y"] >= yr else "b") + ("l" if p["x"] < xr else "r")
        out = {"x_ref": xr, "y_ref": yr, "x_ref_label": o.get("x_ref_label") or _ref_label(o.get("x_ref", "mean"), xr, o.get("x_unit", "")),
               "y_ref_label": o.get("y_ref_label") or _ref_label(o.get("y_ref", "mean"), yr, o.get("y_unit", ""))}
        for k in ("tl", "tr", "bl", "br"):
            names = [p["name"] for p in P if q(p) == k]; out[f"{k}_join"] = _join(names) if names else "없음"; out[f"n_{k}"] = len(names)
        return {**out, **_unc_derived(ch)}
    if t == "bullet":
        ach = [_ach(i) for i in d["items"]]; w = min(range(len(ach)), key=lambda k: ach[k]); b = max(range(len(ach)), key=lambda k: ach[k])
        return {"n": len(ach), "met": sum(1 for a in ach if a >= 1), "worst_name": d["items"][w]["name"], "worst_ach": ach[w], "best_name": d["items"][b]["name"], "best_ach": ach[b], **_unc_derived(ch)}
    if t == "bump":
        S = d["series"]; r = max(S, key=lambda s_: s_["ranks"][0] - s_["ranks"][-1]); last = min(S, key=lambda s_: s_["ranks"][-1])
        return {"rise_name": r["name"], "rise_from": r["ranks"][0], "rise_to": r["ranks"][-1], "rise_steps": r["ranks"][0] - r["ranks"][-1], "last_label": d["x"][-1], "first_label": d["x"][0], "last_top_name": last["name"]}
    return {}


def _quad_refs(P, o):
    def one(key, vals):
        v = o.get(key, "mean")
        s, n = sorted(vals), len(vals)                                # 중앙값: 짝수 개면 가운데 두 값의 평균 (v1.0.5까지는 위쪽 값)
        return sum(vals) / n if v == "mean" else ((s[n // 2] + s[(n - 1) // 2]) / 2 if v == "median" else float(v))
    return one("x_ref", [p["x"] for p in P]), one("y_ref", [p["y"] for p in P])


def _ref_label(kind, v, unit):
    """사분면 기준선 라벨: 평균·중앙값·기준(숫자). v1.0.5까지는 중앙값·숫자 기준도 '평균'으로 표시했다."""
    if kind == "median": return f"중앙값 {v:,.1f}{unit}"
    if kind == "mean": return f"평균 {v:,.1f}{unit}"
    return f"기준 {_a(v)}{unit}"


def _ach(i):
    return (i["target"] / i["actual"]) if i.get("lower_is_better") else (i["actual"] / i["target"])


# ---------------------------------------------------------------- 주장 검증 (checks)
def run_check(ch, k):
    t, d, kind = ch["type"], ch["data"], k["kind"]
    if kind in STAT_KINDS: return stat_check(ch, k)
    if kind == "argmax_cell":
        v = d["values"]; best = max(((v[i][j], i, j) for i in range(len(v)) for j in range(len(v[0]))))
        ok = d["rows"][best[1]] == k["row"] and d["cols"][best[2]] == k["col"]
        return ok, f"최고 셀이 {d['rows'][best[1]]} × {d['cols'][best[2]]} ({best[0]})인데 {k['row']} × {k['col']}(이)라고 주장함"
    if kind in ("increasing", "decreasing"):
        if "col" in k: seq = [d["values"][i][d["cols"].index(k["col"])] for i in range(len(d["rows"]))]; nm = f"열 '{k['col']}'"
        else: seq = d["values"][d["rows"].index(k["row"])]; nm = f"행 '{k['row']}'"
        ok = all((seq[i] < seq[i + 1]) if kind == "increasing" else (seq[i] > seq[i + 1]) for i in range(len(seq) - 1))
        return ok, f"{nm}의 값 {seq}이(가) 단조 {'증가' if kind == 'increasing' else '감소'}하지 않음"
    if kind == "top_is":
        pool = d["items"] if "items" in d else (_flat_treemap(d["groups"]) if "groups" in d else list(d["values"].items()))
        n = len(k["names"]); top = [r[0] for r in sorted(pool, key=lambda r: -r[1])[:n]]
        return set(top) == set(k["names"]), f"상위 {n}개는 {top}인데 {k['names']}(이)라고 주장함"
    if kind == "worst_is":
        w = derive(ch)["worst_name"]; return w == k["name"], f"최저 전환 단계는 '{w}'인데 '{k['name']}'(이)라고 주장함"
    if kind == "ratio_increases":                      # 두 시리즈 비율이 기준 시점보다 마지막에 커졌는가 ("격차를 벌렸다")
        s = d["series"]; a, b = s[k.get("a", 0)]["values"], s[k.get("b", 1)]["values"]; i0 = k["from"]
        r0, r1 = a[i0] / b[i0], a[-1] / b[-1]; return r1 > r0, f"비율이 {r0:.2f}→{r1:.2f}로 커지지 않음"
    if kind == "stays_above_ref":                                  # 기준선을 처음 넘은 뒤로 계속 위에 있는가 ("넘어섰다")
        ref = [r for r in ch.get("options", {}).get("refs", []) if r.get("kind") == "hline"][0]["value"]; v = d["series"][0]["values"]; ix = next((i for i, a in enumerate(v) if a >= ref), None)
        return ix is not None and all(a >= ref for a in v[ix:] if a is not None), f"기준선 {ref}을 넘은 뒤 다시 내려온 구간이 있거나 넘은 적이 없음"
    if kind == "biggest_up_is": v = derive(ch)["up_name"]; return v == k["name"], f"가장 크게 늘린 항목은 '{v}'인데 '{k['name']}'라고 주장함"
    if kind == "biggest_down_is": v = derive(ch)["down_name"]; return v == k["name"], f"가장 크게 줄인 항목은 '{v}'인데 '{k['name']}'라고 주장함"
    if kind == "max_gap_is": v = derive(ch)["max_gap_row"]; return v == k["row"], f"격차가 가장 큰 행은 '{v}'인데 '{k['row']}'라고 주장함"
    if kind == "quadrant_is":                                          # v1.1: 이름에 '·'가 있어도 맞게 (예전엔 *_join을 '·'로 잘라 비교)
        xr, yr = _quad_refs(d["points"], ch.get("options", {})); q = lambda p: ("t" if p["y"] >= yr else "b") + ("l" if p["x"] < xr else "r")
        v = [p["name"] for p in d["points"] if q(p) == k["quadrant"]]; return k["name"] in v, f"'{k['name']}'는 {k['quadrant']} 사분면에 없음 (현재: {v})"
    if kind == "rank_up_is": v = derive(ch)["rise_name"]; return v == k["name"], f"가장 크게 오른 항목은 '{v}'인데 '{k['name']}'라고 주장함"
    if kind == "worst_ach_is": v = derive(ch)["worst_name"]; return v == k["name"], f"달성률이 가장 낮은 항목은 '{v}'인데 '{k['name']}'라고 주장함"
    raise SpecError(f"[{ch['id']}] 알 수 없는 check kind '{kind}'")


# ---------------------------------------------------------------- 표 (접근성 트윈·엑셀 공통)
def make_table(ch):
    t, d, o = ch["type"], ch["data"], ch.get("options", {})
    u = o.get("unit", ""); m = o.get("metric", "값")
    if t == "line":
        s = d["series"]; head = [o.get("x_label", "구분")] + [f"{x['name']}" + (f" ({u})" if u else "") for x in s] + (["증감"] if len(s) == 2 else [])
        both = lambda i: len(s) == 2 and s[0]["values"][i] is not None and s[1]["values"][i] is not None
        rows = [[d["x"][i]] + [("—" if x["values"][i] is None else x["values"][i]) for x in s] + ([f"{(s[0]['values'][i] / s[1]['values'][i] - 1) * 100:+.1f}%".replace("-", "−") if both(i) else "—"] if len(s) == 2 else []) for i in range(len(d["x"]))]
    elif t in ("heatmap", "bubbles"):
        head = [o.get("row_label", "구분")] + [f"{c} ({u})" if u else c for c in d["cols"]]; rows = [[d["rows"][i]] + d["values"][i] for i in range(len(d["rows"]))]
    elif t == "bars":
        head = ["항목", f"{m} ({u})" if u else m]; rows = [[a, f"{b:.{o.get('digits', 1)}f}"] for a, b in sorted(d["items"], key=lambda r: -r[1])]
    elif t == "funnel":
        st = d["stages"]; head = ["단계", f"사용자 ({u})" if u else "값", "전 단계 대비", "첫 단계 대비"]
        rows = [[r[0], r[1], f"{r[1] / st[i - 1][1] * 100:.1f}%" if i else "—", f"{r[1] / st[0][1] * 100:.1f}%"] for i, r in enumerate(st)]
    elif t == "donut":
        tot = sum(r[1] for r in d["items"]); head = ["구분", f"값 ({u})" if u else "값", "비중"]; rows = [[a, b, f"{b / tot * 100:.0f}%"] for a, b in d["items"]]
    elif t == "treemap":
        head = ["그룹", "항목", f"값 ({u})" if u else "값"]; rows = [[g["name"], c[0], c[1]] for g in d["groups"] for c in g["children"]]
    elif t == "tree":
        head = ["지표", "값"]; rows = []
        def w(n, dep): rows.append(["  " * dep + n["name"], n["value"]]); [w(c, dep + 1) for c in n.get("children", [])]
        w(d["tree"], 0)
    elif t == "waterfall":
        cum = 0; head = ["단계", f"값 ({u})" if u else "값", "누계"]; rows = []
        for r in d["steps"]:
            cum = r[1] if len(r) > 2 else cum + r[1]; rows.append([r[0], (r[1] if len(r) > 2 else f"{r[1]:+g}".replace("-", "−")), cum])
    elif t == "wing":
        head = [o.get("row_label", "구분"), d["left"]["name"], d["right"]["name"], "격차"]; rows = [[d["rows"][i], d["left"]["values"][i], d["right"]["values"][i], f"{d['right']['values'][i] - d['left']['values'][i]:+.1f}".replace("-", "−")] for i in range(len(d["rows"]))]
    elif t == "quadrant":
        xr, yr = _quad_refs(d["points"], o); head = ["항목", o.get("x_label", "x"), o.get("y_label", "y"), o.get("size_label", "크기"), "사분면"]
        qn = o.get("quadrants", {}); rows = [[p["name"], p["x"], p["y"], p.get("size", ""), qn.get(("t" if p["y"] >= yr else "b") + ("l" if p["x"] < xr else "r"), "")] for p in d["points"]]
    elif t == "bullet":
        head = ["항목", "실적", "목표", "달성률"]; rows = [[i["name"], f"{_a(i['actual'])}{i.get('unit', '')}", f"{_a(i['target'])}{i.get('unit', '')}", f"{_ach(i) * 100:.0f}%"] for i in d["items"]]
    elif t == "bump":
        head = ["항목"] + d["x"]; rows = [[s_["name"]] + [f"{r}위" for r in s_["ranks"]] for s_ in d["series"]]
    else:
        head = [o.get("row_label", "지역"), f"{m} ({u})" if u else m]; rows = [[a, b] for a, b in sorted(d["values"].items(), key=lambda r: -r[1])]
    if t in UNC_TYPES:                                                 # 구간·확률·표본·상태 열 (값이 있는 열만)
        M = item_meta(ch); has = lambda f: any(x[f] is not None for x in M.values())
        cols = [(lab, f) for lab, f in (("구간" if t != "quadrant" else f"구간({o.get('y_label', 'y')})", "lo"), ("확률", "p"), ("표본", "n"), ("상태", "status")) if has(f)]
        cell = {"lo": lambda x: "—" if x["lo"] is None else f"{_a(x['lo'])}~{_a(x['hi'])}", "p": lambda x: "—" if x["p"] is None else f"{x['p']:.2f}",
                "n": lambda x: "—" if x["n"] is None else _a(x["n"]), "status": lambda x: STATUS.get(x["status"], "")}
        head = head + [c[0] for c in cols]; rows = [r + [cell[f](M[r[0]]) for _, f in cols] for r in rows]
    return {"head": head, "rows": rows}


# ---------------------------------------------------------------- 제목 폭 점검 (장표 한 줄 = 32px 기준 약 49단위, 여유 포함 46)
TITLE_LIMIT = 46


def title_width(text):
    """한글 1.0, 영문·숫자 0.55, 공백 0.3, 기타 기호 0.6 단위로 폭을 어림한다."""
    w = 0.0
    for ch in text:
        if "가" <= ch <= "힣" or "぀" <= ch <= "ヿ" or "一" <= ch <= "鿿": w += 1.0
        elif ch == " ": w += 0.3
        elif ch.isalnum(): w += 0.55
        else: w += 0.6
    return w


# ---------------------------------------------------------------- 해석
def resolve(spec, lenient=False):
    warnings, charts, seen = [], [], set()
    by_id = {c["id"]: c for c in spec["charts"] if "id" in c}
    for src in spec["charts"]:
        ch = json.loads(json.dumps(src, ensure_ascii=False))
        if "data_from" in ch: ch["data"] = json.loads(json.dumps(by_id[ch["data_from"]]["data"]))      # 같은 데이터를 다른 형태로
        validate(ch); cid = ch["id"]
        _need(cid not in seen, cid, "id가 중복됩니다"); seen.add(cid)
        o = ch.setdefault("options", {}); _resolve_ref(ch); warnings += [f"[{cid}] {w}" for w in validate_unc(ch)]; der = derive(ch)
        n = o.get("note")
        if n and n.get("i") == "last": n["i"] = len(ch["data"]["x"]) - 1
        ctx = {**der, "unit": o.get("unit", ""), "metric": o.get("metric", "")}
        for k in ("title", "sub", "eyebrow"):
            if k in ch: ch[k] = render(ch[k], ctx, f"[{cid}].{k}")
        ch["options"] = render_deep(o, ctx, f"[{cid}].options")
        if ch["type"] == "line" and "options" in ch and "ref" not in ch["options"]: pass
        for k in ch.get("checks", []):
            ok, msg = run_check(ch, k)
            if not ok:
                if lenient: warnings.append(f"[{cid}] 주장 불일치: {msg}")
                else: raise SpecError(f"[{cid}] 제목의 주장이 데이터와 어긋납니다 — {msg}")
        tw = title_width(ch["title"])
        if tw > TITLE_LIMIT: warnings.append(f"[{cid}] 제목이 길어 두 줄로 넘어갑니다 (폭 {tw:.0f} > {TITLE_LIMIT}): {ch['title']}")
        ch["derived"] = {k: v for k, v in der.items()}; ch["table"] = make_table(ch)
        charts.append(ch)
    return {"version": spec.get("version", 1), "meta": spec.get("meta", {}), "charts": charts, "warnings": warnings}


def main(argv):
    lenient = "--lenient" in argv; strict = "--strict" in argv; args = [a for a in argv if not a.startswith("--")]
    src = pathlib.Path(args[0]) if args else ROOT / "spec" / "charts.json"; dst = pathlib.Path(args[1]) if len(args) > 1 else ROOT / "data" / "charts.resolved.json"
    try: res = resolve(json.loads(src.read_text(encoding="utf8")), lenient)
    except SpecError as e: print("스펙 오류:", e, file=sys.stderr); sys.exit(2)
    dst.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf8")
    print(f"resolved {len(res['charts'])} charts -> {dst}")
    for w in res["warnings"]: print("경고:", w)
    if strict and res["warnings"]: sys.exit(3)


if __name__ == "__main__":
    main(sys.argv[1:])
