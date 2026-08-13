"""Download all Adda247 SSC CGL Tier-1 English papers (2021-2025 naming variants)."""
from __future__ import annotations

import csv
import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
PAPERS_DIR = ROOT / "data" / "raw" / "papers"
MANIFEST = ROOT / "manifest.csv"

PAGE = "https://www.adda247.com/jobs/ssc-cgl-previous-year-question-paper/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122.0.0.0"}

# Pattern A: 2025 style
P_A = re.compile(
    r"Held-on-(\d{1,2})-([A-Za-z]+)-(202[1-5])-S([1-4])-English\.pdf", re.I
)
# Pattern B: 2024 style with clock times (+ English in name)
P_B = re.compile(
    r"SSC-CGL-Tier-1-Question-Paper-English_(\d{2})\.(\d{2})\.(202[1-5])_(.+)\.pdf",
    re.I,
)
# Pattern B2: 2023 style without English tag
P_B2 = re.compile(
    r"SSC-CGL-Tier-1-Question-Paper_(\d{2})\.(\d{2})\.(202[1-5])_(.+)\.pdf",
    re.I,
)

MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "sep": 9,
    "sept": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

TIME_TO_SHIFT = {
    "9.00-AM-10.00-AM": ("1", "09:00–10:00"),
    "9.00-am-10.00-am": ("1", "09:00–10:00"),
    "12.30-PM-01.30-PM": ("2", "12:30–13:30"),
    "12.30-pm-01.30-pm": ("2", "12:30–13:30"),
    "04.00-PM-05.00-PM": ("3", "16:00–17:00"),
    "4.00-PM-05.00-PM": ("3", "16:00–17:00"),
    "04.00-pm-05.00-pm": ("3", "16:00–17:00"),
}


def parse(url: str) -> dict | None:
    name = Path(urlparse(url).path).name
    if re.search(r"Hindi|Tier[-_ ]?II|Tier[-_ ]?2|T-II|Paper[-_ ]?II", name, re.I):
        return None
    m = P_A.search(name)
    if m:
        d, mon, y, s = m.groups()
        ml = mon.lower()
        month = MONTHS.get(ml) or MONTHS.get(ml[:3]) or (9 if ml.startswith("sept") else None)
        if not month:
            return None
        times = {"1": "09:00–10:00", "2": "11:45–12:45", "3": "14:30–15:30", "4": "16:15–17:15"}
        return {
            "year": y,
            "exam_date": f"{y}-{int(month):02d}-{int(d):02d}",
            "shift": s,
            "shift_time": times[s],
            "filename": name,
        }
    m = P_B.search(name) or P_B2.search(name)
    if m:
        dd, mm, y, tpart = m.groups()
        tl = tpart.lower()
        if "9.00" in tl:
            shift, stime = "1", "09:00–10:00"
        elif "11.45" in tl:
            shift, stime = "2", "11:45–12:45"
        elif "12.30" in tl:
            shift, stime = "2", "12:30–13:30"
        elif "2.30" in tl:
            shift, stime = "3", "14:30–15:30"
        elif "4.00" in tl or "04.00" in tl:
            shift, stime = "3", "16:00–17:00"
        elif "5.15" in tl:
            shift, stime = "4", "17:15–18:15"
        else:
            shift, stime = "?", tpart.replace("-", "–")
        return {
            "year": y,
            "exam_date": f"{y}-{mm}-{dd}",
            "shift": shift,
            "shift_time": stime,
            "filename": name,
        }
    return None


def main() -> None:
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(HEADERS)
    r = s.get(PAGE, timeout=45)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    pdfs = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(PAGE, a["href"])
        if ".pdf" in href.lower():
            pdfs.add(href)
    for m in re.findall(r"https://[^\"'\s>]+\.pdf", r.text, flags=re.I):
        pdfs.add(m)

    rows = []
    seen = set()
    for url in sorted(pdfs):
        meta = parse(url)
        if not meta:
            continue
        key = f"{meta['exam_date']}_S{meta['shift']}"
        if key in seen:
            continue
        seen.add(key)
        h = hashlib.md5(url.encode()).hexdigest()[:8]
        local = re.sub(r"[^\w.\-]+", "_", f"{key}_{h}_{meta['filename']}")
        dest = PAPERS_DIR / local
        ok = dest.exists() and dest.stat().st_size > 20_000
        if not ok:
            try:
                with s.get(url, timeout=120, stream=True) as resp:
                    resp.raise_for_status()
                    tmp = dest.with_suffix(".part")
                    with open(tmp, "wb") as f:
                        for chunk in resp.iter_content(65536):
                            if chunk:
                                f.write(chunk)
                    if tmp.stat().st_size > 20_000:
                        tmp.replace(dest)
                        ok = True
                    else:
                        tmp.unlink(missing_ok=True)
            except Exception as e:
                print("FAIL", key, e)
        rows.append({**meta, "paper_url": url, "local_path": str(dest.relative_to(ROOT)) if ok else "", "status": "ok" if ok else "fail"})
        print(("OK" if ok else "FAIL"), key)
        time.sleep(0.15)

    rows.sort(key=lambda x: (x["exam_date"], x["shift"]))
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["year", "exam_date", "shift", "shift_time", "paper_url", "local_path", "status"],
        )
        w.writeheader()
        w.writerows([{k: r[k] for k in ["year", "exam_date", "shift", "shift_time", "paper_url", "local_path", "status"]} for r in rows])

    ok_n = sum(1 for r in rows if r["status"] == "ok")
    by = {}
    for r in rows:
        if r["status"] == "ok":
            by[r["year"]] = by.get(r["year"], 0) + 1
    print(f"Downloaded {ok_n}/{len(rows)} Tier-1 English shifts")
    print("By year:", by)


if __name__ == "__main__":
    main()
