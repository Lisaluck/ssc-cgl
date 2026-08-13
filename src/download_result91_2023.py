"""Download 2023 English Tier-1 PDFs linked from Result91 page (green answers)."""
from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
MD = Path(
    r"C:\Users\leeli\.cursor\projects\C-Users-leeli-AppData-Local-Temp-f1676a69-3c76-403b-a938-a1f876ffe5f3"
    r"\uploads\ssc-cgl-previous-year-question-paper-0.md"
)
OUT = ROOT / "data" / "raw" / "keys" / "result91_2023"
OUT.mkdir(parents=True, exist_ok=True)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

text = MD.read_text(encoding="utf-8", errors="replace")
# English column links for 2023 papers under sites/22/2025/04
urls = sorted(
    set(
        re.findall(
            r"https://www\.adda247\.com/jobs/wp-content/uploads/sites/22/2025/04/[^\s\)\"]+2023[^\s\)\"]+\.pdf",
            text,
        )
    )
)
# only English (not Hindi folder variants — same path pattern; skip Hindi in name)
urls = [u for u in urls if "Hindi" not in u]
print("urls", len(urls))

ok = fail = 0
for url in urls:
    name = unquote(url.split("/")[-1].replace("%5F", "_"))
    path = OUT / name
    if path.exists() and path.stat().st_size > 5000:
        print("have", name[:60], path.stat().st_size)
        ok += 1
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=120).read()
        if not data.startswith(b"%PDF"):
            print("not pdf", name[:50], data[:40])
            fail += 1
            continue
        path.write_bytes(data)
        print("saved", name[:60], len(data))
        ok += 1
    except Exception as e:
        print("FAIL", name[:50], type(e).__name__, e)
        fail += 1

print("done ok", ok, "fail", fail, "->", OUT)
