import json
import random
from collections import defaultdict
from urllib.parse import unquote

from django.conf import settings
from django.db.models import Count
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .analysis import (
    SUBJECT_LABELS,
    SUBJECT_ORDER,
    above_below_average_by_subject,
    available_years,
    overview,
    paper_progress,
    full_paper_review,
    score_advice,
    shift_intersection,
)
from .access import user_has_access
from .ai_solution import generate_solution_parts
from .ca_pdf import build_combined_pdf, build_month_pdf
from .current_affairs import all_months, core_months, get_month
from .models import PaperAttempt, PracticeAttempt, Question

PAPER_SECONDS = 15 * 60


def _selected_year(request) -> str:
    y = (request.GET.get("year") or "").strip()
    return y if y in available_years() else ""


def current_affairs(request):
    months = all_months()
    return render(
        request,
        "prep/current_affairs.html",
        {
            "months": months,
            "core": core_months(),
            "page_title": "SSC CGL current affairs last 6 months | PDF",
            "meta_description": "SSC CGL General Awareness current affairs for the last 6 months — schemes, appointments, sports, awards. Read online or download PDF.",
        },
    )


def current_affairs_month(request, month: str):
    data = get_month(month)
    if not data:
        raise Http404("Month not found.")
    return render(
        request,
        "prep/current_affairs_month.html",
        {
            "month": data,
            "months": all_months(),
            "page_title": f"SSC CGL current affairs {data.label} | PDF",
            "meta_description": f"SSC CGL {data.label} current affairs — {data.period}. Exam one-liners with PDF download.",
        },
    )


def current_affairs_pdf(request, month: str):
    if month == "last-6-months":
        pdf = build_combined_pdf()
        filename = "ssc-cgl-current-affairs-feb-jul-2026.pdf"
    else:
        data = get_month(month)
        if not data:
            raise Http404("Month not found.")
        pdf = build_month_pdf(data)
        filename = f"ssc-cgl-current-affairs-{data.slug}.pdf"
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def home(request):
    analytics = above_below_average_by_subject()
    ctx = {
        "overview": overview(),
        "analytics": analytics,
        "intersection": shift_intersection(),
        "subject_labels": SUBJECT_LABELS,
        "recent_attempts": PracticeAttempt.objects.all()[:6],
        "paper_progress": paper_progress(),
        "page_title": "SSC CGL previous year papers | chapterwise PYQ",
        "meta_description": "SSC CGL previous year question papers chapterwise — Quant, Reasoning, English, GS. Important topics, shift analysis, PYQ practice. SSC CGL PYQ Hindi English.",
    }
    return render(request, "prep/home.html", ctx)


def paper_review(request):
    review = full_paper_review()
    return render(
        request,
        "prep/paper_review.html",
        {
            "review": review,
            "subject_labels": SUBJECT_LABELS,
            "page_title": "Full paper review | SSC CGL scores and study plan",
            "meta_description": "See your average paper score by subject, what to improve, and what to study first vs later.",
        },
    )


def analytics_page(request):
    return render(
        request,
        "prep/analytics.html",
        {
            "overview": overview(),
            "analytics": above_below_average_by_subject(),
            "subject_labels": SUBJECT_LABELS,
            "page_title": "SSC CGL important topics analytics | PYQ weightage",
            "meta_description": "SSC CGL subject-wise important vs later topics from previous year papers. Quant, Reasoning, English, GS weightage.",
        },
    )


def intersection_page(request):
    return render(
        request,
        "prep/intersection.html",
        {
            "intersection": shift_intersection(),
            "analytics": above_below_average_by_subject(),
            "subject_labels": SUBJECT_LABELS,
            "overview": overview(),
            "page_title": "SSC CGL shift intersection | topics in every paper",
            "meta_description": "SSC CGL topics that repeat across almost every shift paper. Chapterwise PYQ intersection analysis.",
        },
    )


def chapters(request):
    subject = request.GET.get("subject", "")
    year = _selected_year(request)
    qs = Question.objects.all()
    if subject in SUBJECT_LABELS:
        qs = qs.filter(subject=subject)
    if year:
        qs = qs.filter(year=year)
    topics = (
        qs.values("subject", "topic")
        .annotate(c=Count("id"))
        .order_by("subject", "-c")
    )
    analytics_map = {b["key"]: b for b in above_below_average_by_subject()}
    return render(
        request,
        "prep/chapters.html",
        {
            "topics": topics,
            "subject": subject,
            "year": year,
            "years": available_years(),
            "subject_labels": SUBJECT_LABELS,
            "analytics_map": analytics_map,
            "page_title": "SSC CGL chapterwise previous year questions",
            "meta_description": "All SSC CGL chapters with previous year questions — Quant, Reasoning, English, General Awareness PYQ.",
        },
    )


def _question_payload(q: Question, unlocked: bool = True, exam: bool = False) -> dict:
    data = {
        "id": q.id,
        "stem": q.stem,
        "options": {"A": q.opt_a, "B": q.opt_b, "C": q.opt_c, "D": q.opt_d},
        "meta": f"Q.{q.q_no}" if exam else f"Q.{q.q_no} | {q.exam_date} | Shift {q.shift} | {q.shift_time}",
        "topic": "" if exam else q.topic,
        "subject": q.subject,
        "subject_label": SUBJECT_LABELS.get(q.subject, q.subject),
        "locked": not unlocked,
    }
    if unlocked:
        data["answer"] = (q.answer or "").strip().upper()
        data["solution"] = q.real_solution
    else:
        data["answer"] = ""
        data["solution"] = ""
    return data


def topic_prep(request):
    subject = request.GET.get("subject", "")
    topic = unquote(request.GET.get("topic", ""))
    year = _selected_year(request)
    years = available_years()
    if subject not in SUBJECT_LABELS or not topic:
        return render(
            request,
            "prep/topic_prep.html",
            {
                "error": "Pick a subject and topic from Chapters.",
                "questions_json": "[]",
                "subject": subject,
                "topic": topic,
                "year": year,
                "years": years,
                "subject_labels": SUBJECT_LABELS,
                "count": 0,
                "weightage": None,
            },
        )

    qs = (
        Question.objects.filter(subject=subject, topic=topic)
        .exclude(stem="")
        .order_by("exam_date", "shift", "q_no")
    )
    if year:
        qs = qs.filter(year=year)
    questions = list(qs)
    unlocked = user_has_access(request.user)
    advice_preview = score_advice(subject, topic, 0, max(len(questions), 1))
    sol_count = sum(1 for q in questions if q.real_solution) if unlocked else 0
    sample = questions[0] if questions else None
    return render(
        request,
        "prep/topic_prep.html",
        {
            "questions_json": json.dumps([_question_payload(q, unlocked) for q in questions]),
            "count": len(questions),
            "solutions_count": sol_count,
            "subject": subject,
            "topic": topic,
            "year": year,
            "years": years,
            "subject_label": SUBJECT_LABELS.get(subject, subject),
            "subject_labels": SUBJECT_LABELS,
            "weightage": advice_preview,
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False) and unlocked,
            "error": "",
            "page_title": f"SSC CGL {topic} PYQ with solutions",
            "meta_description": f"SSC CGL {SUBJECT_LABELS.get(subject, subject)} — {topic} previous year questions from all shifts. Chapterwise PYQ practice.",
            "sample_stem": (sample.stem[:180] if sample else ""),
        },
    )


def practice(request):
    subject = request.GET.get("subject", "")
    topic = unquote(request.GET.get("topic", ""))
    n = int(request.GET.get("n", 15) or 15)
    n = max(5, min(n, 50))

    qs = Question.objects.exclude(stem="")
    if subject in SUBJECT_LABELS:
        qs = qs.filter(subject=subject)
    if topic:
        qs = qs.filter(topic=topic)

    # Prefer answered questions for scoring
    keyed = qs.exclude(answer="")
    pool = keyed if keyed.exists() else qs
    ids = list(pool.values_list("id", flat=True)[:3000])
    pick = random.sample(ids, min(n, len(ids))) if ids else []
    questions = list(Question.objects.filter(id__in=pick))
    random.shuffle(questions)
    unlocked = user_has_access(request.user)
    sol_count = sum(1 for q in questions if q.real_solution) if unlocked else 0

    return render(
        request,
        "prep/practice.html",
        {
            "questions_json": json.dumps([_question_payload(q, unlocked) for q in questions]),
            "count": len(questions),
            "solutions_count": sol_count,
            "subject": subject,
            "topic": topic,
            "n": n,
            "subject_labels": SUBJECT_LABELS,
            "subject_label": SUBJECT_LABELS.get(subject, "All subjects"),
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False) and unlocked,
            "page_title": "SSC CGL practice quiz | previous year questions",
            "meta_description": "Free teaser then unlock SSC CGL mixed practice quiz from previous year papers. Quant, Reasoning, English, GS PYQ.",
        },
    )


@require_POST
def submit_practice(request):
    if not user_has_access(request.user):
        return JsonResponse({"ok": False, "error": "Unlock required.", "paywall": True}, status=403)
    data = json.loads(request.body.decode("utf-8"))
    answers = data.get("answers", {})
    subject = data.get("subject", "")
    topic = unquote(data.get("topic", "") or "")

    correct = wrong = skipped = 0
    detail = []
    for qid, chosen in answers.items():
        q = get_object_or_404(Question, pk=int(qid))
        right = (q.answer or "").strip().upper()
        chosen_u = (chosen or "").strip().upper()
        if not chosen_u:
            skipped += 1
            status = "skip"
        elif right and chosen_u == right:
            correct += 1
            status = "ok"
        elif right:
            wrong += 1
            status = "bad"
        else:
            skipped += 1
            status = "no_key"
        detail.append(
            {
                "id": q.id,
                "chosen": chosen_u,
                "answer": right or "—",
                "status": status,
                "solution": q.real_solution,
                "stem": q.stem[:220],
            }
        )

    total = correct + wrong + skipped
    score = correct * 2 - wrong * 0.5
    attempt = PracticeAttempt.objects.create(
        subject=subject,
        topic=topic,
        total=total,
        correct=correct,
        wrong=wrong,
        skipped=skipped,
        score=score,
    )
    # Always return advice — topic-level when set, else subject/mixed tip.
    advice = score_advice(
        subject if subject in SUBJECT_LABELS else "",
        topic,
        correct,
        total,
        wrong=wrong,
    )

    return JsonResponse(
        {
            "attempt_id": attempt.id,
            "total": total,
            "correct": correct,
            "wrong": wrong,
            "skipped": skipped,
            "score": score,
            "detail": detail,
            "advice": advice,
        }
    )


@require_POST
def ai_solution(request):
    """Generate a short explanation when PDF solution is missing (needs API key)."""
    if not user_has_access(request.user):
        return JsonResponse({"ok": False, "error": "Unlock required.", "paywall": True}, status=403)
    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)

    qid = data.get("question_id")
    if not qid:
        return JsonResponse({"ok": False, "error": "Missing question_id."}, status=400)

    q = get_object_or_404(Question, pk=int(qid))
    if q.real_solution:
        return JsonResponse({"ok": True, "solution": q.real_solution, "trick": "", "source": "db"})

    if not getattr(settings, "AI_SOLUTION_ENABLED", False):
        return JsonResponse(
            {
                "ok": False,
                "error": "In-app AI not set up. Use Search / Perplexity / ChatGPT, or set GROQ_API_KEY / OPENAI_API_KEY.",
            },
            status=503,
        )

    parts, err = generate_solution_parts(q)
    if err or not parts:
        return JsonResponse({"ok": False, "error": err or "AI returned empty."}, status=502)
    trick = (parts.get("trick") or "").strip()
    solution = (parts.get("solution") or "").strip()
    saved = []
    if trick:
        saved.append("Short trick:\n" + trick)
    if solution:
        saved.append("Detailed solution:\n" + solution)
    text = "\n\n".join(saved).strip()
    if text:
        q.solution = text
        q.save(update_fields=["solution"])
    return JsonResponse(
        {
            "ok": True,
            "trick": trick,
            "solution": solution,
            "source": "ai",
        }
    )


def shifts(request):
    rows = (
        Question.objects.exclude(exam_date="")
        .values("year", "exam_date", "shift", "shift_time")
        .annotate(c=Count("id"))
        .order_by("-exam_date", "shift")
    )
    return render(
        request, "prep/shifts.html", {
            "shifts": rows,
            "subject_labels": SUBJECT_LABELS,
            "page_title": "SSC CGL all shifts previous year papers",
            "meta_description": "SSC CGL previous year papers by exam date and shift. Topic list per paper.",
        }
    )


def shift_detail(request, exam_date: str, shift: str):
    qs = Question.objects.filter(exam_date=exam_date, shift=shift).order_by("q_no")
    topic_c = qs.values("subject", "topic").annotate(c=Count("id")).order_by("-c")
    section_counts = {
        r["subject"]: r["c"]
        for r in qs.values("subject").annotate(c=Count("id"))
    }
    sections = [
        {
            "key": key,
            "label": label,
            "count": section_counts.get(key, 0),
        }
        for key, label, _n in SUBJECT_ORDER
        if section_counts.get(key, 0)
    ]
    return render(
        request,
        "prep/shift_detail.html",
        {
            "exam_date": exam_date,
            "shift": shift,
            "questions": qs,
            "topic_c": topic_c,
            "sections": sections,
            "subject_labels": SUBJECT_LABELS,
            "page_title": f"SSC CGL {exam_date} Shift {shift} PYQ",
            "meta_description": f"SSC CGL {exam_date} shift {shift} previous year paper topics and questions.",
        },
    )


def _topic_breakdown(questions: list[Question], status_by_id: dict[int, str]) -> list[dict]:
    buckets: dict[str, dict] = defaultdict(
        lambda: {"topic": "", "asked": 0, "correct": 0, "wrong": 0, "skipped": 0}
    )
    for q in questions:
        topic = (q.topic or "Other").strip() or "Other"
        cell = buckets[topic]
        cell["topic"] = topic
        cell["asked"] += 1
        st = status_by_id.get(q.id, "skip")
        if st == "ok":
            cell["correct"] += 1
        elif st == "bad":
            cell["wrong"] += 1
        else:
            cell["skipped"] += 1
    rows = list(buckets.values())
    rows.sort(key=lambda r: (-(r["wrong"] + r["skipped"]), -r["asked"]))
    return rows


def _classify_topics(rows: list[dict]) -> dict:
    improve, skipped, strong = [], [], []
    for row in rows:
        if row["wrong"] > 0:
            improve.append(row)
        if row["skipped"] > 0:
            skipped.append(row)
        if row["correct"] > 0 and row["wrong"] == 0 and row["skipped"] == 0:
            strong.append(row)
    return {"improve": improve, "skipped": skipped, "strong": strong}


def _attempt_review(attempt: PaperAttempt) -> dict:
    questions = list(
        Question.objects.filter(
            exam_date=attempt.exam_date, shift=attempt.shift, subject=attempt.subject
        ).order_by("q_no")
    )
    saved = attempt.answers or {}
    has_saved = bool(saved)
    rows = []
    wrong, skipped = [], []
    for i, q in enumerate(questions, 1):
        chosen = str(saved.get(str(q.id), saved.get(q.id, "")) or "").strip().upper()
        right = (q.answer or "").strip().upper()
        if not has_saved:
            status = "review"
        elif not chosen:
            status = "skip"
        elif right and chosen == right:
            status = "ok"
        elif right:
            status = "bad"
        else:
            status = "skip"
        tag = {
            "ok": "Correct",
            "bad": "Wrong",
            "skip": "Skipped",
            "review": "Review",
        }.get(status, "Review")
        opts = {"A": q.opt_a, "B": q.opt_b, "C": q.opt_c, "D": q.opt_d}
        def _lab(key: str) -> str:
            if not key:
                return "—"
            t = (opts.get(key) or "").strip()
            return f"({key}) {t}" if t else f"({key})"
        row = {
            "q": q,
            "n": i,
            "chosen": chosen,
            "right": right,
            "chosen_label": _lab(chosen),
            "right_label": _lab(right),
            "status": status,
            "tag": tag,
            "has_solution": bool(q.real_solution),
        }
        rows.append(row)
        if status == "bad":
            wrong.append(row)
        if status == "skip":
            skipped.append(row)
    classified = _classify_topics(attempt.topics or [])
    return {
        "rows": rows,
        "wrong": wrong,
        "skipped_q": skipped,
        "has_saved": has_saved,
        "improve": classified["improve"],
        "skipped_topics": classified["skipped"],
        "strong": classified["strong"],
    }


def paper_solve(request):
    exam_date = (request.GET.get("exam_date") or "").strip()
    shift = (request.GET.get("shift") or "").strip()
    subject = (request.GET.get("subject") or "quant").strip()
    if subject not in SUBJECT_LABELS:
        subject = "quant"

    if not exam_date or not shift:
        rows = (
            Question.objects.exclude(exam_date="")
            .values("year", "exam_date", "shift", "shift_time")
            .annotate(c=Count("id"))
            .order_by("-exam_date", "shift")[:50]
        )
        return render(
            request,
            "prep/paper_pick.html",
            {
                "shifts": rows,
                "subject": subject,
                "subject_labels": SUBJECT_LABELS,
                "page_title": "Solve SSC CGL shift paper | 15 min timer",
                "meta_description": "Solve one SSC CGL shift section (25 questions) with a 15 minute timer. Topic analytics after every paper.",
            },
        )

    qs = list(
        Question.objects.filter(exam_date=exam_date, shift=shift, subject=subject).order_by("q_no")
    )
    year = qs[0].year if qs else ""
    payload = [_question_payload(q, unlocked=False, exam=True) for q in qs]
    return render(
        request,
        "prep/paper_solve.html",
        {
            "questions_json": json.dumps(payload),
            "count": len(qs),
            "exam_date": exam_date,
            "shift": shift,
            "year": year,
            "subject": subject,
            "subject_label": SUBJECT_LABELS.get(subject, subject),
            "seconds": PAPER_SECONDS,
            "subject_labels": SUBJECT_LABELS,
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False),
            "page_title": f"Solve {SUBJECT_LABELS.get(subject, subject)} · {exam_date} Shift {shift}",
            "meta_description": f"Timed SSC CGL {exam_date} shift {shift} {SUBJECT_LABELS.get(subject, subject)} PYQ — 15 minutes.",
        },
    )


@require_POST
def submit_paper(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)
    exam_date = (data.get("exam_date") or "").strip()
    shift = str(data.get("shift") or "").strip()
    subject = (data.get("subject") or "").strip()
    answers = data.get("answers") or {}
    try:
        duration_sec = max(0, int(data.get("duration_sec") or 0))
    except (TypeError, ValueError):
        duration_sec = 0

    if subject not in SUBJECT_LABELS or not exam_date or not shift:
        return JsonResponse({"ok": False, "error": "Invalid paper."}, status=400)

    questions = list(
        Question.objects.filter(exam_date=exam_date, shift=shift, subject=subject).order_by("q_no")
    )
    if not questions:
        return JsonResponse({"ok": False, "error": "No questions in this section."}, status=404)

    correct = wrong = skipped = 0
    detail = []
    status_by_id: dict[int, str] = {}
    for q in questions:
        right = (q.answer or "").strip().upper()
        chosen_u = str(answers.get(str(q.id), answers.get(q.id, "")) or "").strip().upper()
        if not chosen_u:
            skipped += 1
            status = "skip"
        elif right and chosen_u == right:
            correct += 1
            status = "ok"
        elif right:
            wrong += 1
            status = "bad"
        else:
            skipped += 1
            status = "no_key"
        status_by_id[q.id] = status
        detail.append(
            {
                "id": q.id,
                "chosen": chosen_u,
                "answer": right or "—",
                "status": status,
                "solution": q.real_solution,
                "stem": q.stem[:220],
                "topic": q.topic,
                "q_no": q.q_no,
            }
        )

    total = correct + wrong + skipped
    score = float(correct * 2 - wrong * 0.5)
    topics = _topic_breakdown(questions, status_by_id)
    classified = _classify_topics(topics)
    attempt = PaperAttempt.objects.create(
        exam_date=exam_date,
        shift=shift,
        year=questions[0].year if questions else "",
        subject=subject,
        total=total,
        correct=correct,
        wrong=wrong,
        skipped=skipped,
        score=score,
        duration_sec=min(duration_sec, PAPER_SECONDS + 5),
        topics=topics,
        answers={str(k): str(v or "").strip().upper() for k, v in answers.items()},
    )
    return JsonResponse(
        {
            "ok": True,
            "attempt_id": attempt.id,
            "total": total,
            "correct": correct,
            "wrong": wrong,
            "skipped": skipped,
            "score": score,
            "duration_sec": attempt.duration_sec,
            "topics": topics,
            "improve": classified["improve"],
            "skipped_topics": classified["skipped"],
            "strong": classified["strong"],
            "detail": detail,
        }
    )


def paper_result(request, attempt_id: int):
    attempt = get_object_or_404(PaperAttempt, pk=attempt_id)
    review = _attempt_review(attempt)
    return render(
        request,
        "prep/paper_result.html",
        {
            "attempt": attempt,
            "subject_label": SUBJECT_LABELS.get(attempt.subject, attempt.subject),
            "subject_labels": SUBJECT_LABELS,
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False),
            "page_title": f"Result · {SUBJECT_LABELS.get(attempt.subject, attempt.subject)} {attempt.exam_date} Shift {attempt.shift}",
            "meta_description": "Review answers and solutions for a solved SSC CGL shift paper.",
            **review,
        },
    )
