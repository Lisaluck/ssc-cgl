import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand

from django.conf import settings

from prep.models import Question

SRC_CANDIDATES = [
    Path(settings.BASE_DIR) / "seed" / "questions.sqlite",
    Path(__file__).resolve().parents[4] / "data" / "db" / "questions.sqlite",
]


class Command(BaseCommand):
    help = "Load questions from the PYQ sqlite into Django DB"

    def handle(self, *args, **options):
        src = next((p for p in SRC_CANDIDATES if p.exists()), None)
        if not src:
            self.stderr.write("Source DB not found. Looked in: " + ", ".join(str(p) for p in SRC_CANDIDATES))
            return
        conn = sqlite3.connect(src)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM questions").fetchall()
        conn.close()

        Question.objects.all().delete()
        batch = []
        for r in rows:
            stem = (r["stem"] or "").strip()
            if len(stem) < 8:
                continue
            batch.append(
                Question(
                    qid=r["id"],
                    year=r["year"] or "",
                    exam_date=r["exam_date"] or "",
                    shift=str(r["shift"] or ""),
                    shift_time=r["shift_time"] or "",
                    q_no=r["q_no"] or 0,
                    subject=r["subject"] or "",
                    topic=r["topic"] or "",
                    confidence=r["confidence"] or 0,
                    stem=stem,
                    opt_a=r["opt_a"] or "",
                    opt_b=r["opt_b"] or "",
                    opt_c=r["opt_c"] or "",
                    opt_d=r["opt_d"] or "",
                    answer=(r["answer"] or "").strip().upper(),
                    solution=r["solution"] or "",
                    source_file=r["source_file"] or "",
                )
            )
            if len(batch) >= 500:
                Question.objects.bulk_create(batch, ignore_conflicts=True)
                batch = []
        if batch:
            Question.objects.bulk_create(batch, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Loaded {Question.objects.count()} questions"))
