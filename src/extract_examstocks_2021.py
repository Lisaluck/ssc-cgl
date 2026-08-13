"""Split/extract SSC CGL 2021 (held Apr 2022) examstocks 21-set compilation."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from classify import classify_question  # noqa: E402
from extract import NUM_TO_LETTER, LETTER_NORM, make_solution, subject_for_global_index  # noqa: E402

PDF = ROOT / "data" / "raw" / "keys" / "ssc_cgl_2021_english.pdf"
OUT = ROOT / "data" / "extracted" / "2021_examstocks_all.jsonl"

DATE_RE = re.compile(
    r"Exam Date\s*\n?\s*(\d{2}/\d{2}/\d{4})", re.I
)
TIME_RE = re.compile(
    r"Exam Time\s*\n?\s*([0-9:]+\s*(?:AM|PM)\s*-\s*[0-9:]+\s*(?:AM|PM))", re.I
)


def shift_from_time(t: str) -> str:
    t = t.upper().replace(" ", "")
    if t.startswith("9:00") or t.startswith("09:00"):
        return "1"
    if t.startswith("12:30") or t.startswith("11:45") or t.startswith("1:00"):
        return "2"
    if t.startswith("3:00") or t.startswith("15:00") or t.startswith("4:00"):
        return "3"
    return "1"


def extract_shift(text: str, meta: dict, source: str) -> list[dict]:
    # Q may be alone on a line or followed by stem on same line; sections renumber 1-25.
    matches = list(re.finditer(r"(?m)^Q\.(\d+)\s*", text))
    rows = []
    for i, m in enumerate(matches):
        local_no = int(m.group(1))
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        stem_end = re.search(r"(?m)^Ans\s*$|^Ans\s*\n|^Ans\b", body)
        if not stem_end:
            continue
        stem = re.sub(r"\s+", " ", body[: stem_end.start()]).strip()
        after = body[stem_end.end() :]
        opts = {}
        for om in re.finditer(
            r"(?m)^([1-4])\.\s*(.+?)(?=(?:^[1-4]\.\s)|(?:^Question ID)|^Status|^Chosen|\Z)",
            after,
            flags=re.S,
        ):
            val = re.sub(r"\s+", " ", om.group(2)).strip()
            val = re.split(r"\bQuestion ID\b", val)[0].strip()
            opts[NUM_TO_LETTER[om.group(1)]] = val
        ans = None
        cm = re.search(r"Correct\s*Answer\s*[:\-]?\s*([1-4A-D])", body, re.I)
        if cm:
            a = cm.group(1).upper()
            ans = NUM_TO_LETTER.get(a, a if a in "ABCD" else None)
        # provisional; renumbered below by order
        q_no = i + 1
        subject = subject_for_global_index(q_no) if q_no <= 100 else "reasoning"
        rec = {
            "year": "2021",
            "exam_date": meta["exam_date"],
            "shift": meta["shift"],
            "shift_time": meta["shift_time"],
            "q_no": q_no,
            "local_q_no": local_no,
            "subject": subject,
            "stem": stem,
            "options": {
                "A": opts.get("A", ""),
                "B": opts.get("B", ""),
                "C": opts.get("C", ""),
                "D": opts.get("D", ""),
            },
            "answer": ans,
            "source_file": source,
        }
        rec = classify_question(rec)
        rec["solution"] = make_solution(rec)
        rec["id"] = f"{meta['exam_date']}_S{meta['shift']}_Q{q_no:03d}"
        rows.append(rec)

    # Keep first ~100 in order (4 sections × 25); drop footer junk.
    if len(rows) > 100:
        rows = rows[:100]
    for idx, rec in enumerate(rows, start=1):
        rec["q_no"] = idx
        rec["subject"] = subject_for_global_index(idx)
        rec["id"] = f"{meta['exam_date']}_S{meta['shift']}_Q{idx:03d}"
        rec2 = classify_question(rec)
        rec["topic"] = rec2["topic"]
        rec["confidence"] = rec2["confidence"]
        rec["solution"] = make_solution(rec)
    return rows


def main() -> None:
    doc = pymupdf.open(PDF)
    # Build page texts
    pages = [doc[i].get_text() for i in range(doc.page_count)]
    # Find shift starts by Exam Date + Exam Time markers
    starts = []
    for i, t in enumerate(pages):
        if "Exam Date" in t and "Exam Time" in t and "Section : General Intelligence" in t:
            dm = DATE_RE.search(t)
            tm = TIME_RE.search(t)
            if not dm or not tm:
                # sometimes order reversed in layout
                dm = re.search(r"(\d{2}/\d{2}/\d{4})", t)
                tm = re.search(
                    r"([0-9]{1,2}:[0-9]{2}\s*(?:AM|PM)\s*-\s*[0-9]{1,2}:[0-9]{2}\s*(?:AM|PM))",
                    t,
                    re.I,
                )
            if dm and tm:
                starts.append((i, dm.group(1), tm.group(1)))

    print("shift starts found", len(starts))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with_ans = 0
    with OUT.open("w", encoding="utf-8") as f:
        for idx, (pi, date, time) in enumerate(starts):
            end = starts[idx + 1][0] if idx + 1 < len(starts) else len(pages)
            blob = "\n".join(pages[pi:end])
            # normalize date to ISO-like used elsewhere
            d, m, y = date.split("/")
            exam_date = f"{y}-{m}-{d}"
            meta = {
                "exam_date": exam_date,
                "shift": shift_from_time(time),
                "shift_time": time.strip(),
            }
            rows = extract_shift(blob, meta, PDF.name)
            print(f"{exam_date} S{meta['shift']} pages {pi}-{end-1} -> {len(rows)} Q ans={sum(1 for r in rows if r.get('answer'))}")
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                total += 1
                if r.get("answer"):
                    with_ans += 1
    print("TOTAL", total, "with_ans", with_ans, "->", OUT)


if __name__ == "__main__":
    main()
