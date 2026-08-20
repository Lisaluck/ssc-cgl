from django.urls import path

from . import account, seo, views

urlpatterns = [
    path("", views.home, name="home"),
    path("review/", views.paper_review, name="paper_review"),
    path("analytics/", views.analytics_page, name="analytics"),
    path("intersection/", views.intersection_page, name="intersection"),
    path("chapters/", views.chapters, name="chapters"),
    path("topic/", views.topic_prep, name="topic_prep"),
    path("practice/", views.practice, name="practice"),
    path("practice/submit/", views.submit_practice, name="submit_practice"),
    path("practice/ai-solution/", views.ai_solution, name="ai_solution"),
    path("shifts/", views.shifts, name="shifts"),
    path("shifts/<str:exam_date>/<str:shift>/", views.shift_detail, name="shift_detail"),
    path("paper/", views.paper_solve, name="paper_solve"),
    path("paper/submit/", views.submit_paper, name="submit_paper"),
    path("paper/result/<int:attempt_id>/", views.paper_result, name="paper_result"),
    path("current-affairs/", views.current_affairs, name="current_affairs"),
    path("current-affairs/<slug:month>/pdf/", views.current_affairs_pdf, name="current_affairs_pdf"),
    path("current-affairs/<slug:month>/", views.current_affairs_month, name="current_affairs_month"),
    path("signup/", account.signup, name="signup"),
    path("login/", account.login_view, name="login"),
    path("logout/", account.logout_view, name="logout"),
    path("pricing/", account.pricing, name="pricing"),
    path("pay/action/<str:token>/", account.pay_action, name="pay_action"),
    path("robots.txt", seo.robots_txt, name="robots"),
    path("sitemap.xml", seo.sitemap_xml, name="sitemap"),
    path("<slug:slug>/", seo.subject_landing, name="subject_landing"),
]
