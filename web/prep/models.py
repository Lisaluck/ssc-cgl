from django.db import models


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
