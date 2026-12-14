from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tasks", "0003_features"),
    ]

    operations = [
        migrations.AddField(
            model_name="taskassignment",
            name="viewed_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Ko‘rilgan vaqti"),
        ),
    ]
