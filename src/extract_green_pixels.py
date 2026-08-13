"""Extract green-marked answers by rendering PDF pages (for image-based greens)."""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from extract_green_answers import meta_from_name, update_django_db  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NUM_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}
Q_RE = re.compile(r"Q\.?\s*(\d+)\b")
OPT_RE = re.compile(r"^([1-4])[\.\)]\s*")


def green_score(pix: pymupdf.Pixmap, rect: pymupdf.Rect, mat: pymupdf.Matrix) -> int:
    """Count green-ish pixels inside rect (page coords -> pixmap)."""
    x0 = max(0, int(rect.x0 * mat.a))
    y0 = max(0, int(rect.y0 * mat.d))
    x1 = min(pix.width, int(rect.x1 * mat.a))
    y1 = min(pix.height, int(rect.y1 * mat.d))
    if x1 <= x0 or y1 <= y0:
        return 0
    score = 0
    # expand a bit horizontally to catch green option text
    x0 = max(0, x0 - 5)
    x1 = min(pix.width, x1 + 120)
    y0 = max(0, y0 - 2)
    y1 = min(pix.height, y1 + 14)
    for y in range(y0, y1, 1):
        for x in range(x0, x1, 1):
            r, g, b = pix.pixel(x, y)
            if g >= 90 and g > r + 20 and g > b + 20:
                score += 1
    return score


def extract_pixel_answers(path: Path) -> dict[int, str]:
    doc = pymupdf.open(path)
    mat = pymupdf.Matrix(1.8, 1.8)
    answers: dict[int, str] = {}
    global_q = 0
    for pi in range(doc.page_count):
        page = doc[pi]
        words = page.get_text("words")  # x0,y0,x1,y1,word,...
        # Build line-ish option candidates: words matching 1. 2. 3. 4.
        opts = []
        qs = []
        for w in words:
            text = w[4]
            if Q_RE.match(text) or (text.startswith("Q.") and any(ch.isdigit() for ch in text)):
                m = re.search(r"(\d+)", text)
                if m:
                    qs.append((w[1], int(m.group(1)), pymupdf.Rect(w[0], w[1], w[2], w[3])))
            if OPT_RE.match(text) or re.match(r"^[1-4]\.$", text):
                m = re.match(r"^([1-4])", text)
                if m:
                    opts.append((w[1], NUM_TO_LETTER[m.group(1)], pymupdf.Rect(w[0], w[1], w[2], w[3])))

        if not opts:
            continue
        pix = page.get_pixmap(matrix=mat, alpha=False)

        # Group options into question blocks by y gaps / Q markers
        # Simpler: walk Q markers in order; for each Q take next 4 option markers below it
        qs_sorted = sorted(qs, key=lambda t: t[0])
        opts_sorted = sorted(opts, key=lambda t: t[0])
        if qs_sorted:
            for qi, (qy, _local, _qr) in enumerate(qs_sorted):
                y_end = qs_sorted[qi + 1][0] - 1 if qi + 1 < len(qs_sorted) else page.rect.y1
                block_opts = [o for o in opts_sorted if qy <= o[0] < y_end]
                # keep first occurrence of A-D
                seen = {}
                for oy, letter, rect in block_opts:
                    if letter not in seen:
                        seen[letter] = rect
                if len(seen) < 2:
                    continue
                scores = {L: green_score(pix, rect, mat) for L, rect in seen.items()}
                best = max(scores, key=scores.get)
                if scores[best] < 8:
                    continue
                global_q += 1
                if global_q <= 100:
                    answers[global_q] = best
        else:
            # no Q markers: every 4 options = one question
            i = 0
            while i + 3 < len(opts_sorted) and global_q < 100:
                chunk = opts_sorted[i : i + 8]
                # take unique letters in order
                seen = {}
                for oy, letter, rect in chunk:
                    if letter not in seen:
                        seen[letter] = rect
                    if len(seen) == 4:
                        break
                if len(seen) == 4:
                    scores = {L: green_score(pix, rect, mat) for L, rect in seen.items()}
                    best = max(scores, key=scores.get)
                    if scores[best] >= 8:
                        global_q += 1
                        answers[global_q] = best
                    i += 4
                else:
                    i += 1
    return answers


def main() -> None:
    # Focus on 2023 shifts still missing answers
    con = sqlite3.connect(ROOT / "web" / "db.sqlite3")
    need = {
        (d, s)
        for d, s, tot, ans in con.execute(
            "select exam_date, shift, count(1), sum(case when answer!='' then 1 else 0 end) "
            "from prep_question where year='2023' group by exam_date, shift"
        )
        if ans < tot * 0.5
    }
    con.close()
    print("need shifts", sorted(need))

    roots = [
        ROOT / "data" / "raw" / "keys" / "result91_2023",
        ROOT / "data" / "raw" / "papers",
    ]
    pairs = []
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.glob("*.pdf")):
            if "2023" not in path.name and "2023" not in str(path):
                continue
            if "Hindi" in path.name:
                continue
            year, exam_date, shift = meta_from_name(path.name)
            if (exam_date, shift) not in need:
                continue
            print("pixel-extract", path.name[:60], exam_date, shift, "...")
            try:
                ans = extract_pixel_answers(path)
            except Exception as e:
                print("  fail", e)
                continue
            print("  ->", len(ans))
            for q, a in ans.items():
                pairs.append((exam_date, shift, q, a))

    updated, missing = update_django_db(pairs)
    con = sqlite3.connect(ROOT / "web" / "db.sqlite3")
    print("updated", updated, "missing", missing)
    print(
        con.execute(
            "select year, sum(case when answer!='' then 1 else 0 end), count(1) "
            "from prep_question group by year order by year"
        ).fetchall()
    )


if __name__ == "__main__":
    # quick self-test one file
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        p = next((ROOT / "data/raw/keys/result91_2023").glob("*17.07.2023_9.00*"))
        a = extract_pixel_answers(p)
        print("test", p.name, len(a), list(a.items())[:10])
    else:
        main()
