"""Extract correct answers from SSC PDFs where the right option is green-colored."""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NUM_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}
Q_RE = re.compile(r"^Q\.?\s*(\d+)\b")
OPT_RE = re.compile(r"^([1-4])[\.\)]\s*")


def is_green(color) -> bool:
    if color is None:
        return False
    if isinstance(color, int):
        r = (color >> 16) & 255
        g = (color >> 8) & 255
        b = color & 255
    else:
        try:
            r, g, b = color[:3]
            if max(float(r), float(g), float(b)) <= 1.0:
                r, g, b = int(float(r) * 255), int(float(g) * 255), int(float(b) * 255)
            else:
                r, g, b = int(r), int(g), int(b)
        except Exception:
            return False
    return g >= 90 and g > r + 15 and g > b + 15


def extract_from_pdf(path: Path) -> dict[int, str]:
    """Return {global_q_no: 'A'|'B'|'C'|'D'} from green option text."""
    doc = pymupdf.open(path)
    # Collect events in reading order: (page, y, x, kind, payload)
    events = []
    for pi in range(doc.page_count):
        page = doc[pi]
        d = page.get_text("dict")
        for block in d.get("blocks", []):
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                text = "".join(s.get("text") or "" for s in spans).strip()
                if not text:
                    continue
                x0 = min(s["bbox"][0] for s in spans)
                y0 = min(s["bbox"][1] for s in spans)
                any_green = any(is_green(s.get("color")) for s in spans)
                qm = Q_RE.match(text)
                if qm:
                    events.append((pi, y0, x0, "Q", int(qm.group(1))))
                    continue
                om = OPT_RE.match(text)
                if om and any_green:
                    events.append((pi, y0, x0, "G", NUM_TO_LETTER[om.group(1)]))

    events.sort()
    # Map section-local Q numbers to global 1..100 by order of appearance
    answers: dict[int, str] = {}
    current_global = 0
    seen_local_cycle = 0
    last_local = 0
    for _pi, _y, _x, kind, payload in events:
        if kind == "Q":
            local = int(payload)
            if local == 1 and last_local >= 20:
                seen_local_cycle += 1
            last_local = local
            # Prefer sequential count of Q markers
            current_global += 1
            if current_global > 100:
                break
        elif kind == "G" and current_global > 0 and current_global <= 100:
            # first green option wins for this question
            answers.setdefault(current_global, payload)

    # Fallback: if too few Q markers, use green count only (skip)
    return answers


def meta_from_name(name: str) -> tuple[str, str, str]:
    """Best-effort exam_date, shift from filename."""
    # 09.09.2024 or 14.07.2023
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", name)
    if not m:
        m = re.search(r"(\d{2})-(\d{2})-(\d{4})", name)
    exam_date = ""
    if m:
        exam_date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    shift = ""
    # Prefer explicit Shift/S markers from our renamed files
    sm = re.search(r"(?:^|[_\-])S(\d)(?:[_\-]|$)", name) or re.search(
        r"Shift[_\- ]?(\d)", name, re.I
    )
    if sm:
        shift = sm.group(1)
    elif re.search(r"(?:^|[_\-])(?:9\.00|09\.00)|9:00\s*AM|09:00\s*AM", name, re.I):
        shift = "1"
    elif re.search(r"11\.45|12\.30|11:45|12:30", name, re.I):
        shift = "2"
    elif re.search(r"(?:^|[_\-])2\.30|2:30\s*PM|(?:^|[_\-])4\.00|04\.00\s*PM|4:00\s*PM", name, re.I):
        shift = "3"
    elif re.search(r"5\.15|5:15\s*PM", name, re.I):
        shift = "4"
    year = exam_date[:4] if exam_date else ""
    return year, exam_date, shift


def update_django_db(pairs: list[tuple[str, str, int, str]]) -> tuple[int, int]:
    """pairs: (exam_date, shift, q_no, answer)"""
    db = ROOT / "web" / "db.sqlite3"
    con = sqlite3.connect(db)
    cur = con.cursor()
    updated = 0
    missing = 0
    for exam_date, shift, q_no, ans in pairs:
        qid = f"{exam_date}_S{shift}_Q{q_no:03d}"
        row = cur.execute(
            "select id, answer from prep_question where qid=?", (qid,)
        ).fetchone()
        if not row:
            # try without leading zeros issues / shift variants
            row = cur.execute(
                "select id, answer from prep_question where exam_date=? and shift=? and q_no=?",
                (exam_date, str(shift), q_no),
            ).fetchone()
        if not row:
            missing += 1
            continue
        if row[1]:
            continue
        cur.execute(
            "update prep_question set answer=?, solution=? where id=?",
            (
                ans,
                f"Correct option ({ans}) from green-marked choice in the paper PDF. "
                "Cross-check with the official SSC final answer key when available.",
                row[0],
            ),
        )
        updated += 1
    con.commit()
    con.close()
    return updated, missing


def main() -> None:
    roots = [
        ROOT / "data" / "raw" / "papers",
        ROOT / "data" / "raw" / "probe_green",
        ROOT / "data" / "raw" / "probe",
        ROOT / "data" / "raw" / "keys" / "result91_2023",
    ]
    pdfs: list[Path] = []
    for r in roots:
        if r.exists():
            pdfs.extend(r.rglob("*.pdf"))
    # Prefer 2023/2024 English papers
    pdfs = sorted(
        {
            p.resolve()
            for p in pdfs
            if ("2023" in p.name or "2024" in p.name or "2023" in str(p) or "2024" in str(p))
            and "Hindi" not in p.name
        }
    )
    print("candidate pdfs", len(pdfs))
    out_jsonl = ROOT / "data" / "extracted" / "green_answers.jsonl"
    all_pairs = []
    with out_jsonl.open("w", encoding="utf-8") as f:
        for path in pdfs:
            year, exam_date, shift = meta_from_name(path.name)
            if not exam_date or not shift:
                # try parent folder names too
                y2, d2, s2 = meta_from_name(str(path))
                exam_date = exam_date or d2
                shift = shift or s2
                year = year or y2
            if not exam_date or not shift:
                print("skip meta", path.name[:70])
                continue
            try:
                ans_map = extract_from_pdf(path)
            except Exception as e:
                print("fail", path.name[:50], e)
                continue
            print(f"{exam_date} S{shift} <- {path.name[:55]} -> {len(ans_map)} answers")
            for q_no, ans in sorted(ans_map.items()):
                rec = {
                    "exam_date": exam_date,
                    "shift": shift,
                    "q_no": q_no,
                    "answer": ans,
                    "source_file": path.name,
                    "year": year,
                }
                f.write(json.dumps(rec) + "\n")
                all_pairs.append((exam_date, shift, q_no, ans))

    updated, missing = update_django_db(all_pairs)
    con = sqlite3.connect(ROOT / "web" / "db.sqlite3")
    by_year = con.execute(
        "select year, sum(case when answer!='' then 1 else 0 end), count(1) "
        "from prep_question group by year order by year"
    ).fetchall()
    con.close()
    print("DB updated", updated, "missing qid", missing)
    print("coverage", by_year)


if __name__ == "__main__":
    main()
