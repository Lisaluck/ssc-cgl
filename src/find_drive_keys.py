import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

PAGES = [
    "https://www.examstocks.com/ssc-cgl-question-paper-2021-pdf/",
    "https://www.examscloud.in/ssc-cgl-question-paper-2022-pdf/",
    "https://allexamreview.com/ssc-cgl-2021-all-shifts-question-paper/",
    "https://allexamreview.com/ssc-cgl-2024-question-paper/",
]
HEADERS = {"User-Agent": "Mozilla/5.0"}

for u in PAGES:
    try:
        r = requests.get(u, headers=HEADERS, timeout=40)
        print("===", u, r.status_code)
        soup = BeautifulSoup(r.text, "lxml")
        for a in soup.find_all("a", href=True):
            h = urljoin(u, a["href"])
            txt = a.get_text(" ", strip=True)[:70]
            if any(x in h.lower() for x in ["drive.google", "mediafire", ".pdf", "mega.nz"]):
                print(txt, "->", h[:220])
        for m in re.findall(r"https?://(?:drive\.google\.com|docs\.google\.com)/[^\s\"']+", r.text):
            print("RAW", m[:220])
    except Exception as e:
        print("FAIL", u, e)
