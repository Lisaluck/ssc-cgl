"""For image PDFs: find green rows, OCR option number, map to answers."""
from __future__ import annotations

import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from extract_green_answers import extract_from_pdf, meta_from_name, update_django_db  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
NUM_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}


def is_green_px(r, g, b) -> bool:
    # solid green text/mark OR light green highlight
    if g >= 90 and g > r + 20 and g > b + 20:
        return True
    if g >= 200 and r >= 180 and b >= 180 and g > r and g > b:
        return True
    if 80 <= g <= 220 and g > r + 15 and g > b + 10:
        return True
    return False


def ocr_image(path: Path) -> str:
    out = path.with_suffix("")
    subprocess.run(
        [TESS, str(path), str(out), "-l", "eng", "--psm", "6"],
        capture_output=True,
        check=False,
    )
    txt = Path(str(out) + ".txt")
    return txt.read_text(encoding="utf-8", errors="replace") if txt.exists() else ""


def extract_image_green(path: Path) -> dict[int, str]:
    doc = pymupdf.open(path)
    mat = pymupdf.Matrix(2.0, 2.0)
    answers: dict[int, str] = {}
    global_q = 0
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for pi in range(doc.page_count):
            page = doc[pi]
            pix = page.get_pixmap(matrix=mat, alpha=False)
            # row green density
            row_scores = []
            for y in range(pix.height):
                sc = 0
                for x in range(0, pix.width, 2):
                    r, g, b = pix.pixel(x, y)
                    if is_green_px(r, g, b):
                        sc += 1
                row_scores.append(sc)
            # bands where score high
            thr = max(8, int(0.02 * (pix.width / 2)))
            bands = []
            y = 0
            while y < pix.height:
                if row_scores[y] >= thr:
                    y0 = y
                    while y < pix.height and row_scores[y] >= thr // 2:
                        y += 1
                    y1 = y
                    if y1 - y0 >= 3:
                        bands.append((y0, y1))
                else:
                    y += 1
            # OCR each band's left portion for option digit
            for bi, (y0, y1) in enumerate(bands):
                yy0 = max(0, y0 - 6)
                yy1 = min(pix.height, y1 + 6)
                # page-space clip from pixmap coords
                clip = pymupdf.Rect(
                    0,
                    yy0 / mat.d,
                    page.rect.width,
                    yy1 / mat.d,
                )
                sub = page.get_pixmap(matrix=mat, clip=clip, alpha=False)
                img = td / f"p{pi}_{bi}.png"
                sub.save(str(img))
                text = ocr_image(img)
                m = re.search(r"(?m)^\s*([1-4])[\.\)\s]", text) or re.search(
                    r"\b([1-4])[\.\)]", text
                )
                if not m:
                    continue
                global_q += 1
                if global_q <= 100:
                    answers[global_q] = NUM_TO_LETTER[m.group(1)]
    return answers


def main() -> None:
    con = sqlite3.connect(ROOT / "web" / "db.sqlite3")
    need = {
        (d, str(s))
        for d, s, tot, ans in con.execute(
            "select exam_date, shift, count(1), sum(case when answer!='' then 1 else 0 end) "
            "from prep_question where year='2023' group by exam_date, shift"
        )
        if (ans or 0) < (tot or 0) * 0.5
    }
    con.close()
    print("need", sorted(need))

    # Prefer Result91 downloads (green marked); fall back to local papers
    roots = [ROOT / "data/raw/keys/result91_2023"]
    pairs = []
    done_shifts = set()
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.glob("*.pdf")):
            if "Hindi" in path.name or "2023" not in path.name:
                continue
            _, exam_date, shift = meta_from_name(path.name)
            key = (exam_date, str(shift))
            if key not in need or key in done_shifts:
                continue
            ans = extract_from_pdf(path)
            method = "text"
            if len(ans) < 40:
                print("OCR-green", path.name[:55], exam_date, shift, flush=True)
                ans = extract_image_green(path)
                method = "ocr"
            print(f"  {method} -> {len(ans)}", flush=True)
            if len(ans) >= 40:
                done_shifts.add(key)
            for q, a in ans.items():
                pairs.append((exam_date, shift, q, a))

    u, m = update_django_db(pairs)
    print("updated", u, "missing", m)
    con = sqlite3.connect(ROOT / "web" / "db.sqlite3")
    print(
        con.execute(
            "select year, sum(case when answer!='' then 1 else 0 end), count(1) "
            "from prep_question group by year order by year"
        ).fetchall()
    )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        p = next((ROOT / "data/raw/keys/result91_2023").glob("*17.07.2023_9.00*"))
        a = extract_image_green(p)
        print(p.name, len(a), list(a.items())[:15])
    else:
        main()
