"""Probe aggregator pages for raw paper PDF / Drive links."""
from __future__ import annotations

import re
import ssl
import urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
CTX = ssl.create_default_context()

URLS = [
    "https://prepp.in/ssc-cgl-exam/question-paper-2024",
    "https://www.adda247.com/jobs/ssc-cgl-previous-year-question-paper/",
    "https://allexamreview.com/ssc-cgl-2024-question-paper/",
    "https://www.governmentdailyjobs.com/2024/10/ssc-cgl-2024-tier-i-question-papers-all.html",
    "https://result91.com/article/ssc-cgl-previous-year-question-paper",
    "https://www.oliveboard.in/blog/ssc-cgl-tier-1-pyps/",
]


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, context=CTX, timeout=45) as resp:
        return resp.read().decode("utf-8", "ignore")


def main() -> None:
    for u in URLS:
        print("=" * 80)
        print(u)
        try:
            html = fetch(u)
        except Exception as e:
            print("FAIL", e)
            continue
        hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, flags=re.I)
        pdfs = [h for h in hrefs if ".pdf" in h.lower()]
        drives = [h for h in hrefs if "drive.google.com" in h or "docs.google.com" in h]
        # also absolute urls in text
        abs_pdfs = re.findall(r"https?://[^\s\"'<>]+\.pdf", html, flags=re.I)
        abs_drives = re.findall(
            r"https?://(?:drive\.google\.com|docs\.google\.com)/[^\s\"'<>]+", html
        )
        all_pdf = sorted(set(pdfs + abs_pdfs))
        all_drive = sorted(set(drives + abs_drives))
        print(f"hrefs={len(hrefs)} pdf={len(all_pdf)} drive={len(all_drive)}")
        for x in (all_pdf + all_drive)[:25]:
            print(" ", x[:200])


if __name__ == "__main__":
    main()
