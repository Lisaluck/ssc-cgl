from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import urlencode

from .analysis import SUBJECT_LABELS, above_below_average_by_subject, overview
from .current_affairs import all_months
from .models import Question


SUBJECT_SEO = {
    "quant": {
        "slug": "ssc-cgl-quant-pyq",
        "h1": "SSC CGL Quantitative Aptitude PYQ",
        "title": "SSC CGL Quant PYQ chapterwise | Maths previous year questions",
        "description": "SSC CGL Quantitative Aptitude previous year questions chapterwise — arithmetic, algebra, geometry. Hindi + English PYQ practice.",
    },
    "ga": {
        "slug": "ssc-cgl-gs-pyq",
        "h1": "SSC CGL General Awareness / GS PYQ",
        "title": "SSC CGL GS PYQ | General Awareness previous year questions",
        "description": "SSC CGL General Awareness previous year papers chapterwise — static GK, current, science. PYQ topic list.",
    },
    "english": {
        "slug": "ssc-cgl-english-pyq",
        "h1": "SSC CGL English PYQ",
        "title": "SSC CGL English PYQ chapterwise | previous year questions",
        "description": "SSC CGL English previous year questions — grammar, vocab, comprehension. Chapterwise PYQ.",
    },
    "reasoning": {
        "slug": "ssc-cgl-reasoning-pyq",
        "h1": "SSC CGL Reasoning PYQ",
        "title": "SSC CGL Reasoning PYQ | Logical Reasoning previous year questions",
        "description": "SSC CGL Logical Reasoning previous year questions chapterwise — puzzles, series, coding-decoding.",
    },
}

SLUG_TO_SUBJECT = {v["slug"]: k for k, v in SUBJECT_SEO.items()}


def robots_txt(request):
    sitemap = request.build_absolute_uri(reverse("sitemap"))
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /login/\n"
        "Disallow: /signup/\n"
        "Disallow: /logout/\n"
        "Disallow: /pay/\n"
        "Disallow: /admin/\n"
        "Disallow: /practice/submit/\n"
        f"Sitemap: {sitemap}\n"
    )
    return HttpResponse(body, content_type="text/plain")


def sitemap_xml(request):
    def loc(name, **kwargs):
        url = request.build_absolute_uri(reverse(name, kwargs=kwargs) if kwargs else reverse(name))
        return url

    urls = [
        loc("home"),
        loc("analytics"),
        loc("intersection"),
        loc("chapters"),
        loc("shifts"),
        loc("current_affairs"),
    ]
    for m in all_months():
        urls.append(request.build_absolute_uri(reverse("current_affairs_month", kwargs={"month": m.slug})))
    for meta in SUBJECT_SEO.values():
        urls.append(request.build_absolute_uri(f"/{meta['slug']}/"))

    topics = (
        Question.objects.exclude(topic="")
        .values_list("subject", "topic")
        .distinct()[:400]
    )
    for subject, topic in topics:
        if subject not in SUBJECT_LABELS:
            continue
        q = urlencode({"subject": subject, "topic": topic})
        urls.append(request.build_absolute_uri(f"{reverse('topic_prep')}?{q}"))

    xml_urls = "".join(f"  <url><loc>{u.replace('&', '&amp;')}</loc></url>\n" for u in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{xml_urls}</urlset>\n"
    )
    return HttpResponse(xml, content_type="application/xml")


def subject_landing(request, slug: str):
    subject = SLUG_TO_SUBJECT.get(slug)
    if not subject:
        return render(request, "prep/subject_landing.html", {"error": True}, status=404)
    meta = SUBJECT_SEO[subject]
    analytics = {b["key"]: b for b in above_below_average_by_subject()}
    block = analytics.get(subject, {})
    topics = (
        Question.objects.filter(subject=subject)
        .exclude(topic="")
        .values("topic")
        .order_by("topic")
        .distinct()
    )
    return render(
        request,
        "prep/subject_landing.html",
        {
            "meta": meta,
            "subject": subject,
            "subject_label": SUBJECT_LABELS[subject],
            "block": block,
            "topics": topics,
            "overview": overview(),
            "page_title": meta["title"],
            "meta_description": meta["description"],
        },
    )
