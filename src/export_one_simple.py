"""One clean SSC CGL Tier-1 chapterwise PYQ PDF (analysis + all 4 subjects + answers/solutions)."""
from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "db" / "questions.sqlite"
OUT = ROOT / "out" / "SSC_CGL_Tier1_Chapterwise_PYQ_with_Solutions.pdf"
CHARTS = ROOT / "charts"

SUBJECTS = [
    ("reasoning", "1. General Intelligence & Reasoning"),
    ("ga", "2. General Awareness"),
    ("quant", "3. Quantitative Aptitude"),
    ("english", "4. English Comprehension"),
]


def esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def load() -> list[dict]:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT * FROM questions
            WHERE length(trim(coalesce(stem,''))) >= 12
            ORDER BY exam_date, shift, q_no
            """
        )
    ]
    conn.close()
    return rows


def charts(rows: list[dict]) -> list[Path]:
    CHARTS.mkdir(parents=True, exist_ok=True)
    paths = []
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    axes = axes.ravel()
    for ax, (subj, title) in zip(axes, SUBJECTS):
        c = Counter(r["topic"] for r in rows if r["subject"] == subj)
        items = c.most_common(10)[::-1]
        if not items:
            ax.set_visible(False)
            continue
        ax.barh([i[0] for i in items], [i[1] for i in items], color="#1f4e79")
        ax.set_title(title.replace("1. ", "").replace("2. ", "").replace("3. ", "").replace("4. ", ""), fontsize=10)
        ax.tick_params(labelsize=7)
    fig.suptitle("Most Asked Topics (from downloaded Tier-1 papers)", fontsize=12)
    fig.tight_layout()
    p = CHARTS / "all_topics_one.png"
    fig.savefig(p, dpi=140)
    plt.close(fig)
    paths.append(p)
    return paths


def styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("Cover", parent=ss["Title"], fontSize=18, leading=22, spaceAfter=10))
    ss.add(ParagraphStyle("HSub", parent=ss["Heading1"], fontSize=14, textColor=colors.HexColor("#0d47a1"), spaceBefore=8, spaceAfter=6))
    ss.add(ParagraphStyle("HTopic", parent=ss["Heading2"], fontSize=12, textColor=colors.HexColor("#1565c0"), spaceBefore=10, spaceAfter=6))
    ss.add(ParagraphStyle("Meta", parent=ss["Normal"], fontSize=8.5, textColor=colors.HexColor("#1f4e79"), spaceAfter=2))
    ss.add(ParagraphStyle("Stem", parent=ss["Normal"], fontSize=9.5, leading=12, spaceAfter=2))
    ss.add(ParagraphStyle("Opt", parent=ss["Normal"], fontSize=9, leading=11, leftIndent=8, spaceAfter=1))
    ss.add(ParagraphStyle("Sol", parent=ss["Normal"], fontSize=8.5, leading=11, textColor=colors.HexColor("#1b5e20"), leftIndent=6, spaceAfter=8))
    ss.add(ParagraphStyle("Note", parent=ss["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#424242")))
    return ss


def main() -> None:
    rows = load()
    if not rows:
        raise SystemExit("No questions in DB")
    imgs = charts(rows)
    ss = styles()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )

    shifts = {(r["exam_date"], r["shift"]) for r in rows}
    years = sorted({r["year"] for r in rows if r.get("year")})
    with_ans = sum(1 for r in rows if r.get("answer"))

    story = [
        Paragraph("SSC CGL Tier-1", ss["Cover"]),
        Paragraph("Chapterwise PYQ + Topic Analysis + Answers & Solutions", ss["HSub"]),
        Paragraph(
            f"Years covered: <b>{', '.join(years)}</b> &nbsp;|&nbsp; "
            f"Shifts: <b>{len(shifts)}</b> &nbsp;|&nbsp; "
            f"Questions: <b>{len(rows)}</b> &nbsp;|&nbsp; "
            f"With answer in paper: <b>{with_ans}</b>",
            ss["Note"],
        ),
        Paragraph(
            "Source: full shift papers; topics classified in this project (not copied from coaching chapterwise lists). "
            "Each question shows Q-no, date, shift, time, answer and a short solution.",
            ss["Note"],
        ),
        Spacer(1, 8),
        Paragraph("Topic Frequency Analysis", ss["HSub"]),
        Image(str(imgs[0]), width=6.8 * inch, height=5.0 * inch),
        PageBreak(),
    ]

    # summary tables
    for subj, title in SUBJECTS:
        c = Counter(r["topic"] for r in rows if r["subject"] == subj)
        data = [["Topic", "Q count"]] + [[t, str(n)] for t, n in c.most_common()]
        story.append(Paragraph(title + " — topic count", ss["HTopic"]))
        t = Table(data, colWidths=[4.8 * inch, 1.2 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.Color(0.93, 0.95, 0.98)]),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 8))
    story.append(PageBreak())

    for subj, title in SUBJECTS:
        sub = [r for r in rows if r["subject"] == subj]
        counts = Counter(r["topic"] for r in sub)
        by_topic = defaultdict(list)
        for r in sub:
            by_topic[r["topic"]].append(r)

        story.append(Paragraph(title, ss["HSub"]))
        story.append(Paragraph(f"Total questions in this subject: <b>{len(sub)}</b> (topics sorted by most asked)", ss["Note"]))
        story.append(Spacer(1, 6))

        for topic, _n in counts.most_common():
            qs = by_topic[topic]
            story.append(Paragraph(f"{esc(topic)} ({len(qs)})", ss["HTopic"]))
            for r in qs:
                ans = esc(r.get("answer") or "—")
                meta = (
                    f"<b>Q.{r['q_no']}</b> | {esc(r.get('exam_date') or '')} | "
                    f"Shift {esc(str(r.get('shift') or ''))} | {esc(r.get('shift_time') or '')} | "
                    f"<b>Ans: {ans}</b>"
                )
                block = [Paragraph(meta, ss["Meta"]), Paragraph(esc(r.get("stem") or ""), ss["Stem"])]
                for k, col in [("A", "opt_a"), ("B", "opt_b"), ("C", "opt_c"), ("D", "opt_d")]:
                    val = r.get(col) or ""
                    if not val:
                        continue
                    mark = " <b>✓</b>" if (r.get("answer") or "").upper() == k else ""
                    block.append(Paragraph(f"<b>({k})</b> {esc(val)}{mark}", ss["Opt"]))
                block.append(Paragraph(f"<b>Solution:</b> {esc(r.get('solution') or '')}", ss["Sol"]))
                story.append(KeepTogether(block))
        story.append(PageBreak())

    doc.build(story)
    print("Wrote", OUT)
    print("Questions", len(rows), "shifts", len(shifts))


if __name__ == "__main__":
    main()
