"""Probe exampapers247 compilation PDFs for real answers."""
from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SAMPLES = [
    "https://exampapers247.com/wp-content/uploads/2025/06/ssc-cgl-pyq-14th-July-2023-Shift-1234.pdf",
    "https://exampapers247.com/wp-content/uploads/2022/08/1st-dec-1234.pdf",
    "https://exampapers247.com/wp-content/uploads/2022/08/11th-april-ssc-cgl-shift1232021.pdf",
    "https://exampapers247.com/wp-content/uploads/2022/08/5th-march-ssc-cgl-shift-123-2019.pdf",
    "https://exampapers247.com/wp-content/uploads/2022/08/4th-june-ssc-cgl-shift1232018.pdf",
]

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "probe_ep247"
OUT.mkdir(parents=True, exist_ok=True)


def fetch(url: str) -> Path:
    name = url.rstrip("/").split("/")[-1]
    path = OUT / name
    if path.exists() and path.stat().st_size > 2000:
        return path
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=120).read()
    path.write_bytes(data)
    return path


def probe(path: Path) -> None:
    doc = pymupdf.open(path)
    # sample middle pages too (compilations often put keys at end)
    idxs = list(range(min(3, doc.page_count)))
    if doc.page_count > 10:
        idxs += list(range(doc.page_count // 2, doc.page_count // 2 + 2))
        idxs += list(range(max(0, doc.page_count - 3), doc.page_count))
    sample = "\n".join(doc[i].get_text() for i in idxs)
    full = "\n".join(doc[i].get_text() for i in range(doc.page_count))
    print("=" * 60)
    print(path.name, "pages", doc.page_count, "bytes", path.stat().st_size)
    print("--- sample head ---")
    print(doc[0].get_text()[:900])
    print("--- sample near end ---")
    print(doc[doc.page_count - 1].get_text()[:900])
    pats = {
        "Ans.(x)": len(re.findall(r"Ans\.?\s*\(([a-dA-D])\)", full)),
        "Ans : x": len(re.findall(r"Ans\s*[:\-]\s*\(?([a-dA-D1-4])\)?", full, re.I)),
        "Correct Answer": len(re.findall(r"Correct\s*Answer", full, re.I)),
        "Chosen Option": len(re.findall(r"Chosen\s*Option", full, re.I)),
        "Question ID": len(re.findall(r"Question ID", full)),
        "Solution": len(re.findall(r"(?m)^Sol(?:ution)?\.?\b", full, re.I)),
        "Answer Key table-ish": len(re.findall(r"Answer\s*Key", full, re.I)),
    }
    print("counts", pats)


def main() -> None:
    for url in SAMPLES:
        try:
            p = fetch(url)
            probe(p)
        except Exception as e:
            print("FAIL", url, type(e).__name__, e)


if __name__ == "__main__":
    main()
