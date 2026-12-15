from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("oferta", "0002_evaluaciones_restricciones"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PoliticaOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("low_occupancy_pct", models.PositiveSmallIntegerField(default=60)),
                ("high_occupancy_pct", models.PositiveSmallIntegerField(default=95)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("institution", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="offer_policy", to="academia.institution")),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="EvidenciaOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("category", models.CharField(choices=[("horarios", "Horarios"), ("contratos", "Disponibilidad y contratos docentes"), ("continuidad", "Continuidad académica"), ("infraestructura", "Infraestructura y aulas")], max_length=25)),
                ("reference", models.CharField(max_length=140)),
                ("description", models.TextField(max_length=800)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("verified_at", models.DateTimeField(blank=True, null=True)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="evidences", to="oferta.evaluacionescenario")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offer_evidences_created", to=settings.AUTH_USER_MODEL)),
                ("verified_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="offer_evidences_verified", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("created_at", "pk")},
        ),
        migrations.CreateModel(
            name="DecisionOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("result", models.CharField(choices=[("revisar", "Continuar revisión"), ("ajustar", "Solicitar ajustes"), ("descartar", "Descartar hipótesis"), ("preliminar", "Validar preliminarmente para planificación")], max_length=20)),
                ("justification", models.TextField(max_length=1500)),
                ("evaluation_snapshot", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="decisions", to="oferta.evaluacionescenario")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at", "-pk")},
        ),
    ]
