"""OCR image-heavy PDFs and refresh DB."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

# Ensure tesseract on PATH for PyMuPDF
TESSDIR = r"C:\Program Files\Tesseract-OCR"
if TESSDIR not in os.environ.get("PATH", ""):
    os.environ["PATH"] = TESSDIR + os.pathsep + os.environ.get("PATH", "")

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from extract import (  # noqa: E402
    DB_PATH,
    EXTRACT_DIR,
    PAPERS_DIR,
    detect_format,
    extract_similar_abcd,
    extract_ssc_official,
    parse_meta_from_name,
)

OCR_CACHE = ROOT / "data" / "ocr_text"


def needs_ocr(path: Path) -> bool:
    doc = pymupdf.open(path)
    chars = sum(len(page.get_text("text") or "") for page in doc)
    doc.close()
    return chars < 8000


def ocr_pdf_text(path: Path) -> str:
    OCR_CACHE.mkdir(parents=True, exist_ok=True)
    cache = OCR_CACHE / (path.stem + ".txt")
    if cache.exists() and cache.stat().st_size > 5000:
        print(f"  cache hit ({cache.stat().st_size} bytes)", flush=True)
        return cache.read_text(encoding="utf-8", errors="ignore")

    doc = pymupdf.open(path)
    parts = []
    n = doc.page_count
    for i, page in enumerate(doc):
        normal = page.get_text("text") or ""
        if len(normal.strip()) > 150:
            parts.append(normal)
        else:
            try:
                tp = page.get_textpage_ocr(language="eng", dpi=140, full=True)
                parts.append(page.get_text("text", textpage=tp) or "")
            except Exception as e:
                print(f"  page {i+1} OCR error: {e}", flush=True)
                parts.append(normal)
        if (i + 1) % 5 == 0 or (i + 1) == n:
            print(f"  pages {i+1}/{n}", flush=True)
    doc.close()
    text = "\n".join(parts)
    cache.write_text(text, encoding="utf-8")
    return text


def extract_from_text(text: str, path: Path) -> list[dict]:
    meta = parse_meta_from_name(path)
    fmt = detect_format(text)
    if fmt == "similar_abcd":
        rows = extract_similar_abcd(text, meta, path.name)
    else:
        rows = extract_ssc_official(text, meta, path.name)
        if len(rows) < 40:
            alt = extract_similar_abcd(text, meta, path.name)
            if len(alt) > len(rows):
                rows = alt
    return rows


def upsert(rows: list[dict], source_file: str) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM questions WHERE source_file = ?", (source_file,))
    for r in rows:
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
    conn.commit()
    conn.close()


def main() -> None:
    print("Finding image-heavy PDFs...", flush=True)
    files = [p for p in sorted(PAPERS_DIR.glob("*.pdf")) if needs_ocr(p)]
    print(f"OCR targets: {len(files)}", flush=True)
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)

    for idx, path in enumerate(files, 1):
        print(f"[{idx}/{len(files)}] OCR {path.name[:75]}", flush=True)
        text = ocr_pdf_text(path)
        rows = extract_from_text(text, path)
        out = EXTRACT_DIR / (path.stem + ".jsonl")
        with open(out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        upsert(rows, path.name)
        print(f" -> {len(rows)} questions | ocr_chars={len(text)}", flush=True)

    conn = sqlite3.connect(DB_PATH)
    total = conn.execute("SELECT count(*) FROM questions").fetchone()[0]
    conn.close()
    print(f"DONE. DB questions={total}", flush=True)


if __name__ == "__main__":
    main()
