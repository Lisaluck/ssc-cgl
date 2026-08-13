"""Download SSC CGL Tier-1 English shift PDFs from Adda247 CGL PYP page."""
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

SEED_PAGES = [
    "https://www.adda247.com/exams/ssc/ssc-previous-year-question-papers/",
    "https://www.adda247.com/jobs/ssc-cgl-previous-year-question-paper/",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )
}

# Official/memory Tier-1 English papers on Adda247
TIER1_EN = re.compile(
    r"SSC-CGL-T-I.*Held-on-(\d{1,2})-([A-Za-z]+)- (202[1-5])-S([1-4])-English\.pdf"
    r"|SSC-CGL-T-I.*Held-on-(\d{1,2})-([A-Za-z]+)-(202[1-5])-S([1-4])-English\.pdf",
    re.I,
)
TIER1_EN_SIMPLE = re.compile(
    r"Held-on-(\d{1,2})-([A-Za-z]+)-(202[1-5])-S([1-4])-English\.pdf",
    re.I,
)
TIER1_ANY = re.compile(r"SSC-CGL-T-I|CGL.*Tier[- ]?I|T-I-Similar-Paper|T-I-Official", re.I)
HINDI = re.compile(r"-Hindi\.pdf|_HN|HN\.pdf", re.I)
TIER2 = re.compile(r"Tier[- ]?II|Tier[- ]?2|T-II|Paper[- ]?II", re.I)

MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

SHIFT_TIMES = {
    "1": "09:00–10:00",
    "2": "11:45–12:45",
    "3": "14:30–15:30",
    "4": "16:15–17:15",
}


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def parse_meta(url: str) -> dict | None:
    name = Path(urlparse(url).path).name
    if HINDI.search(name) or TIER2.search(name) or TIER2.search(url):
        return None
    if not (TIER1_ANY.search(name) or TIER1_ANY.search(url)):
        # also accept clear Held-on ... English Tier1 naming
        if not TIER1_EN_SIMPLE.search(name):
            return None
    m = TIER1_EN_SIMPLE.search(name)
    if not m:
        return None
    day, mon, year, shift = m.group(1), m.group(2), m.group(3), m.group(4)
    ml = mon.lower()
    month = MONTHS.get(ml) or MONTHS.get(ml[:3]) or MONTHS.get("sept" if ml.startswith("sept") else "")
    if not month:
        return None
    exam_date = f"{year}-{int(month):02d}-{int(day):02d}"
    return {
        "year": year,
        "exam_date": exam_date,
        "shift": shift,
        "shift_time": SHIFT_TIMES.get(shift, ""),
        "filename": name,
    }


def collect_pdfs(s: requests.Session) -> list[str]:
    pages = list(SEED_PAGES)
    seen_pages: set[str] = set()
    pdfs: set[str] = set()
    while pages:
        page = pages.pop(0)
        if page in seen_pages:
            continue
        seen_pages.add(page)
        try:
            r = s.get(page, timeout=45)
            r.raise_for_status()
        except Exception as e:
            print("PAGE FAIL", page, e)
            continue
        soup = BeautifulSoup(r.text, "lxml")
        for a in soup.find_all("a", href=True):
            href = urljoin(page, a["href"]).split("#")[0]
            if "ssc-cgl-previous-year" in href and href not in seen_pages:
                pages.append(href)
            if ".pdf" in href.lower():
                pdfs.add(href)
        # also raw urls in html
        for m in re.findall(r"https://[^\"'\s>]+\.pdf", r.text, flags=re.I):
            pdfs.add(m)
        time.sleep(0.3)
    return sorted(pdfs)


def download_one(s: requests.Session, url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 20_000:
        return True
    try:
        with s.get(url, timeout=120, stream=True) as r:
            r.raise_for_status()
            tmp = dest.with_suffix(".part")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(64 * 1024):
                    if chunk:
                        f.write(chunk)
            if tmp.stat().st_size < 20_000:
                tmp.unlink(missing_ok=True)
                return False
            tmp.replace(dest)
        return True
    except Exception as e:
        print("DL FAIL", url, e)
        return False


def main() -> None:
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    s = session()
    all_pdfs = collect_pdfs(s)
    print("All PDF links on pages:", len(all_pdfs))

    rows = []
    seen_keys: set[str] = set()
    for url in all_pdfs:
        meta = parse_meta(url)
        if not meta:
            continue
        key = f"{meta['exam_date']}_S{meta['shift']}"
        if key in seen_keys:
            continue
        seen_keys.add(key)
        h = hashlib.md5(url.encode()).hexdigest()[:8]
        local_name = f"{meta['exam_date']}_S{meta['shift']}_{h}_{meta['filename']}"
        local_name = re.sub(r"[^\w.\-]+", "_", local_name)
        dest = PAPERS_DIR / local_name
        ok = download_one(s, url, dest)
        rows.append(
            {
                "year": meta["year"],
                "exam_date": meta["exam_date"],
                "shift": meta["shift"],
                "shift_time": meta["shift_time"],
                "paper_url": url,
                "local_path": str(dest.relative_to(ROOT)) if ok else "",
                "status": "ok" if ok else "fail",
            }
        )
        print(("OK" if ok else "FAIL"), key, meta["filename"][:70])
        time.sleep(0.2)

    rows.sort(key=lambda r: (r["exam_date"], r["shift"]))
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "year",
                "exam_date",
                "shift",
                "shift_time",
                "paper_url",
                "local_path",
                "status",
            ],
        )
        w.writeheader()
        w.writerows(rows)

    ok_n = sum(1 for r in rows if r["status"] == "ok")
    print(f"Tier-1 English shifts downloaded: {ok_n}/{len(rows)}")
    by_year: dict[str, int] = {}
    for r in rows:
        if r["status"] == "ok":
            by_year[r["year"]] = by_year.get(r["year"], 0) + 1
    print("By year:", by_year)
    print("Manifest:", MANIFEST)


if __name__ == "__main__":
    main()
