"""List PDF links from Prepp SSC CGL 2021 page (answer-key hunt)."""
from __future__ import annotations

import re
import urllib.request

url = "https://prepp.in/ssc-cgl-exam/question-paper-2021"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
pdfs = sorted(set(re.findall(r"https?://[^\s\"']+\.pdf", html)))
print("pdfs", len(pdfs))
for p in pdfs:
    print(p)
rels = sorted(set(re.findall(r"[\"'](/[^\s\"']+\.pdf)[\"']", html)))
print("rels", len(rels))
for p in rels[:30]:
    print(p)
# CDN-style without extension sometimes
cdn = sorted(set(re.findall(r"https?://cdn[^\"'\s]+", html)))
print("cdn", len(cdn))
for p in cdn[:30]:
    print(p)
