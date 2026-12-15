from django.conf import settings
from django.db import migrations, models
from django.db.models import F, Q
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("oferta", "0004_aulas_propuestas"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RecursoDocenteOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=24, verbose_name="Código institucional")),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offer_instructors", to="academia.institution")),
            ],
            options={"ordering": ("code", "pk"), "constraints": [
                models.UniqueConstraint(fields=("institution", "code"), name="offer_teacher_code_in_institution"),
            ]},
        ),
        migrations.CreateModel(
            name="DisponibilidadDocenteOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("period", models.CharField(max_length=32)),
                ("weekday", models.CharField(max_length=3, choices=[("lun", "Lunes"), ("mar", "Martes"), ("mie", "Miércoles"), ("jue", "Jueves"), ("vie", "Viernes"), ("sab", "Sábado"), ("dom", "Domingo")])),
                ("start_time", models.TimeField()),
                ("end_time", models.TimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="staff_availability_created", to=settings.AUTH_USER_MODEL)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="staff_availability_cancelled", to=settings.AUTH_USER_MODEL)),
                ("instructor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="availability", to="oferta.recursodocenteoferta")),
            ],
            options={"ordering": ("period", "weekday", "start_time", "pk"), "constraints": [
                models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="offer_staff_availability_time_valid"),
            ]},
        ),
        migrations.CreateModel(
            name="AsignacionDocenteOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="staff_assignments_created", to=settings.AUTH_USER_MODEL)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="staff_assignments_cancelled", to=settings.AUTH_USER_MODEL)),
                ("instructor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="proposed_teaching", to="oferta.recursodocenteoferta")),
                ("slot", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="instructor_assignments", to="oferta.asignacionaulaoferta")),
            ],
            options={"ordering": ("-created_at", "-pk"), "constraints": [
                models.UniqueConstraint(fields=("slot",), condition=Q(cancelled_at__isnull=True), name="offer_one_active_teacher_per_slot"),
            ]},
        ),
    ]
