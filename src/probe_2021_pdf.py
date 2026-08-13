"""Probe downloaded 2021 compilation PDF for answer patterns."""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

p = Path(__file__).resolve().parents[1] / "data" / "raw" / "keys" / "ssc_cgl_2021_english.pdf"
doc = pymupdf.open(p)
print("pages", doc.page_count)
print("--- page 0 ---")
print(doc[0].get_text()[:2000])
print("--- page 2 ---")
print(doc[2].get_text()[:2000])

ans = Counter()
sol = Counter()
qmarks = 0
for i in range(doc.page_count):
    t = doc[i].get_text()
    ans.update(re.findall(r"Ans\.?\s*\(([a-dA-D])\)", t))
    ans.update(re.findall(r"\bAns\s*[:\-]\s*\(?([a-dA-D])\)?", t, re.I))
    sol.update(re.findall(r"Sol\.?\s*\(([a-dA-D])\)", t))
    qmarks += len(re.findall(r"\bQ\.?\s*\d+\.", t))
print("Ans hits", ans.total(), dict(ans))
print("Sol hits", sol.total(), dict(sol))
print("Q marks approx", qmarks)
