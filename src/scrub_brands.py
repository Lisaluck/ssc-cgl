"""Strip coaching-site / watermark brand names from question text in Django DB."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "web" / "db.sqlite3"

# Brand / watermark fragments commonly OCR'd into stems
BRAND_RES = [
    re.compile(r"Adda\s*e?4?7?\)?", re.I),
    re.compile(r"Adda247", re.I),
    re.compile(r"Addale?4?7?\)?", re.I),
    re.compile(r"Career\s*Power", re.I),
    re.compile(r"careerpower\.in", re.I),
    re.compile(r"examstocks(?:\.com)?", re.I),
    re.compile(r"Exampapers247(?:\.com)?", re.I),
    re.compile(r"Result91", re.I),
    re.compile(r"Testbook", re.I),
    re.compile(r"Google\s*Play", re.I),
    re.compile(r"www\.adda247\.com", re.I),
    re.compile(r"Join\s+us\s+on\s+telegram[^\n]*", re.I),
    re.compile(r"@Exam_Stocks[^\n]*", re.I),
    re.compile(r"Downloaded from[^\n]*", re.I),
    re.compile(r"ONE SUBSCRIPTION[^\n]*", re.I),
    re.compile(r"70,000\+?\s*Personalised[^\n]*", re.I),
    re.compile(r"/?\s*Test\s*IGT[^\n]*", re.I),
    re.compile(r"ALL EXAMS,?[^\n]*", re.I),
    re.compile(r"Unlimited\s*Mock Tests[^\n]*", re.I),
    re.compile(r"Previous Year\s*500%[^\n]*", re.I),
    re.compile(r"Exam Covered\s*Papers[^\n]*", re.I),
]

SOLUTION_REPLACEMENTS = [
    (
        re.compile(r"marked green in source PDF \(Result91/Adda\)\.?\s*", re.I),
        "taken from green-marked option in source paper. ",
    ),
    (
        re.compile(r"not printed in this source PDF \(candidate response sheet\)\.?\s*", re.I),
        "not printed in this paper. ",
    ),
    (
        re.compile(r"Verify with SSC final answer key for this shift\.?", re.I),
        "Cross-check with the official SSC final answer key when available.",
    ),
]


def scrub(text: str) -> str:
    if not text:
        return text
    out = text
    for rx in BRAND_RES:
        out = rx.sub(" ", out)
    for rx, rep in SOLUTION_REPLACEMENTS:
        out = rx.sub(rep, out)
    # collapse messy whitespace left by OCR watermarks
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def main() -> None:
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cols = ["stem", "opt_a", "opt_b", "opt_c", "opt_d", "solution"]
    rows = cur.execute(
        "select id, stem, opt_a, opt_b, opt_c, opt_d, solution from prep_question"
    ).fetchall()
    changed = 0
    for row in rows:
        qid = row[0]
        vals = list(row[1:])
        new_vals = [scrub(v or "") for v in vals]
        if new_vals != [(v or "") for v in vals]:
            cur.execute(
                "update prep_question set stem=?, opt_a=?, opt_b=?, opt_c=?, opt_d=?, solution=? where id=?",
                (*new_vals, qid),
            )
            changed += 1
    # anonymize source_file brand folders in display names (keep filename useful)
    src_rows = cur.execute("select id, source_file from prep_question").fetchall()
    src_changed = 0
    for sid, src in src_rows:
        if not src:
            continue
        cleaned = src
        cleaned = re.sub(r"(?i)adda247", "source", cleaned)
        cleaned = re.sub(r"(?i)careerpower", "source", cleaned)
        cleaned = re.sub(r"(?i)examstocks", "source", cleaned)
        cleaned = re.sub(r"(?i)result91", "source", cleaned)
        if cleaned != src:
            cur.execute("update prep_question set source_file=? where id=?", (cleaned, sid))
            src_changed += 1
    con.commit()
    con.close()
    print(f"scrubbed_questions={changed} source_files={src_changed} total={len(rows)}")


if __name__ == "__main__":
    main()
