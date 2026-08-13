"""Inspect green pixel characteristics on working vs failing PDFs."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[1]


def scan(path: Path, page_i: int = 2) -> None:
    doc = pymupdf.open(path)
    page = doc[page_i]
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2), alpha=False)
    bins = Counter()
    greens = []
    for y in range(0, pix.height, 3):
        for x in range(0, pix.width, 3):
            r, g, b = pix.pixel(x, y)
            if g > r and g > b and g >= 80:
                bins[(r // 16 * 16, g // 16 * 16, b // 16 * 16)] += 1
                if len(greens) < 20:
                    greens.append((x, y, r, g, b))
    print("=" * 60)
    print(path.name[:55], "page", page_i + 1, "greenish_buckets", sum(bins.values()))
    print("top buckets", bins.most_common(8))
    print("samples", greens[:8])
    # text words count
    print("words", len(page.get_text("words")))


fail = next((ROOT / "data/raw/keys/result91_2023").glob("*17.07.2023_9.00*"))
work = next((ROOT / "data/raw/keys/result91_2023").glob("*25.07.2023_9.00*"))
scan(fail, 2)
scan(work, 2)
