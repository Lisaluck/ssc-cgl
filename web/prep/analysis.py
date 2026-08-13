"""Shift/topic analysis helpers for homepage and strategy."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from django.db.models import Count

from .models import Question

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


def shift_keys():
    return (
        Question.objects.exclude(exam_date="")
        .values_list("exam_date", "shift")
        .distinct()
    )


def total_shifts() -> int:
    return shift_keys().count()


def topic_stats() -> list[TopicStat]:
    n_shifts = max(total_shifts(), 1)
    shift_map: dict[tuple[str, str], set[str]] = defaultdict(set)
    q_count: Counter = Counter()

    for subject, topic, exam_date, shift in Question.objects.values_list(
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


def above_below_average_by_subject() -> list[dict]:
    """Per subject: Important (above mean avg/paper) vs Later (at/below mean)."""
    all_stats = [t for t in topic_stats() if "Miscellaneous" not in t.topic]
    n = total_shifts()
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
            }
        )
    return out


def shift_intersection() -> dict:
    all_stats = topic_stats()
    clean = [t for t in all_stats if "Miscellaneous" not in t.topic]
    n = total_shifts()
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
        subjects.append(
            {
                "key": key,
                "label": label,
                "section_q": section_q,
                "topics": items[:12],
                "must_do": picked,
                "high": [t for t in items if t.shift_pct >= 80],
                "mid": [t for t in items if 60 <= t.shift_pct < 80],
                "expected": round(sum(t.avg_per_shift for t in picked), 1),
                "topic_count": len(items),
            }
        )
        must_do_all.extend(picked)
    return {
        "total_shifts": n,
        "subjects": subjects,
        "must_do": must_do_all,
        "must_do_count": len(must_do_all),
        "by_subject": {s["key"]: s["must_do"] for s in subjects},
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
    years = list(
        Question.objects.exclude(year="")
        .values_list("year", flat=True)
        .distinct()
        .order_by("year")
    )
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
