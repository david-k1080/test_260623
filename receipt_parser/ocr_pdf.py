#!/usr/bin/env python3
"""스캔 PDF(A4 가로, 영수증 3열 타일) → 열 단위 OCR 텍스트.

영수증이 페이지 경계에서 잘려 '같은 열의 다음 페이지 위쪽'에서 이어지므로,
페이지를 3개 열로 잘라 OCR한 뒤 열별로 페이지 순서대로 이어붙인다.

사용법: python3 -I ocr_pdf.py <pdf> <출력폴더> [첫페이지 끝페이지]
출력:   <출력폴더>/col{1,2,3}_p{NNN}.txt, crops/col{c}_p{NNN}.png, stream_col{c}.txt
필요:   poppler(pdftoppm), tesseract(+kor), numpy, Pillow
"""
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

DPI = 300
FOOTER = 0.955      # 이 비율 아래는 스캔 출처 문구(직원 정보 포함) → 잘라서 버림
WINDOWS = ((0.30, 0.375), (0.58, 0.655))   # 열 경계를 찾을 x 범위(페이지 폭 비율)


def find_cut(ink, lo, hi):
    """lo~hi 범위에서 잉크가 없는 가장 긴 구간의 중앙(없으면 잉크 최소 지점)."""
    seg = ink[lo:hi]
    blank = seg <= max(2, int(seg.max() * 0.01))
    best, run_start, best_len = None, None, 0
    for i, b in enumerate(list(blank) + [False]):
        if b and run_start is None:
            run_start = i
        elif not b and run_start is not None:
            if i - run_start > best_len:
                best, best_len = (run_start + i) // 2, i - run_start
            run_start = None
    return lo + (best if best is not None else int(seg.argmin()))


def process(args):
    pdf, out, page = args
    out = Path(out)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-f", str(page), "-l", str(page),
                        "-png", pdf, f"{td}/p"], check=True)
        png = next(Path(td).glob("p*.png"))
        img = Image.open(png).convert("L")
    w, h = img.size
    img = img.crop((0, 0, w, int(h * FOOTER)))
    dark = np.asarray(img) < 150
    ink = dark.sum(axis=0)
    cuts = [0] + [find_cut(ink, int(w * a), int(w * b)) for a, b in WINDOWS] + [w]
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    res = []
    for c in range(3):
        x0, x1 = cuts[c], cuts[c + 1]
        if dark[:, x0:x1].sum() < 300:      # 빈 열
            continue
        ys = np.where(dark[:, x0:x1].sum(axis=1) > 0)[0]
        crop = img.crop((x0, max(0, ys[0] - 20), x1, min(img.size[1], ys[-1] + 20)))
        (out / "crops").mkdir(parents=True, exist_ok=True)
        name = f"col{c + 1}_p{page:03d}"
        crop.save(out / "crops" / f"{name}.png")
        txt = subprocess.run(
            ["tesseract", str(out / "crops" / f"{name}.png"), "-", "-l", "kor+eng", "--psm", "6",
             "-c", "preserve_interword_spaces=1"],
            capture_output=True, text=True, env=env).stdout
        (out / f"{name}.txt").write_text(txt, encoding="utf-8")
        res.append(name)
    return page, res


def main(pdf, out, first=None, last=None):
    Path(out).mkdir(parents=True, exist_ok=True)
    n = int(subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
            .split("Pages:")[1].split()[0])
    pages = range(first or 1, (last or n) + 1)
    with Pool(4) as p:
        for page, res in p.imap_unordered(process, [(pdf, out, pg) for pg in pages]):
            print(f"page {page}: {', '.join(res) or '(빈 페이지)'}", flush=True)
    for c in (1, 2, 3):   # 열별 스트림으로 이어붙이기(페이지 순서)
        parts = [f.read_text(encoding="utf-8") for f in sorted(Path(out).glob(f"col{c}_p*.txt"))]
        (Path(out) / f"stream_col{c}.txt").write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    a = sys.argv
    main(a[1], a[2], *(int(x) for x in a[3:5]))
