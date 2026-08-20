"""Shift/topic analysis helpers for homepage and strategy."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from django.db.models import Count

from .models import PaperAttempt, Question

SUBJECT_LABELS = {
    "reasoning": "Logical Reasoning",
    "ga": "General Awareness",
    "quant": "Quantitative Aptitude",
    "english": "English",
}

SUBJECT_ORDER = [
    ("reasoning", "Logical Reasoning", 25),
    ("quant", "Quantitative Aptitude", 25),
    ("english", "English", 25),
    ("ga", "General Awareness", 25),
]


@dataclass
class TopicStat:
    subject: str
    topic: str
    total_q: int
    shift_count: int
    shift_pct: float
    avg_per_shift: float

    @property
    def expected_marks(self) -> float:
        return round(self.avg_per_shift * 2, 1)


def available_years() -> list[str]:
    return list(
        Question.objects.exclude(year="")
        .values_list("year", flat=True)
        .distinct()
        .order_by("year")
    )


def shift_keys(year: str | None = None):
    qs = Question.objects.exclude(exam_date="")
    if year:
        qs = qs.filter(year=year)
    return qs.values_list("exam_date", "shift").distinct()


def total_shifts(year: str | None = None) -> int:
    return shift_keys(year).count()


def topic_stats(year: str | None = None) -> list[TopicStat]:
    qs = Question.objects.all()
    if year:
        qs = qs.filter(year=year)
    n_shifts = max(total_shifts(year), 1)
    shift_map: dict[tuple[str, str], set[str]] = defaultdict(set)
    q_count: Counter = Counter()

    for subject, topic, exam_date, shift in qs.values_list(
        "subject", "topic", "exam_date", "shift"
    ):
        key = (subject, topic)
        q_count[key] += 1
        if exam_date:
            shift_map[key].add(f"{exam_date}_{shift}")

    stats = []
    for (subject, topic), total in q_count.items():
        sc = len(shift_map[(subject, topic)])
        stats.append(
            TopicStat(
                subject=subject,
                topic=topic,
                total_q=total,
                shift_count=sc,
                shift_pct=round(100.0 * sc / n_shifts, 1),
                avg_per_shift=round(total / n_shifts, 2),
            )
        )
    stats.sort(key=lambda x: (-x.shift_pct, -x.total_q))
    return stats


def get_topic_stat(subject: str, topic: str) -> TopicStat | None:
    for t in topic_stats():
        if t.subject == subject and t.topic == topic:
            return t
    return None


def above_below_average_by_subject(year: str | None = None) -> list[dict]:
    """Per subject: Important (above mean avg/paper) vs Later (at/below mean)."""
    all_stats = [t for t in topic_stats(year) if "Miscellaneous" not in t.topic]
    n = total_shifts(year)
    out = []
    for key, label, section_q in SUBJECT_ORDER:
        items = [t for t in all_stats if t.subject == key]
        if not items:
            out.append(
                {
                    "key": key,
                    "label": label,
                    "section_q": section_q,
                    "mean_avg": 0,
                    "important": [],
                    "later": [],
                    "total_shifts": n,
                    "year": year or "",
                }
            )
            continue
        mean_avg = sum(t.avg_per_shift for t in items) / len(items)
        important = sorted(
            [t for t in items if t.avg_per_shift > mean_avg],
            key=lambda x: (-x.avg_per_shift, -x.shift_pct),
        )
        later = sorted(
            [t for t in items if t.avg_per_shift <= mean_avg],
            key=lambda x: (-x.avg_per_shift, -x.shift_pct),
        )
        out.append(
            {
                "key": key,
                "label": label,
                "section_q": section_q,
                "mean_avg": round(mean_avg, 2),
                "important": important,
                "later": later,
                "total_shifts": n,
                "year": year or "",
            }
        )
    return out


def _trend_label(avgs: list[float]) -> str:
    if len(avgs) < 2:
        return "Stable"
    first, last = avgs[0], avgs[-1]
    if first == 0 and last == 0:
        return "Stable"
    if first == 0:
        return "Rising"
    if last == 0:
        return "Falling"
    if last >= first * 1.15:
        return "Rising"
    if last <= first * 0.85:
        return "Falling"
    return "Stable"


def topic_by_year(subject: str | None = None) -> list[dict]:
    """Avg Q/paper per topic, split by year, with Rising / Stable / Falling."""
    years = available_years()
    if not years:
        return []
    qs = Question.objects.exclude(topic="").exclude(year="")
    if subject:
        qs = qs.filter(subject=subject)

    q_count: Counter = Counter()
    shift_map: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for subj, topic, year, exam_date, shift in qs.values_list(
        "subject", "topic", "year", "exam_date", "shift"
    ):
        if "Miscellaneous" in (topic or ""):
            continue
        q_count[(subj, topic, year)] += 1
        if exam_date:
            shift_map[(subj, topic, year)].add(f"{exam_date}_{shift}")

    n_by_year = {y: max(total_shifts(y), 1) for y in years}
    topics = sorted({(s, t) for (s, t, _y) in q_count})
    rows = []
    for subj, topic in topics:
        cells = []
        avgs: list[float] = []
        for y in years:
            total = q_count.get((subj, topic, y), 0)
            n = n_by_year[y]
            sc = len(shift_map.get((subj, topic, y), set()))
            avg = round(total / n, 2) if n else 0.0
            avgs.append(avg)
            cells.append(
                {
                    "year": y,
                    "avg": avg,
                    "shift_pct": round(100.0 * sc / n, 1) if n else 0,
                    "total_q": total,
                    "bar": 0,
                }
            )
        max_avg = max(avgs) if avgs else 0
        for cell, avg in zip(cells, avgs):
            cell["bar"] = int(round(100.0 * avg / max_avg)) if max_avg else 0
        latest_avg = avgs[-1] if avgs else 0.0
        rows.append(
            {
                "subject": subj,
                "topic": topic,
                "year_cells": cells,
                "trend": _trend_label(avgs),
                "latest_avg": latest_avg,
                "expected_marks": round(latest_avg * 2, 1),
            }
        )
    rows.sort(key=lambda r: (-r["latest_avg"], r["topic"]))
    return rows


def shift_intersection(year: str | None = None) -> dict:
    all_stats = topic_stats(year)
    clean = [t for t in all_stats if "Miscellaneous" not in t.topic]
    n = total_shifts(year)
    subjects = []
    must_do_all = []
    for key, label, section_q in SUBJECT_ORDER:
        items = [t for t in clean if t.subject == key]
        items.sort(key=lambda x: (-x.shift_pct, -x.avg_per_shift, -x.total_q))
        picked = []
        expected = 0.0
        for t in items:
            if t.shift_pct < 45 and len(picked) >= 4:
                break
            picked.append(t)
            expected += t.avg_per_shift
            if len(picked) >= 8 or expected >= 18:
                break
        if len(picked) < 5:
            picked = items[:6]
        cover = round(sum(t.avg_per_shift for t in picked), 1)
        subjects.append(
            {
                "key": key,
                "label": label,
                "section_q": section_q,
                "topics": items[:12],
                "must_do": picked,
                "high": [t for t in items if t.shift_pct >= 80],
                "mid": [t for t in items if 60 <= t.shift_pct < 80],
                "expected": cover,
                "expected_marks": round(cover * 2, 1),
                "topic_count": len(items),
                "cover_line": (
                    f"If you master these {len(picked)} chapters, you cover about "
                    f"{cover} of {section_q} questions in {label}."
                ),
            }
        )
        must_do_all.extend(picked)
    return {
        "total_shifts": n,
        "subjects": subjects,
        "must_do": must_do_all,
        "must_do_count": len(must_do_all),
        "by_subject": {s["key"]: s["must_do"] for s in subjects},
        "year": year or "",
        "years": available_years(),
    }


def home_dashboard(year: str | None = None) -> dict:
    """Must-do packs + year-wise trend rows for the home / analytics UI."""
    inter = shift_intersection(year)
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in topic_by_year():
        bucket = grouped[row["subject"]]
        if len(bucket) < 10:
            bucket.append(row)
    subjects = []
    for s in inter["subjects"]:
        subjects.append({**s, "year_rows": grouped.get(s["key"], [])})
    return {
        "subjects": subjects,
        "years": inter["years"],
        "total_shifts": inter["total_shifts"],
        "year": year or "",
        "must_do_count": inter["must_do_count"],
    }


def score_advice(
    subject: str,
    topic: str,
    correct: int,
    total: int,
    wrong: int | None = None,
) -> dict:
    """Weightage + score recommendation (topic or whole-subject practice)."""
    topic = (topic or "").strip()
    buckets = {b["key"]: b for b in above_below_average_by_subject()}
    bucket = buckets.get(subject) if subject in SUBJECT_LABELS else None
    is_important = False
    avg = 0.0
    shift_pct = 0.0
    mean_avg = float(bucket.get("mean_avg") or 0) if bucket else 0.0
    top_important = []
    if bucket:
        top_important = [t.topic for t in bucket.get("important", [])[:5]]

    if topic:
        stat = get_topic_stat(subject, topic)
        if stat:
            avg = stat.avg_per_shift
            shift_pct = stat.shift_pct
        if bucket and stat:
            is_important = any(t.topic == topic for t in bucket["important"]) or (
                mean_avg and avg > mean_avg
            )

    answered = correct + (wrong if wrong is not None else 0)
    # Preview calls pass correct=0 with total=pool size — treat as no attempt.
    if wrong is None and correct == 0 and total > 0:
        answered = 0
    pct_base = answered if answered else 0
    pct = round(100.0 * correct / pct_base, 1) if pct_base else 0.0
    weak = pct < 50
    mid = 50 <= pct < 75
    strong = pct >= 75
    label = SUBJECT_LABELS.get(subject, subject or "All subjects")
    imp_hint = (
        ("Top Important: " + ", ".join(top_important) + ".")
        if top_important
        else "Open Chapters > pick Important topics first."
    )

    if answered == 0:
        action = "none"
        if wrong is None:
            action_label = "Practice then finish"
            if topic:
                verdict = (
                    f"{'Important' if is_important else 'Later'} chapter — "
                    "finish the set to get a score-based recommendation."
                )
                why = (
                    f"~{avg} Q/paper · {shift_pct}% shifts"
                    + (f" · subject avg ~{mean_avg}" if mean_avg else "")
                )
                level = "danger" if is_important else "later"
            else:
                action_label = "Pick Important chapters"
                verdict = (
                    f"For {label}, practice Important topics first (above subject average)."
                )
                why = imp_hint
                level = "warn"
                is_important = True
        else:
            action_label = "Attempt some questions first"
            verdict = (
                "No scored answers yet (all skipped or no answer key). "
                "Select options, then Finish again for a score-based tip."
            )
            why = imp_hint if not topic else (
                f"{'Important' if is_important else 'Later'} · ~{avg} Q/paper · {shift_pct}% shifts"
            )
            level = "warn" if (is_important or not topic) else "later"
            if not topic:
                is_important = True
    elif not topic:
        # Mixed / subject-only set
        if weak:
            action = "improve_now"
            action_label = "Drill Important chapters next"
            verdict = (
                f"Accuracy {pct}% on this mixed set is low. "
                f"Go to Chapters → {label} and practice Important topics one by one."
            )
            why = imp_hint
            level = "danger"
            is_important = True
        elif mid:
            action = "revise_soon"
            action_label = "Continue chapter-wise Important"
            verdict = (
                f"Accuracy {pct}% is okay. Next: finish weak Important chapters, "
                "then move to Later topics."
            )
            why = imp_hint
            level = "warn"
            is_important = True
        else:
            action = "maintain"
            action_label = "Good — keep Important strong"
            verdict = (
                f"Strong accuracy ({pct}%). Maintain Important chapters with short revision."
            )
            why = imp_hint
            level = "good"
            is_important = True
    elif is_important and weak:
        action = "improve_now"
        action_label = "Improve now — must do"
        verdict = (
            f"Your score is low ({pct}%) on an Important topic. "
            "This chapter comes often in the paper — fix it before moving on."
        )
        why = (
            f"In {label}, this topic averages "
            f"~{avg} Q/paper (subject avg ~{mean_avg}) and appears in {shift_pct}% shifts."
        )
        level = "danger"
    elif is_important and mid:
        action = "revise_soon"
        action_label = "Revise soon — high weightage"
        verdict = (
            f"Score is okay ({pct}%) but this is Important. "
            "One more focused practice is needed to push above 75%."
        )
        why = (
            f"High exam weightage (~{avg} Q/paper, {shift_pct}% shifts). "
            "Don’t leave it half-done."
        )
        level = "warn"
    elif is_important and strong:
        action = "maintain"
        action_label = "Keep light revision"
        verdict = (
            f"Good score ({pct}%) on an Important topic. "
            "Maintain with short weekly revision."
        )
        why = (
            f"This topic is above-average weightage (~{avg} Q/paper). "
            "Staying strong here helps your overall subject score."
        )
        level = "good"
    elif (not is_important) and weak:
        action = "later"
        action_label = "Later — not urgent"
        verdict = (
            f"Score is low ({pct}%), but this topic has lower weightage. "
            "It’s fine to park it for now and return when you have extra time."
        )
        why = (
            f"Below / equal subject average (~{avg} Q/paper vs avg ~{mean_avg}; "
            f"{shift_pct}% shifts). First finish Important chapters."
        )
        level = "later"
    elif (not is_important) and mid:
        action = "later"
        action_label = "Later if time remains"
        verdict = (
            f"Decent score ({pct}%) on a lower-weightage topic. "
            "Priority stays on Important chapters; revisit this only if time left."
        )
        why = (
            f"Lower relative weightage (~{avg} Q/paper). "
            "Improve Important weak areas first."
        )
        level = "later"
    else:
        action = "later"
        action_label = "OK — low priority"
        verdict = (
            f"Strong enough ({pct}%) on a Later topic. "
            "No rush — only brush up if spare time."
        )
        why = f"Lower weightage (~{avg} Q/paper, {shift_pct}% shifts)."
        level = "later"

    wrong_n = wrong if wrong is not None else max(total - correct, 0)
    return {
        "subject": subject,
        "subject_label": label,
        "topic": topic,
        "correct": correct,
        "total": total,
        "pct": pct,
        "marks": round(correct * 2 - wrong_n * 0.5, 1),
        "avg_per_paper": avg,
        "shift_pct": shift_pct,
        "subject_mean_avg": mean_avg,
        "is_important": is_important,
        "action": action,
        "action_label": action_label,
        "verdict": verdict,
        "why": why,
        "level": level,
        "has_advice": True,
    }


def overview() -> dict:
    n_q = Question.objects.count()
    n_shifts = total_shifts()
    years = available_years()
    with_ans = Question.objects.exclude(answer="").count()
    subj_counts = {
        SUBJECT_LABELS.get(r["subject"], r["subject"]): r["c"]
        for r in Question.objects.values("subject").annotate(c=Count("id"))
    }
    return {
        "questions": n_q,
        "shifts": n_shifts,
        "years": years,
        "with_ans": with_ans,
        "subject_counts": subj_counts,
    }


def paper_progress() -> dict:
    """Per-subject timed-paper dashboard. Updates after every paper."""
    attempts = list(PaperAttempt.objects.all())
    by_subj: dict[str, list] = defaultdict(list)
    for a in attempts:
        by_subj[a.subject].append(a)

    last_subj = attempts[0].subject if attempts else "quant"

    def _pack(subject: str, label: str) -> dict:
        rows = by_subj.get(subject, [])
        agg: dict[str, dict] = defaultdict(
            lambda: {"correct": 0, "wrong": 0, "skipped": 0, "asked": 0}
        )
        for a in rows:
            for row in a.topics or []:
                topic = (row.get("topic") or "").strip()
                if not topic:
                    continue
                cell = agg[topic]
                cell["correct"] += int(row.get("correct") or 0)
                cell["wrong"] += int(row.get("wrong") or 0)
                cell["skipped"] += int(row.get("skipped") or 0)
                cell["asked"] += int(row.get("asked") or 0)

        improve, skipped, strong = [], [], []
        for topic, cell in agg.items():
            asked = cell["asked"] or (cell["correct"] + cell["wrong"] + cell["skipped"])
            if asked <= 0:
                continue
            item = {
                "subject": subject,
                "topic": topic,
                "correct": cell["correct"],
                "wrong": cell["wrong"],
                "skipped": cell["skipped"],
                "asked": asked,
                "accuracy": round(100.0 * cell["correct"] / asked, 0) if asked else 0,
            }
            if cell["wrong"] > 0:
                improve.append(item)
            if cell["skipped"] > 0:
                skipped.append(item)
            if cell["correct"] >= 2 and cell["wrong"] == 0:
                strong.append(item)
        improve.sort(key=lambda x: (-x["wrong"], -x["asked"]))
        skipped.sort(key=lambda x: (-x["skipped"], -x["asked"]))
        strong.sort(key=lambda x: (-x["accuracy"], -x["correct"]))
        n = len(rows)
        total_q = sum(a.total for a in rows)
        total_ok = sum(a.correct for a in rows)
        avg_score = round(sum(a.score for a in rows) / n, 1) if n else 0
        accuracy = round(100.0 * total_ok / total_q, 0) if total_q else 0
        return {
            "key": subject,
            "label": label,
            "papers": n,
            "avg_score": avg_score,
            "accuracy": accuracy,
            "improve": improve[:10],
            "skipped": skipped[:10],
            "strong": strong[:8],
            "recent": rows[:6],
            "active": subject == last_subj,
        }

    subjects = [_pack(key, label) for key, label, _n in SUBJECT_ORDER]
    n = len(attempts)
    return {
        "papers": n,
        "avg_score": round(sum(a.score for a in attempts) / n, 1) if n else 0,
        "subjects": subjects,
        "recent": attempts[:8],
    }


def full_paper_review() -> dict:
    """Overall paper review: subject scores, study-first vs later, plain feedback."""
    progress = paper_progress()
    buckets = above_below_average_by_subject()
    important_keys: set[tuple[str, str]] = set()
    for b in buckets:
        for t in b.get("important") or []:
            important_keys.add((b["key"], t.topic))

    SECTION_MAX = 50.0
    subjects = []
    started = []
    for s in progress["subjects"]:
        merged: dict[str, dict] = {}
        for src, kind in ((s["improve"], "wrong"), (s["skipped"], "skip")):
            for row in src:
                cell = merged.setdefault(
                    row["topic"],
                    {
                        "subject": s["key"],
                        "topic": row["topic"],
                        "wrong": 0,
                        "skipped": 0,
                        "asked": 0,
                        "correct": 0,
                        "accuracy": row.get("accuracy") or 0,
                    },
                )
                cell["wrong"] = max(cell["wrong"], row.get("wrong") or 0)
                cell["skipped"] = max(cell["skipped"], row.get("skipped") or 0)
                cell["asked"] = max(cell["asked"], row.get("asked") or 0)
                cell["correct"] = max(cell["correct"], row.get("correct") or 0)
        first, later = [], []
        for topic, cell in merged.items():
            cell["pyq"] = "Important" if (s["key"], topic) in important_keys else "Later"
            cell["missed"] = cell["wrong"] + cell["skipped"]
            if cell["pyq"] == "Important" and cell["missed"] > 0:
                first.append(cell)
            elif cell["missed"] > 0:
                later.append(cell)
        first.sort(key=lambda x: (-x["missed"], -x["asked"]))
        later.sort(key=lambda x: (-x["missed"], -x["asked"]))
        avg = s["avg_score"]
        if not s["papers"]:
            level, verdict = "empty", "Not started"
        elif avg >= 32:
            level, verdict = "good", "On track"
        elif avg >= 20:
            level, verdict = "ok", "Can improve"
        else:
            level, verdict = "weak", "Needs work"
        packed = {
            **s,
            "max_score": SECTION_MAX,
            "bar": min(100, int(round(100.0 * avg / SECTION_MAX))) if s["papers"] else 0,
            "level": level,
            "verdict": verdict,
            "study_first": first[:8],
            "study_later": later[:8],
        }
        subjects.append(packed)
        if s["papers"]:
            started.append(packed)

    weakest = min(started, key=lambda x: x["avg_score"]) if started else None
    strongest = max(started, key=lambda x: x["avg_score"]) if started else None
    projected = round(sum(x["avg_score"] for x in started), 1) if started else 0
    missing = 4 - len(started)
    feedback = []
    if not started:
        feedback.append("Solve one 15-minute section to unlock this review.")
    else:
        feedback.append(
            f"You have solved {progress['papers']} section paper{'s' if progress['papers'] != 1 else ''}. "
            f"Your average section score is {progress['avg_score']} / {SECTION_MAX:.0f}."
        )
        if started:
            bits = [f"{x['label']}: {x['avg_score']}/{SECTION_MAX:.0f}" for x in started]
            feedback.append("Subject scores — " + "; ".join(bits) + ".")
        if weakest:
            feedback.append(
                f"Focus on {weakest['label']} first ({weakest['avg_score']}/{SECTION_MAX:.0f}, {weakest['accuracy']}% accuracy)."
            )
        if strongest and strongest is not weakest:
            feedback.append(f"{strongest['label']} is your stronger section right now.")
        first_topics = [t for x in started for t in x["study_first"]][:5]
        if first_topics:
            names = ", ".join(t["topic"] for t in first_topics)
            feedback.append(
                f"Study first (Important in PYQ, and you are missing them): {names}."
            )
        if missing:
            leftover = [x["label"] for x in subjects if not x["papers"]]
            feedback.append(
                "Start these sections next: " + ", ".join(leftover) + ". A full Tier-1 paper is 4 sections (200 marks)."
            )
        else:
            feedback.append(
                f"Projected full paper from your section averages: about {projected} / 200 marks."
            )

    study_first = []
    study_later = []
    seen = set()
    for s in started:
        for t in s["study_first"]:
            key = (t["subject"], t["topic"])
            if key not in seen:
                seen.add(key)
                study_first.append({**t, "subject_label": s["label"]})
        for t in s["study_later"]:
            key = (t["subject"], t["topic"])
            if key not in seen:
                seen.add(key)
                study_later.append({**t, "subject_label": s["label"]})
    return {
        "papers": progress["papers"],
        "avg_score": progress["avg_score"],
        "section_max": int(SECTION_MAX),
        "projected": projected,
        "missing": missing,
        "subjects": subjects,
        "started": len(started),
        "weakest": weakest,
        "strongest": strongest,
        "feedback": feedback,
        "study_first": study_first[:12],
        "study_later": study_later[:12],
        "recent": progress["recent"],
    }
