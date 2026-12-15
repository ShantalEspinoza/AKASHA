from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("oferta", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="evaluacionescenario",
            name="constraint_checks",
            field=models.JSONField(default=dict, blank=True),
        ),
    ]
