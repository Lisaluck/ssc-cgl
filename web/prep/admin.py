from django.contrib import admin

from .models import PracticeAttempt, Question


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("exam_date", "shift", "q_no", "subject", "topic", "answer")
    list_filter = ("year", "subject", "topic")
    search_fields = ("stem", "topic", "exam_date")


@admin.register(PracticeAttempt)
class PracticeAttemptAdmin(admin.ModelAdmin):
    list_display = ("created_at", "subject", "topic", "correct", "total", "score")
