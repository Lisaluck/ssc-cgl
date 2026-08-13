"""Extract questions/options/answers from Adda247 SSC CGL Tier-1 PDFs (2024+2025 formats)."""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

import pymupdf
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from classify import classify_question  # noqa: E402

PAPERS_DIR = ROOT / "data" / "raw" / "papers"
EXTRACT_DIR = ROOT / "data" / "extracted"
DB_PATH = ROOT / "data" / "db" / "questions.sqlite"
TAXONOMY = yaml.safe_load((ROOT / "taxonomy.yaml").read_text(encoding="utf-8"))
SHIFT_TIMES = TAXONOMY.get("shift_times", {})

SECTION_MAP = [
    (re.compile(r"General Intelligence and Reasoning", re.I), "reasoning"),
    (re.compile(r"General Awareness", re.I), "ga"),
    (re.compile(r"Quantitative Aptitude", re.I), "quant"),
    (re.compile(r"English Comprehension", re.I), "english"),
]

NUM_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}
LETTER_NORM = {"a": "A", "b": "B", "c": "C", "d": "D", "A": "A", "B": "B", "C": "C", "D": "D"}


def pdf_text(path: Path) -> str:
    doc = pymupdf.open(path)
    parts = [page.get_text("text") for page in doc]
    doc.close()
    text = "\n".join(parts)
    text = text.replace("\xa0", " ").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text


def parse_meta_from_name(path: Path) -> dict:
    name = path.name
    m = re.search(r"(202[1-5])-(\d{2})-(\d{2})_S([1-4])", name)
    if m:
        year, mo, day, shift = m.groups()
        # Prefer embedded clock time from 2024 filenames if present
        t = ""
        tm = re.search(
            r"(\d{1,2}\.\d{2}-[AP]M)-(\d{1,2}\.\d{2}-[AP]M)", name, re.I
        )
        if tm:
            t = f"{tm.group(1).replace('.', ':')} – {tm.group(2).replace('.', ':')}"
        else:
            t = SHIFT_TIMES.get(shift, "")
        return {
            "year": year,
            "exam_date": f"{year}-{mo}-{day}",
            "shift": shift,
            "shift_time": t or SHIFT_TIMES.get(shift, ""),
        }
    return {"year": "", "exam_date": "", "shift": "", "shift_time": ""}


def detect_format(text: str) -> str:
    if re.search(r"Q\.\d+\s*\n", text) and re.search(r"^Ans\s*$", text, re.M):
        return "ssc_official"
    if re.search(r"Q\d+\.\s", text) and re.search(r"\([a-dA-D]\)", text):
        return "similar_abcd"
    return "unknown"


def subject_for_global_index(i: int) -> str:
    if i <= 25:
        return "reasoning"
    if i <= 50:
        return "ga"
    if i <= 75:
        return "quant"
    return "english"


def make_solution(rec: dict) -> str:
    ans = (rec.get("answer") or "").strip().upper()
    topic = rec.get("topic") or "this topic"
    subject = rec.get("subject") or ""
    opt = (rec.get("options") or {}).get(ans, "") if ans else ""
    if ans:
        head = f"Correct option: ({ans})" + (f" {opt}." if opt else ".")
    else:
        head = (
            "Answer: not printed in this source PDF (candidate response sheet). "
            "Verify with SSC final answer key for this shift."
        )
    if subject == "quant":
        return (
            head
            + f" Approach ({topic}): note the given data, apply the correct formula, "
            f"compute carefully, and match the closest option."
        )
    if subject == "reasoning":
        return (
            head
            + f" Approach ({topic}): identify the pattern/rule and eliminate options that break it."
        )
    if subject == "english":
        return (
            head
            + f" Approach ({topic}): use grammar/vocabulary rules; choose the option that fits meaning and structure."
        )
    return head + f" Approach ({topic}): recall the relevant static/current GK fact and match the option."


def extract_ssc_official(text: str, meta: dict, source: str) -> list[dict]:
    """2024-style: Q.n ... Ans / 1. 2. 3. 4. ; sections restart 1-25."""
    # Split by section markers; keep order of appearance
    parts = re.split(r"(Section\s*:\s*[^\n]+)", text, flags=re.I)
    blocks: list[tuple[str, str]] = []
    current_subj = "reasoning"
    for part in parts:
        if not part:
            continue
        for pat, subj in SECTION_MAP:
            if pat.search(part) and part.lower().startswith("section"):
                current_subj = subj
                break
        else:
            blocks.append((current_subj, part))

    # If sections not found cleanly, fall back to whole text as reasoning then sequential
    if sum(len(b[1]) for b in blocks) < 1000:
        blocks = [("reasoning", text)]

    rows: list[dict] = []
    global_q = 0
    for subj, blob in blocks:
        matches = list(re.finditer(r"(?m)^Q\.(\d+)\s*", blob))
        for i, m in enumerate(matches):
            local_no = int(m.group(1))
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(blob)
            body = blob[start:end]
            # Ans may be alone on a line, or 'Ans' followed by options
            stem_end = re.search(r"(?m)^Ans\s*$|^Ans\s*\n", body)
            if not stem_end:
                stem_end = re.search(r"(?m)^Ans\b", body)
            if not stem_end:
                continue
            stem = body[: stem_end.start()].strip()
            after = body[stem_end.end() :]
            opts = {}
            for om in re.finditer(
                r"(?m)^([1-4])\.\s*(.+?)(?=(?:^[1-4]\.\s)|(?:^Question ID)|^Status|^Chosen|\Z)",
                after,
                flags=re.S,
            ):
                val = re.sub(r"\s+", " ", om.group(2)).strip()
                # drop trailing metadata fragments
                val = re.split(r"\bQuestion ID\b", val)[0].strip()
                opts[NUM_TO_LETTER[om.group(1)]] = val
            # Correct answer not present in these PDFs; leave blank (filled later if key available)
            ans = None
            cm = re.search(r"Correct\s*Answer\s*[:\-]?\s*([1-4A-D])", body, re.I)
            if cm:
                a = cm.group(1).upper()
                ans = NUM_TO_LETTER.get(a, a if a in "ABCD" else None)

            global_q += 1
            # Prefer section subject; if section parsing failed, use global index
            subject = subj if subj else subject_for_global_index(global_q)
            # Paper question number as printed in section (1-25) AND global 1-100
            q_no = global_q if global_q <= 100 else local_no
            # If we have proper sections with 25 each, renumber globally by order
            rec = {
                "year": meta["year"],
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

    # Reassign q_no 1..N in order and subjects by blocks of 25 if needed
    if rows:
        # Fix subjects by position if all same and count ~100
        if len(rows) >= 90:
            for idx, rec in enumerate(rows, start=1):
                rec["q_no"] = idx
                rec["subject"] = subject_for_global_index(idx)
                rec["id"] = f"{meta['exam_date']}_S{meta['shift']}_Q{idx:03d}"
                rec2 = classify_question(rec)
                rec["topic"] = rec2["topic"]
                rec["confidence"] = rec2["confidence"]
                rec["solution"] = make_solution(rec)
    return rows


def extract_similar_abcd(text: str, meta: dict, source: str) -> list[dict]:
    """2025 similar style: Q30. stem (a)..(d) Ans.(b)"""
    matches = list(re.finditer(r"(?m)^Q\.?(\d+)\.\s+", text))
    rows = []
    for i, m in enumerate(matches):
        qno = int(m.group(1))
        if qno < 1 or qno > 100:
            continue
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        ans = None
        am = re.search(r"Ans\.?\s*\(?([a-dA-D])\)?", body)
        if am:
            ans = LETTER_NORM.get(am.group(1), am.group(1).upper())
            body = body[: am.start()].strip()
        opts = {}
        om = list(
            re.finditer(
                r"\(([a-dA-D])\)\s*(.+?)(?=\(([a-dA-D])\)|Ans\.?|\Z)",
                body,
                flags=re.S,
            )
        )
        if om:
            stem = body[: om[0].start()].strip()
            for o in om:
                opts[LETTER_NORM[o.group(1)]] = re.sub(r"\s+", " ", o.group(2)).strip()
        else:
            stem = body
        subject = subject_for_global_index(qno)
        rec = {
            "year": meta["year"],
            "exam_date": meta["exam_date"],
            "shift": meta["shift"],
            "shift_time": meta["shift_time"] or SHIFT_TIMES.get(meta["shift"], ""),
            "q_no": qno,
            "local_q_no": qno,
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
        rec["id"] = f"{meta['exam_date']}_S{meta['shift']}_Q{qno:03d}"
        rows.append(rec)
    # unique by q_no
    uniq = {}
    for r in rows:
        uniq[r["q_no"]] = r
    return [uniq[k] for k in sorted(uniq)]


def extract_file(path: Path) -> list[dict]:
    meta = parse_meta_from_name(path)
    text = pdf_text(path)
    fmt = detect_format(text)
    if fmt == "ssc_official":
        return extract_ssc_official(text, meta, path.name)
    if fmt == "similar_abcd":
        return extract_similar_abcd(text, meta, path.name)
    # try both
    rows = extract_similar_abcd(text, meta, path.name)
    if len(rows) >= 50:
        return rows
    rows = extract_ssc_official(text, meta, path.name)
    return rows


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("DROP TABLE IF EXISTS questions")
    conn.execute(
        """
        CREATE TABLE questions (
            id TEXT PRIMARY KEY,
            year TEXT,
            exam_date TEXT,
            shift TEXT,
            shift_time TEXT,
            q_no INTEGER,
            subject TEXT,
            topic TEXT,
            confidence REAL,
            stem TEXT,
            opt_a TEXT,
            opt_b TEXT,
            opt_c TEXT,
            opt_d TEXT,
            answer TEXT,
            solution TEXT,
            source_file TEXT
        )
        """
    )
    conn.commit()


def main() -> None:
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(PAPERS_DIR.glob("*.pdf"))
    print("PDF files:", len(files))
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    total = 0
    stats = {"with_ans": 0, "files_ok": 0}
    for path in files:
        try:
            rows = extract_file(path)
        except Exception as e:
            print("EXTRACT FAIL", path.name, e)
            continue
        out = EXTRACT_DIR / (path.stem + ".jsonl")
        with open(out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                conn.execute(
                    """
                    INSERT OR REPLACE INTO questions
                    (id, year, exam_date, shift, shift_time, q_no, subject, topic, confidence,
                     stem, opt_a, opt_b, opt_c, opt_d, answer, solution, source_file)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        r["id"],
                        r["year"],
                        r["exam_date"],
                        r["shift"],
                        r["shift_time"],
                        r["q_no"],
                        r["subject"],
                        r["topic"],
                        r["confidence"],
                        r["stem"],
                        r["options"].get("A", ""),
                        r["options"].get("B", ""),
                        r["options"].get("C", ""),
                        r["options"].get("D", ""),
                        r.get("answer"),
                        r.get("solution"),
                        r.get("source_file"),
                    ),
                )
                if r.get("answer"):
                    stats["with_ans"] += 1
        conn.commit()
        total += len(rows)
        if len(rows) >= 80:
            stats["files_ok"] += 1
        print(f"{path.name[:64]} -> {len(rows)} Q (ans {sum(1 for x in rows if x.get('answer'))})")
    conn.close()
    print("Total questions:", total)
    print("Stats:", stats)
    print("DB:", DB_PATH)


if __name__ == "__main__":
    main()
