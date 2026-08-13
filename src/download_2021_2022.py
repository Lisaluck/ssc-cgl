"""Download SSC CGL Tier-1 2021/2022 English papers from discovered direct URLs."""
from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "papers"
HEADERS = {"User-Agent": "Mozilla/5.0"}

URLS = [
    # 2021 Adda
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124734/SSC-CGL-QUESTION-PAPER-13-Aug-2021-Shift-1-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124737/SSC-CGL-QUESTION-PAPER-13-Aug-2021-Shift-2-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124739/SSC-CGL-QUESTION-PAPER-13-Aug-2021-Shift-3-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124743/SSC-CGL-QUESTION-PAPER-16-Aug-2021-Shift-1-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124747/SSC-CGL-QUESTION-PAPER-16-Aug-2021-Shift-2-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124751/SSC-CGL-QUESTION-PAPER-16-Aug-2021-Shift-3-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124753/SSC-CGL-QUESTION-PAPER-17-Aug-2021-Shift-1-English.pdf",
    "https://www.adda247.com/jobs/wp-content/uploads/sites/22/2025/06/04124755/SSC-CGL-QUESTION-PAPER-23-Aug-2021-Shift-1-English.pdf",
    # 2021 CareerPower
    "https://www.careerpower.in/2022/ssc-cgl-tier-1-13-august-2021-shift-1.pdf",
    "https://www.careerpower.in/2022/ssc-cgl-tier-1-13-august-2021-shift-2.pdf",
    "https://www.careerpower.in/2022/ssc-cgl-tier-1-13th-august-2021-shift-3.pdf",
    "https://www.careerpower.in/2022/ssc-cgl-tier-1-16-august-2021-shift-1.pdf",
    # 2022 CareerPower (Dec)
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/04124006/ssc-cgl-01-dec-2022-shift-1-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/04113808/ssc-cgl-1-december-2022-shift-2-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/04120658/ssc-cgl-1-dec-2022-shift-3-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05000056/ssc-cgl-01-december-2022-shift-4-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05000326/ssc-cgl-2-dec-2022-shift-1-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05000552/ssc-cgl-2-dec-2022-shift-2-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001032/ssc-cgl-2-dec-2022-shift-3-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001015/ssc-cgl-2-dec-2022-shift-4-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001550/ssc-cgl-3-dec-2022-shift-1-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001552/ssc-cgl-3-dec-2022-shift-2-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001737/ssc-cgl-3-dec-2022-shift-3-question-paper.pdf",
    "https://www.careerpower.in/blog/wp-content/uploads/2023/04/05001848/ssc-cgl-3-dec-2022-shift-4-question-paper.pdf",
]

DATE_RE = re.compile(
    r"(?P<d>\d{1,2})[-_ ]?(?:st|nd|rd|th)?[-_ ]?(?P<m>Jan|Feb|Mar|Apr|April|Aug|August|Dec|December)[a-z]*[-_ ]?(?P<y>202[12])",
    re.I,
)
SHIFT_RE = re.compile(r"shift[-_ ]?([1-4])", re.I)
MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "april": 4,
    "aug": 8,
    "august": 8,
    "dec": 12,
    "december": 12,
}


def meta_from_url(url: str) -> tuple[str, str, str]:
    name = url.split("/")[-1]
    m = DATE_RE.search(name.replace("_", "-"))
    s = SHIFT_RE.search(name)
    shift = s.group(1) if s else "1"
    if m:
        d = int(m.group("d"))
        mon = MONTHS[m.group("m").lower()[:3] if not m.group("m").lower().startswith("april") and not m.group("m").lower().startswith("august") and not m.group("m").lower().startswith("december") else m.group("m").lower()]
        # fix
        ml = m.group("m").lower()
        if ml.startswith("april"):
            mon = 4
        elif ml.startswith("aug"):
            mon = 8
        elif ml.startswith("dec"):
            mon = 12
        else:
            mon = MONTHS[ml[:3]]
        y = m.group("y")
        return y, f"{y}-{mon:02d}-{d:02d}", shift
    if "2021" in name:
        return "2021", "2021-08-13", shift
    return "2022", "2022-12-01", shift


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(HEADERS)
    ok = 0
    for url in URLS:
        y, date, shift = meta_from_url(url)
        h = hashlib.md5(url.encode()).hexdigest()[:8]
        fname = f"{date}_S{shift}_{h}_{url.split('/')[-1]}"
        fname = re.sub(r"[^\w.\-]+", "_", fname)
        dest = OUT / fname
        if dest.exists() and dest.stat().st_size > 20000:
            print("SKIP", dest.name)
            ok += 1
            continue
        try:
            with s.get(url, timeout=90, stream=True) as r:
                r.raise_for_status()
                tmp = dest.with_suffix(".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(65536):
                        if chunk:
                            f.write(chunk)
                if tmp.stat().st_size < 20000:
                    tmp.unlink(missing_ok=True)
                    print("FAIL small", url)
                    continue
                tmp.replace(dest)
            print("OK", dest.name, dest.stat().st_size)
            ok += 1
        except Exception as e:
            print("FAIL", url, e)
        time.sleep(0.2)
    print(f"Downloaded/kept {ok}/{len(URLS)}")


if __name__ == "__main__":
    main()
