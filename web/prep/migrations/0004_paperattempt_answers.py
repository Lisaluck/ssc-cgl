from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("prep", "0003_paperattempt"),
    ]

    operations = [
        migrations.AddField(
            model_name="paperattempt",
            name="answers",
            field=models.JSONField(default=dict),
        ),
    ]
