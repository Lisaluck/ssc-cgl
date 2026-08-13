import json
import random
from urllib.parse import unquote

from django.conf import settings
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .analysis import (
    SUBJECT_LABELS,
    above_below_average_by_subject,
    overview,
    score_advice,
    shift_intersection,
)
from .models import PracticeAttempt, Question
from .ai_solution import generate_solution_text


def home(request):
    analytics = above_below_average_by_subject()
    ctx = {
        "overview": overview(),
        "analytics": analytics,
        "intersection": shift_intersection(),
        "subject_labels": SUBJECT_LABELS,
        "recent_attempts": PracticeAttempt.objects.all()[:6],
    }
    return render(request, "prep/home.html", ctx)


def analytics_page(request):
    return render(
        request,
        "prep/analytics.html",
        {
            "overview": overview(),
            "analytics": above_below_average_by_subject(),
            "subject_labels": SUBJECT_LABELS,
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
        },
    )


def chapters(request):
    subject = request.GET.get("subject", "")
    qs = Question.objects.all()
    if subject in SUBJECT_LABELS:
        qs = qs.filter(subject=subject)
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
            "subject_labels": SUBJECT_LABELS,
            "analytics_map": analytics_map,
        },
    )


def _question_payload(q: Question) -> dict:
    return {
        "id": q.id,
        "stem": q.stem,
        "options": {"A": q.opt_a, "B": q.opt_b, "C": q.opt_c, "D": q.opt_d},
        "answer": (q.answer or "").strip().upper(),
        "solution": q.solution or "",
        "meta": f"Q.{q.q_no} | {q.exam_date} | Shift {q.shift} | {q.shift_time}",
        "topic": q.topic,
        "subject": q.subject,
        "subject_label": SUBJECT_LABELS.get(q.subject, q.subject),
    }


def topic_prep(request):
    subject = request.GET.get("subject", "")
    topic = unquote(request.GET.get("topic", ""))
    if subject not in SUBJECT_LABELS or not topic:
        return render(
            request,
            "prep/topic_prep.html",
            {
                "error": "Pick a subject and topic from Chapters.",
                "questions_json": "[]",
                "subject": subject,
                "topic": topic,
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
    questions = list(qs)
    advice_preview = score_advice(subject, topic, 0, max(len(questions), 1))
    sol_count = sum(1 for q in questions if (q.solution or "").strip())
    return render(
        request,
        "prep/topic_prep.html",
        {
            "questions_json": json.dumps([_question_payload(q) for q in questions]),
            "count": len(questions),
            "solutions_count": sol_count,
            "subject": subject,
            "topic": topic,
            "subject_label": SUBJECT_LABELS.get(subject, subject),
            "subject_labels": SUBJECT_LABELS,
            "weightage": advice_preview,
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False),
            "error": "",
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
    sol_count = sum(1 for q in questions if (q.solution or "").strip())

    return render(
        request,
        "prep/practice.html",
        {
            "questions_json": json.dumps([_question_payload(q) for q in questions]),
            "count": len(questions),
            "solutions_count": sol_count,
            "subject": subject,
            "topic": topic,
            "n": n,
            "subject_labels": SUBJECT_LABELS,
            "subject_label": SUBJECT_LABELS.get(subject, "All subjects"),
            "ai_enabled": getattr(settings, "AI_SOLUTION_ENABLED", False),
        },
    )


@require_POST
def submit_practice(request):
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
                "solution": q.solution,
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
    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)

    qid = data.get("question_id")
    if not qid:
        return JsonResponse({"ok": False, "error": "Missing question_id."}, status=400)

    q = get_object_or_404(Question, pk=int(qid))
    if (q.solution or "").strip():
        return JsonResponse({"ok": True, "solution": q.solution, "source": "db"})

    if not getattr(settings, "AI_SOLUTION_ENABLED", False):
        return JsonResponse(
            {
                "ok": False,
                "error": "In-app AI not set up. Use Search / Perplexity / ChatGPT buttons, or set GROQ_API_KEY / OPENAI_API_KEY.",
            },
            status=503,
        )

    text, err = generate_solution_text(q)
    if err or not text:
        return JsonResponse({"ok": False, "error": err or "AI returned empty."}, status=502)
    return JsonResponse({"ok": True, "solution": text, "source": "ai"})


def shifts(request):
    rows = (
        Question.objects.exclude(exam_date="")
        .values("year", "exam_date", "shift", "shift_time")
        .annotate(c=Count("id"))
        .order_by("-exam_date", "shift")
    )
    return render(
        request, "prep/shifts.html", {"shifts": rows, "subject_labels": SUBJECT_LABELS}
    )


def shift_detail(request, exam_date: str, shift: str):
    qs = Question.objects.filter(exam_date=exam_date, shift=shift).order_by("q_no")
    topic_c = qs.values("subject", "topic").annotate(c=Count("id")).order_by("-c")
    return render(
        request,
        "prep/shift_detail.html",
        {
            "exam_date": exam_date,
            "shift": shift,
            "questions": qs,
            "topic_c": topic_c,
            "subject_labels": SUBJECT_LABELS,
        },
    )
