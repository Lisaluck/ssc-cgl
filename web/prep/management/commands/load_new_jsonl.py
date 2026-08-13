"""Load extracted JSONL files into Django without wiping existing rows."""
from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand

from prep.models import Question

EXTRACT = Path(__file__).resolve().parents[4] / "data" / "extracted"


class Command(BaseCommand):
    help = "Upsert questions from data/extracted/*.jsonl"

    def add_arguments(self, parser):
        parser.add_argument("--year-prefix", default="", help="Only load files starting with year e.g. 2021")

    def handle(self, *args, **options):
        pref = options["year_prefix"]
        files = sorted(EXTRACT.glob("*.jsonl"))
        if pref:
            files = [f for f in files if f.name.startswith(pref)]
        added = updated = skipped = 0
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                stem = (r.get("stem") or "").strip()
                if len(stem) < 8:
                    skipped += 1
                    continue
                qid = r.get("id") or f"{r.get('exam_date')}_S{r.get('shift')}_Q{int(r.get('q_no') or 0):03d}"
                defaults = {
                    "year": r.get("year") or "",
                    "exam_date": r.get("exam_date") or "",
                    "shift": str(r.get("shift") or ""),
                    "shift_time": r.get("shift_time") or "",
                    "q_no": int(r.get("q_no") or 0),
                    "subject": r.get("subject") or "",
                    "topic": r.get("topic") or "",
                    "confidence": float(r.get("confidence") or 0),
                    "stem": stem,
                    "opt_a": (r.get("options") or {}).get("A", ""),
                    "opt_b": (r.get("options") or {}).get("B", ""),
                    "opt_c": (r.get("options") or {}).get("C", ""),
                    "opt_d": (r.get("options") or {}).get("D", ""),
                    "answer": (r.get("answer") or "").strip().upper(),
                    "solution": r.get("solution") or "",
                    "source_file": r.get("source_file") or path.name,
                }
                existing = Question.objects.filter(qid=qid).first()
                if existing and existing.answer and not defaults["answer"]:
                    defaults["answer"] = existing.answer
                    defaults["solution"] = existing.solution or defaults["solution"]
                obj, created = Question.objects.update_or_create(qid=qid, defaults=defaults)
                if created:
                    added += 1
                else:
                    updated += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"added={added} updated={updated} skipped={skipped} total={Question.objects.count()}"
            )
        )
