from django.contrib import admin

from .models import PracticeAttempt, Question, Subscription, PaperAttempt


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("exam_date", "shift", "q_no", "subject", "topic", "answer")
    list_filter = ("year", "subject", "topic")
    search_fields = ("stem", "topic", "exam_date")


@admin.register(PracticeAttempt)
class PracticeAttemptAdmin(admin.ModelAdmin):
    list_display = ("created_at", "subject", "topic", "correct", "total", "score")


@admin.register(PaperAttempt)
class PaperAttemptAdmin(admin.ModelAdmin):
    list_display = ("created_at", "exam_date", "shift", "subject", "correct", "total", "score")
    list_filter = ("subject", "year")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "amount", "status", "utr", "expires_at", "created_at")
    list_filter = ("status", "plan")
    search_fields = ("user__username", "utr", "user__email")
    actions = ["mark_active"]

    @admin.action(description="Activate selected (backup)")
    def mark_active(self, request, queryset):
        from .payments import activate_subscription, send_user_mail

        for sub in queryset:
            if sub.status != Subscription.STATUS_ACTIVE:
                activate_subscription(sub)
                send_user_mail(sub, "active")
