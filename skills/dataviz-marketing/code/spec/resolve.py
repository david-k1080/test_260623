"""차트 스펙 해석기: 검증 → 파생 지표 → 제목 템플릿 치환 → 주장 검증(checks) → 표 생성.

한 스펙(charts.json)이 HTML·PPT·엑셀을 모두 구동한다. 제목·부제·주석의 숫자는 {{자리표시자}}로 쓰면 데이터에서 계산되어
데이터와 어긋나지 않는다. "연령이 오를수록 …" 같은 주장은 checks로 적어 두면 데이터와 대조하고, 어긋나면 빌드를 멈춘다.

  python3 resolve.py [입력.json] [출력.json] [--lenient] [--strict]   (--lenient: 주장 불일치를 경고로, --strict: 경고가 있으면 실패)     # 기본: spec/charts.json → data/charts.resolved.json

자리표시자 문법:  {{키}}  {{키:서식}}  {{키@조사}}  {{키:서식@조사}}
  서식: pct0 pct1 spct0(부호 포함 %) n x1 floor1 ko(만/억) raw      조사: 이/가 은/는 을/를 와/과 으로/로
"""
import json, math, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TYPES = {"line", "heatmap", "bubbles", "bars", "funnel", "donut", "treemap", "tree", "map"}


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
    "n": lambda v: f"{v:,.0f}", "x1": lambda v: f"{v:.1f}x", "floor1": lambda v: f"{math.floor(v * 10 + 1e-9) / 10:.1f}",
    "ko": _ko, "raw": lambda v: str(v),
}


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


# ---------------------------------------------------------------- 파생 지표
def _join(names): return "·".join(names)


def _flat_treemap(groups): return [(c[0], c[1]) for g in groups for c in g["children"]]


def derive(ch):
    t, d, o = ch["type"], ch["data"], ch.get("options", {})
    if t == "line":
        s = d["series"]; out = {"last_label": d["x"][-1], "s0_name": s[0]["name"], "s0_last": s[0]["values"][-1]}
        if len(s) > 1: out["yoy_last"] = s[0]["values"][-1] / s[1]["values"][-1] - 1
        b = o.get("band")
        if b: out.update(band_label=b["label"], band_from_label=d["x"][b["from"]], band_to_label=d["x"][b["to"]])
        return out
    if t in ("heatmap", "bubbles"):
        v = d["values"]; flat = [(v[i][j], i, j) for i in range(len(v)) for j in range(len(v[0]))]; mx = max(flat)
        return {"max_val": mx[0], "best_row": d["rows"][mx[1]], "best_col": d["cols"][mx[2]], "best_pair": f"{d['rows'][mx[1]]} × {d['cols'][mx[2]]}", "mean": sum(a for a, _, _ in flat) / len(flat)}
    if t == "bars":
        it = sorted(d["items"], key=lambda r: -r[1]); mean = sum(r[1] for r in it) / len(it)
        return {"mean": mean, "top1_name": it[0][0], "top1": it[0][1], "top2_join": _join([r[0] for r in it[:2]]), "top2_min_ratio": it[1][1] / mean, "bottom3_join": _join([r[0] for r in it[-3:]]), "n": len(it)}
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
    return {}


# ---------------------------------------------------------------- 주장 검증 (checks)
def run_check(ch, k):
    t, d, kind = ch["type"], ch["data"], k["kind"]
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
    raise SpecError(f"[{ch['id']}] 알 수 없는 check kind '{kind}'")


# ---------------------------------------------------------------- 표 (접근성 트윈·엑셀 공통)
def make_table(ch):
    t, d, o = ch["type"], ch["data"], ch.get("options", {})
    u = o.get("unit", ""); m = o.get("metric", "값")
    if t == "line":
        s = d["series"]; head = [o.get("x_label", "구분")] + [f"{x['name']}" + (f" ({u})" if u else "") for x in s] + (["증감"] if len(s) == 2 else [])
        rows = [[d["x"][i]] + [x["values"][i] for x in s] + ([f"{(s[0]['values'][i] / s[1]['values'][i] - 1) * 100:+.1f}%".replace("-", "−")] if len(s) == 2 else []) for i in range(len(d["x"]))]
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
    else:
        head = [o.get("row_label", "지역"), f"{m} ({u})" if u else m]; rows = [[a, b] for a, b in sorted(d["values"].items(), key=lambda r: -r[1])]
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
        o = ch.setdefault("options", {}); der = derive(ch)
        if o.get("ref", {}).get("auto") == "mean": o["ref"] = {"value": round(der["mean"], o.get("digits", 1)), "label": o["ref"].get("label", "평균 {{mean:x1}}")}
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
