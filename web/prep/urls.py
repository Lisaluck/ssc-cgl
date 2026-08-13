from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("analytics/", views.analytics_page, name="analytics"),
    path("intersection/", views.intersection_page, name="intersection"),
    path("chapters/", views.chapters, name="chapters"),
    path("topic/", views.topic_prep, name="topic_prep"),
    path("practice/", views.practice, name="practice"),
    path("practice/submit/", views.submit_practice, name="submit_practice"),
    path("practice/ai-solution/", views.ai_solution, name="ai_solution"),
    path("shifts/", views.shifts, name="shifts"),
    path("shifts/<str:exam_date>/<str:shift>/", views.shift_detail, name="shift_detail"),
]
