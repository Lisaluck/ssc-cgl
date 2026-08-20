from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("prep", "0002_subscription"),
    ]

    operations = [
        migrations.CreateModel(
            name="PaperAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("exam_date", models.CharField(db_index=True, max_length=16)),
                ("shift", models.CharField(max_length=4)),
                ("year", models.CharField(blank=True, max_length=8)),
                ("subject", models.CharField(db_index=True, max_length=32)),
                ("total", models.IntegerField(default=0)),
                ("correct", models.IntegerField(default=0)),
                ("wrong", models.IntegerField(default=0)),
                ("skipped", models.IntegerField(default=0)),
                ("score", models.FloatField(default=0)),
                ("duration_sec", models.IntegerField(default=0)),
                ("topics", models.JSONField(default=list)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
