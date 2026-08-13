"""Export analysis + chapterwise PDFs with answers and solutions."""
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
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "db" / "questions.sqlite"
OUT = ROOT / "out"
CHARTS = ROOT / "charts"

SUBJECTS = {
    "reasoning": "General Intelligence and Reasoning",
    "ga": "General Awareness",
    "quant": "Quantitative Aptitude",
    "english": "English Comprehension",
}


def load_rows() -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT * FROM questions
            WHERE length(trim(coalesce(stem,''))) >= 8
               OR length(trim(coalesce(opt_a,''))) >= 1
            ORDER BY exam_date, shift, q_no
            """
        )
    ]
    conn.close()
    return rows


def esc(s: str) -> str:
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def make_charts(rows: list[dict]) -> dict[str, Path]:
    CHARTS.mkdir(parents=True, exist_ok=True)
    paths = {}
    for subj, title in SUBJECTS.items():
        c = Counter(r["topic"] for r in rows if r["subject"] == subj)
        if not c:
            continue
        items = c.most_common(15)
        labels = [i[0] for i in items][::-1]
        vals = [i[1] for i in items][::-1]
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.barh(labels, vals, color="#1f4e79")
        ax.set_title(f"{title} — Most Asked Topics (from downloaded papers)")
        ax.set_xlabel("Number of questions")
        fig.tight_layout()
        p = CHARTS / f"{subj}_topics.png"
        fig.savefig(p, dpi=140)
        plt.close(fig)
        paths[subj] = p

    # overall year coverage
    yc = Counter(r["year"] for r in rows if r.get("year"))
    if yc:
        fig, ax = plt.subplots(figsize=(8, 4))
        years = sorted(yc)
        ax.bar(years, [yc[y] for y in years], color="#2e7d32")
        ax.set_title("Questions extracted by year")
        ax.set_ylabel("Questions")
        fig.tight_layout()
        p = CHARTS / "by_year.png"
        fig.savefig(p, dpi=140)
        plt.close(fig)
        paths["by_year"] = p
    return paths


def styles():
    ss = getSampleStyleSheet()
    ss.add(
        ParagraphStyle(
            name="Meta",
            parent=ss["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#1f4e79"),
            spaceAfter=4,
        )
    )
    ss.add(
        ParagraphStyle(
            name="QStem",
            parent=ss["Normal"],
            fontSize=10,
            leading=13,
            spaceAfter=4,
        )
    )
    ss.add(
        ParagraphStyle(
            name="Sol",
            parent=ss["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1b5e20"),
            leftIndent=8,
            spaceAfter=10,
        )
    )
    ss.add(
        ParagraphStyle(
            name="TopicH",
            parent=ss["Heading2"],
            fontSize=14,
            textColor=colors.HexColor("#0d47a1"),
            spaceBefore=12,
            spaceAfter=8,
        )
    )
    return ss


def export_analysis(rows: list[dict], charts: dict[str, Path]) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "Topic_Frequency_Analysis.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=0.7 * inch, rightMargin=0.7 * inch)
    ss = styles()
    story = [
        Paragraph("SSC CGL Tier-1 Topic Frequency Analysis (2021–2025)", ss["Title"]),
        Paragraph(
            "Built from full shift papers, then self-classified by topic. "
            "Not copied from any website chapterwise compilation.",
            ss["Normal"],
        ),
        Spacer(1, 12),
    ]
    shifts = {(r["exam_date"], r["shift"]) for r in rows}
    story.append(Paragraph(f"Papers/shifts covered: <b>{len(shifts)}</b>", ss["Normal"]))
    story.append(Paragraph(f"Total questions extracted: <b>{len(rows)}</b>", ss["Normal"]))
    story.append(Spacer(1, 10))
    if "by_year" in charts:
        story.append(Image(str(charts["by_year"]), width=6.5 * inch, height=3.2 * inch))
        story.append(Spacer(1, 12))

    for subj, title in SUBJECTS.items():
        story.append(Paragraph(title, ss["Heading1"]))
        c = Counter(r["topic"] for r in rows if r["subject"] == subj)
        data = [["Topic", "Count", "% of subject"]]
        total = sum(c.values()) or 1
        for topic, n in c.most_common():
            data.append([topic, str(n), f"{100 * n / total:.1f}%"])
        t = Table(data, colWidths=[3.8 * inch, 1 * inch, 1.2 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.Color(0.93, 0.95, 0.98)]),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 8))
        if subj in charts:
            story.append(Image(str(charts[subj]), width=6.5 * inch, height=3.9 * inch))
        story.append(PageBreak())

    doc.build(story)
    return path


def export_subject(rows: list[dict], subject: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    title = SUBJECTS[subject]
    path = OUT / f"{subject.capitalize()}_Chapterwise_PYQ_with_Solutions.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=0.65 * inch, rightMargin=0.65 * inch)
    ss = styles()
    sub = [r for r in rows if r["subject"] == subject]
    counts = Counter(r["topic"] for r in sub)
    by_topic = defaultdict(list)
    for r in sub:
        by_topic[r["topic"]].append(r)

    story = [
        Paragraph(f"SSC CGL Tier-1 — {title}", ss["Title"]),
        Paragraph("Chapterwise PYQs with Answer + Solution", ss["Heading2"]),
        Paragraph(
            "Each question shows Q-no, exam date, shift, time, correct answer, and a short solution. "
            "Source: full shift papers; topics classified by this project.",
            ss["Normal"],
        ),
        Spacer(1, 8),
        Paragraph(f"Total questions in this PDF: <b>{len(sub)}</b>", ss["Normal"]),
        PageBreak(),
    ]

    for topic, _n in counts.most_common():
        qs = sorted(by_topic[topic], key=lambda r: (r["exam_date"] or "", r["shift"] or "", r["q_no"] or 0))
        story.append(Paragraph(f"{topic} ({len(qs)} questions)", ss["TopicH"]))
        for r in qs:
            meta = (
                f"<b>Q.{r['q_no']}</b> | {esc(r.get('exam_date') or '')} | "
                f"Shift {esc(r.get('shift') or '')} | {esc(r.get('shift_time') or '')} | "
                f"<b>Ans: {esc(r.get('answer') or '—')}</b>"
            )
            story.append(Paragraph(meta, ss["Meta"]))
            story.append(Paragraph(esc(r.get("stem") or ""), ss["QStem"]))
            opts = []
            for k, col in [("A", "opt_a"), ("B", "opt_b"), ("C", "opt_c"), ("D", "opt_d")]:
                val = r.get(col) or ""
                if val:
                    mark = " ✓" if (r.get("answer") or "").upper() == k else ""
                    opts.append(f"<b>({k})</b> {esc(val)}{mark}")
            if opts:
                story.append(Paragraph("<br/>".join(opts), ss["QStem"]))
            story.append(Paragraph(f"<b>Solution:</b> {esc(r.get('solution') or '')}", ss["Sol"]))
        story.append(PageBreak())

    doc.build(story)
    return path


def main() -> None:
    rows = load_rows()
    if not rows:
        raise SystemExit("No questions in DB. Run extract.py first.")
    charts = make_charts(rows)
    analysis = export_analysis(rows, charts)
    print("Wrote", analysis)
    for subj in SUBJECTS:
        p = export_subject(rows, subj)
        print("Wrote", p)


if __name__ == "__main__":
    main()
