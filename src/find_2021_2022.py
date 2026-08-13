"""Find 2021/2022 Tier-1 English paper PDF links from known hosts."""
from __future__ import annotations

import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0"}
PAGES = [
    "https://prepp.in/ssc-cgl-exam/question-paper",
    "https://prepp.in/ssc-cgl-exam/question-paper-2022",
    "https://prepp.in/ssc-cgl-exam/question-paper-2021",
    "https://www.oliveboard.in/blog/ssc-cgl-tier-1-pyps/",
    "https://result91.com/article/ssc-cgl-previous-year-question-paper",
    "https://www.careerpower.in/ssc-cgl-previous-year-question-paper.html",
    "https://www.jagranjosh.com/articles/ssc-cgl-previous-year-question-paper-tier-1-and-2-download-pdf-with-solutions-1720440131-1",
]


def main() -> None:
    s = requests.Session()
    s.headers.update(HEADERS)
    found = []
    for page in PAGES:
        try:
            r = s.get(page, timeout=40)
            r.raise_for_status()
        except Exception as e:
            print("FAIL", page, e)
            continue
        soup = BeautifulSoup(r.text, "lxml")
        hrefs = [urljoin(page, a.get("href", "")) for a in soup.find_all("a", href=True)]
        hrefs += re.findall(r"https?://[^\s\"'<>]+\.pdf", r.text, flags=re.I)
        for h in hrefs:
            if ".pdf" not in h.lower():
                continue
            if re.search(r"2021|2022|Dec.*2022|August.*2021|Aug.*2021", h, re.I) or re.search(
                r"2021|2022", h
            ):
                if re.search(r"Hindi|_HN|Tier[-_ ]?2|Tier[-_ ]?II|T-II", h, re.I):
                    continue
                found.append((page, h))
        print("page ok", page, "hrefs", len(hrefs))
    uniq = sorted({h for _, h in found})
    print("UNIQUE", len(uniq))
    for h in uniq[:80]:
        print(h)


if __name__ == "__main__":
    main()
