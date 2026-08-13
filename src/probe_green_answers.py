"""Check if Result91/Adda PDFs mark correct answers with green text/rects."""
from __future__ import annotations

import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SAMPLES = [
    # 2025 similar (known to have Ans)
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2026/05/26154106/SSC-CGL-T-I-Similar-Paper-Held-on-12-Sep-2025-S1-English.pdf",
    # 2024
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/04/07114902/SSC-CGL-Tier-1-Question-Paper-English_09.09.2024_9.00-AM-10.00-AM.pdf",
    # 2023
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/04/07122543/SSC-CGL-Tier-1-Question-Paper_14.07.2023_9.00-AM-10.00-AM.pdf",
]

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "probe_green"
OUT.mkdir(parents=True, exist_ok=True)

NUM_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}


def is_green(color) -> bool:
    """PyMuPDF color can be int or (r,g,b) floats 0-1."""
    if color is None:
        return False
    if isinstance(color, (int, float)):
        # sRGB int
        if isinstance(color, float):
            return False
        r = (color >> 16) & 255
        g = (color >> 8) & 255
        b = color & 255
    else:
        try:
            r, g, b = color[:3]
            if max(r, g, b) <= 1.0:
                r, g, b = int(r * 255), int(g * 255), int(b * 255)
        except Exception:
            return False
    # green-ish, not black/gray
    return g >= 100 and g > r + 20 and g > b + 20


def fetch(url: str) -> Path:
    name = unquote(url.rstrip("/").split("/")[-1])
    # normalize %5F already unquoted
    path = OUT / name
    if path.exists() and path.stat().st_size > 2000:
        return path
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path


def probe(path: Path) -> None:
    doc = pymupdf.open(path)
    print("=" * 70)
    print(path.name, "pages", doc.page_count)

    green_spans = 0
    green_samples = []
    green_opt_hits = Counter()
    drawings_green = 0

    # scan first 5 + middle + last pages
    pages = list(range(min(5, doc.page_count)))
    if doc.page_count > 10:
        pages += [doc.page_count // 2, doc.page_count - 1]

    for pi in pages:
        page = doc[pi]
        # drawings / filled rects
        for d in page.get_drawings():
            fill = d.get("fill")
            if fill and is_green(fill):
                drawings_green += 1
        d = page.get_text("dict")
        for block in d.get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    color = span.get("color")
                    text = (span.get("text") or "").strip()
                    if not text:
                        continue
                    if is_green(color):
                        green_spans += 1
                        if len(green_samples) < 15:
                            green_samples.append((pi + 1, color, text[:80]))
                        m = re.match(r"^([1-4])[\.\)]\s*", text)
                        if m:
                            green_opt_hits[NUM_TO_LETTER[m.group(1)]] += 1
                        # also Ans.(b) style
                        am = re.search(r"Ans\.?\s*\(([a-dA-D])\)", text)
                        if am:
                            green_opt_hits[am.group(1).upper()] += 1

    plain = "\n".join(doc[i].get_text() for i in range(min(3, doc.page_count)))
    print("plain Ans.(x)", len(re.findall(r"Ans\.?\s*\(([a-dA-D])\)", plain)))
    print("Chosen Option", "Chosen Option" in plain)
    print("green_spans", green_spans, "green_drawings", drawings_green)
    print("green option hits", dict(green_opt_hits))
    print("samples:")
    for s in green_samples:
        print(" ", s)

    # also check annots
    ann = 0
    for i in range(doc.page_count):
        ann += len(doc[i].annots() or [])
    print("annotations", ann)


def main() -> None:
    for url in SAMPLES:
        try:
            # try both encoded and raw underscore forms
            try:
                p = fetch(url)
            except Exception:
                p = fetch(url.replace("_", "%5F"))
            probe(p)
        except Exception as e:
            print("FAIL", url.split("/")[-1][:60], type(e).__name__, e)


if __name__ == "__main__":
    main()
