"""Probe sample CareerPower PDFs from onlineresult page for real answers."""
from __future__ import annotations

import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SAMPLES = [
    # named answer-key 2023
    "https://www.careerpower.in/blog/wp-content/uploads/2023/09/04114753/ssc-cgl-answer-key-17-7-2023-shift-4.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/09/04114526/ssc-cgl-answer-key-18-07-2023-shift-3.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/09/04114946/ssc-cgl-answer-key-19-7-2023-shift-2.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/09/04114638/ssc-cgl-answer-key-21-7-2023-shift-1.pdf",
    # normal 2024 paper
    "https://www.careerpower.in/blog/wp-content/uploads/2024/10/18135458/SSC-CGL-Tier-1-Question-Paper-9-September-2024-Shift-1.pdf",
    # 2023 normal paper
    "https://www.careerpower.in/blog/wp-content/uploads/2024/06/24150054/SSC_CGL_2023_Tier_1_14th-July-2023-Shift-1.pdf",
]

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "probe"
OUT.mkdir(parents=True, exist_ok=True)


def fetch(url: str) -> Path:
    name = url.rstrip("/").split("/")[-1]
    # decode %5F
    from urllib.parse import unquote

    name = unquote(name)
    path = OUT / name
    if path.exists() and path.stat().st_size > 1000:
        return path
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=90).read()
    path.write_bytes(data)
    return path


def probe(path: Path) -> None:
    doc = pymupdf.open(path)
    text = "\n".join(doc[i].get_text() for i in range(min(4, doc.page_count)))
    full = "\n".join(doc[i].get_text() for i in range(doc.page_count))
    print("=" * 60)
    print(path.name, "pages", doc.page_count, "bytes", path.stat().st_size)
    print("--- sample ---")
    print(text[:1200])
    pats = {
        "Ans.(x)": len(re.findall(r"Ans\.?\s*\(([a-dA-D])\)", full)),
        "Correct Answer": len(re.findall(r"Correct\s*Answer", full, re.I)),
        "Chosen Option": len(re.findall(r"Chosen\s*Option", full, re.I)),
        "Question ID": len(re.findall(r"Question ID", full)),
        "Right Option": len(re.findall(r"Right\s*Option", full, re.I)),
        "Official Answer": len(re.findall(r"Official\s*Answer", full, re.I)),
    }
    print("counts", pats)


def main() -> None:
    for url in SAMPLES:
        try:
            p = fetch(url)
            probe(p)
        except Exception as e:
            print("FAIL", url, e)


if __name__ == "__main__":
    main()
