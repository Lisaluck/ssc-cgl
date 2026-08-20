from django.conf import settings
from django.db import models
from django.utils import timezone


class Question(models.Model):
    qid = models.CharField(max_length=80, unique=True)
    year = models.CharField(max_length=8, blank=True, db_index=True)
    exam_date = models.CharField(max_length=16, blank=True, db_index=True)
    shift = models.CharField(max_length=4, blank=True)
    shift_time = models.CharField(max_length=40, blank=True)
    q_no = models.IntegerField(default=0)
    subject = models.CharField(max_length=32, db_index=True)
    topic = models.CharField(max_length=80, db_index=True)
    confidence = models.FloatField(default=0)
    stem = models.TextField()
    opt_a = models.TextField(blank=True)
    opt_b = models.TextField(blank=True)
    opt_c = models.TextField(blank=True)
    opt_d = models.TextField(blank=True)
    answer = models.CharField(max_length=4, blank=True)
    solution = models.TextField(blank=True)
    source_file = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["exam_date", "shift", "q_no"]

    def __str__(self):
        return f"{self.exam_date} S{self.shift} Q{self.q_no}"

    @property
    def has_answer(self):
        return bool((self.answer or "").strip())

    @property
    def real_solution(self) -> str:
        text = (self.solution or "").strip()
        if not text:
            return ""
        fake = (
            "apply the correct formula, compute carefully",
            "identify the pattern/rule and eliminate options",
            "use grammar/vocabulary rules; choose the option",
            "recall the relevant static/current GK fact",
            "Answer: not printed in this source PDF",
        )
        if any(m in text for m in fake):
            return ""
        return text


class PracticeAttempt(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    subject = models.CharField(max_length=32, blank=True)
    topic = models.CharField(max_length=80, blank=True)
    total = models.IntegerField(default=0)
    correct = models.IntegerField(default=0)
    wrong = models.IntegerField(default=0)
    skipped = models.IntegerField(default=0)
    score = models.FloatField(default=0)  # +2 / -0.5 style marks

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.correct}/{self.total}"


class PaperAttempt(models.Model):
    """One timed shift-section (e.g. 25 Quant Q, 15 min)."""

    created_at = models.DateTimeField(auto_now_add=True)
    exam_date = models.CharField(max_length=16, db_index=True)
    shift = models.CharField(max_length=4)
    year = models.CharField(max_length=8, blank=True)
    subject = models.CharField(max_length=32, db_index=True)
    total = models.IntegerField(default=0)
    correct = models.IntegerField(default=0)
    wrong = models.IntegerField(default=0)
    skipped = models.IntegerField(default=0)
    score = models.FloatField(default=0)
    duration_sec = models.IntegerField(default=0)
    topics = models.JSONField(default=list)
    answers = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.exam_date} S{self.shift} {self.subject} {self.correct}/{self.total}"


class Subscription(models.Model):
    PLAN_MONTHLY = "monthly"
    PLAN_SIX = "six_month"
    PLAN_CHOICES = [
        (PLAN_MONTHLY, "1 month ₹69"),
        (PLAN_SIX, "6 months ₹149"),
    ]
    STATUS_PENDING = "pending"
    STATUS_ACTIVE = "active"
    STATUS_REJECTED = "rejected"
    STATUS_EXPIRED = "expired"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_EXPIRED, "Expired"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions"
    )
    plan = models.CharField(max_length=16, choices=PLAN_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    amount = models.PositiveIntegerField()
    utr = models.CharField(max_length=64, db_index=True)
    note = models.CharField(max_length=200, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} {self.plan} {self.status}"

    @property
    def is_live(self):
        return self.status == self.STATUS_ACTIVE and self.expires_at and self.expires_at > timezone.now()
