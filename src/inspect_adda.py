"""Inspect Adda247 CGL page for how PDFs are linked."""
from __future__ import annotations

import re
from collections import Counter

import requests
from bs4 import BeautifulSoup

URL = "https://www.adda247.com/jobs/ssc-cgl-previous-year-question-paper/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

r = requests.get(URL, headers=HEADERS, timeout=45)
r.raise_for_status()
html = r.text
soup = BeautifulSoup(html, "lxml")

hrefs = [a.get("href", "") for a in soup.find_all("a", href=True)]
pdf_hrefs = [h for h in hrefs if ".pdf" in h.lower()]
print("total hrefs", len(hrefs), "pdf hrefs", len(pdf_hrefs))

# Year mentions near pdf
for y in ["2021", "2022", "2023", "2024", "2025"]:
    c = sum(1 for h in pdf_hrefs if y in h)
    print(f"pdf with {y}: {c}")

# Sample unique path prefixes
prefs = Counter()
for h in pdf_hrefs:
    m = re.search(r"uploads/[^/]+/[^/]+", h)
    prefs[m.group(0) if m else h[:60]] += 1
print("prefixes:")
for k, v in prefs.most_common(20):
    print(v, k)

# Look for Tier-1 / shift wording in surrounding HTML chunks
for pat in [r"Tier\s*1", r"Tier-I", r"Shift\s*[1234]", r"2025", r"Sept"]:
    print(pat, len(re.findall(pat, html, flags=re.I)))

# Print first 40 pdf urls containing shift or 2024/2025
interesting = [
    h
    for h in pdf_hrefs
    if re.search(r"shift|2024|2025|2023|2022|2021|Tier", h, re.I)
]
print("interesting", len(interesting))
for h in interesting[:60]:
    print(h)
