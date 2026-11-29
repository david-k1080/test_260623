#!/usr/bin/env python3
"""YouTube 자막 수집기 (사용자 PC에서 실행).

사용법:
  pip install -U yt-dlp
  python collect_transcripts.py --urls urls.txt
  python collect_transcripts.py --search "클로드 스킬 만들기" --limit 5
  python collect_transcripts.py --url https://youtu.be/XXXX

결과: video-notes/transcripts/<video_id>.md  (메타데이터 + 약 30초 단위 자막)
자막이 없는 영상은 건너뛰고 report에 남깁니다.
"""
import argparse, json, re, sys
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    sys.exit("yt-dlp가 필요합니다: pip install -U yt-dlp")

OUT = Path(__file__).resolve().parents[4] / "video-notes" / "transcripts"
LANGS = ["ko", "ko-KR", "en", "en-US"]


def vtt_to_chunks(vtt: str, window=30):
    """VTT를 중복 제거 후 window초 단위 (시작초, 텍스트) 목록으로 변환."""
    chunks, last, cur_t, buf = [], "", None, []
    for block in re.split(r"\n\s*\n", vtt):
        lines = [l for l in block.strip().splitlines() if l.strip()]
        ts = next((l for l in lines if "-->" in l), None)
        if not ts:
            continue
        h, m, s = re.match(r"(?:(\d+):)?(\d+):([\d.]+)", ts.split("-->")[0].strip()).groups()
        t = int(h or 0) * 3600 + int(m) * 60 + float(s)
        text = " ".join(lines[lines.index(ts) + 1:])
        text = re.sub(r"<[^>]+>", "", text).strip()
        if not text or text == last:
            continue
        last = text
        if cur_t is None or t - cur_t >= window:
            if buf:
                chunks.append((cur_t, " ".join(buf)))
            cur_t, buf = t, []
        buf.append(text)
    if buf:
        chunks.append((cur_t, " ".join(buf)))
    return chunks


def fmt(t):
    t = int(t)
    return f"{t//3600}:{t%3600//60:02d}:{t%60:02d}" if t >= 3600 else f"{t//60}:{t%60:02d}"


def collect(target, tmp):
    opts = {
        "skip_download": True, "writesubtitles": True, "writeautomaticsub": True,
        "subtitleslangs": LANGS, "subtitlesformat": "vtt",
        "outtmpl": str(tmp / "%(id)s.%(ext)s"), "quiet": True, "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(target, download=True)
    entries = info["entries"] if "entries" in info else [info]
    results = []
    for e in filter(None, entries):
        vid = e["id"]
        vtts = sorted(tmp.glob(f"{vid}.*.vtt"))
        if not vtts:
            results.append({"id": vid, "title": e.get("title"), "status": "자막 없음"})
            continue
        # 수동 자막(ko) 우선
        vtt = next((v for v in vtts if ".ko" in v.name), vtts[0])
        chunks = vtt_to_chunks(vtt.read_text(encoding="utf8"))
        head = [
            "---", f"id: {vid}", f"title: {json.dumps(e.get('title'), ensure_ascii=False)}",
            f"channel: {json.dumps(e.get('channel'), ensure_ascii=False)}",
            f"url: https://youtu.be/{vid}", f"duration_sec: {e.get('duration')}",
            f"upload_date: {e.get('upload_date')}", f"subtitle: {vtt.name}", "---", "",
            "## 설명란", "", e.get("description") or "", "",
        ]
        if e.get("chapters"):
            head += ["## 챕터", ""] + [f"- {fmt(c['start_time'])} {c['title']}" for c in e["chapters"]] + [""]
        body = ["## 자막", ""] + [f"[{fmt(t)}] {x}" for t, x in chunks]
        (OUT / f"{vid}.md").write_text("\n".join(head + body), encoding="utf8")
        results.append({"id": vid, "title": e.get("title"), "status": "ok"})
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append", default=[])
    ap.add_argument("--urls", help="URL이 줄마다 하나씩 적힌 파일")
    ap.add_argument("--search", help="검색 키워드")
    ap.add_argument("--limit", type=int, default=5)
    a = ap.parse_args()
    targets = list(a.url)
    if a.urls:
        targets += [l.strip() for l in Path(a.urls).read_text(encoding="utf8").splitlines() if l.strip() and not l.startswith("#")]
    if a.search:
        targets.append(f"ytsearch{a.limit}:{a.search}")
    if not targets:
        ap.error("--url, --urls, --search 중 하나는 필요합니다")
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / ".tmp"; tmp.mkdir(exist_ok=True)
    report = []
    for t in targets:
        try:
            report += collect(t, tmp)
        except Exception as ex:
            report.append({"id": t, "status": f"실패: {ex}"})
    for f in tmp.glob("*"):
        f.unlink()
    tmp.rmdir()
    (OUT.parent / "collect_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    for r in report:
        print(r["status"], "-", r.get("title") or r["id"])


if __name__ == "__main__":
    main()
