#!/usr/bin/env python3
"""수집한 커뮤니티 글(JSONL)을 분석용으로 정제한다.

입력 한 줄 예:
{"site":"fmkorea","id":"123","url":"https://...","title":"...","body":"...",
 "comments":[{"text":"...","recs":3}],"date":"2026-11-01","recs":10,"cmt_cnt":4,
 "author":"닉네임"}

처리: 작성자류 필드 제거, 개인정보 형태 마스킹, 제목 기준 중복 제거,
키워드 필터, 최소 길이 필터, 사이트별 건수 요약(stderr).
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter

DROP_KEYS = {"author", "nick", "nickname", "writer", "user", "user_id", "uid", "profile"}
PATTERNS = [
    (re.compile(r"\b01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}\b"), "[전화]"),
    (re.compile(r"\b0\d{1,2}[-.\s]\d{3,4}[-.\s]\d{4}\b"), "[전화]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[이메일]"),
    (re.compile(r"\b\d{6}[-\s]?[1-4]\d{6}\b"), "[주민번호]"),
]


def scrub(text):
    if not isinstance(text, str):
        return text
    for pat, repl in PATTERNS:
        text = pat.sub(repl, text)
    return text


def clean_record(rec):
    out = {k: v for k, v in rec.items() if k.lower() not in DROP_KEYS}
    for k in ("title", "body"):
        if k in out:
            out[k] = scrub(out[k])
    comments = []
    for c in out.get("comments") or []:
        if isinstance(c, dict):
            c = {k: v for k, v in c.items() if k.lower() not in DROP_KEYS}
            c["text"] = scrub(c.get("text", ""))
            comments.append(c)
        elif isinstance(c, str):
            comments.append({"text": scrub(c)})
    if "comments" in out:
        out["comments"] = comments
    return out


def norm_title(t):
    return re.sub(r"[\W_]+", "", (t or "").lower())


def full_text(rec):
    parts = [rec.get("title", ""), rec.get("body", "")]
    parts += [c.get("text", "") for c in rec.get("comments", [])]
    return " ".join(p for p in parts if p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--keywords", default="", help="쉼표로 구분. 하나라도 포함된 글만 남김")
    ap.add_argument("--min-len", type=int, default=0, help="제목+본문 최소 글자 수")
    args = ap.parse_args()

    kws = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]
    seen, kept, dropped = set(), [], Counter()
    with open(args.src, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                dropped["invalid_json"] += 1
                continue
            rec = clean_record(rec)
            key = hashlib.md5(norm_title(rec.get("title")).encode()).hexdigest()
            if not norm_title(rec.get("title")) or key in seen:
                dropped["duplicate_or_empty_title"] += 1
                continue
            text = full_text(rec)
            if kws and not any(k in text.lower() for k in kws):
                dropped["keyword_miss"] += 1
                continue
            if len((rec.get("title", "") + rec.get("body", ""))) < args.min_len:
                dropped["too_short"] += 1
                continue
            seen.add(key)
            kept.append(rec)

    with open(args.dst, "w", encoding="utf-8") as f:
        for rec in kept:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    by_site = Counter(r.get("site", "?") for r in kept)
    print(f"kept={len(kept)} dropped={dict(dropped)} by_site={dict(by_site)}", file=sys.stderr)


if __name__ == "__main__":
    main()
