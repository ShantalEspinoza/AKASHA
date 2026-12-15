from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.db.models import F, Q


class Migration(migrations.Migration):
    dependencies = [
        ("oferta", "0003_oferta_workflow"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AulaOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=24, verbose_name="Código interno")),
                ("description", models.CharField(blank=True, max_length=120, verbose_name="Descripción")),
                ("capacity", models.PositiveIntegerField(verbose_name="Capacidad declarada")),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offer_classrooms", to="academia.institution")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("code", "pk"), "constraints": [
                models.UniqueConstraint(fields=("institution", "code"), name="offer_unique_room_by_institution"),
                models.CheckConstraint(condition=Q(capacity__gte=1), name="offer_room_capacity_positive"),
            ]},
        ),
        migrations.CreateModel(
            name="AsignacionAulaOferta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("weekday", models.CharField(choices=[("lun", "Lunes"), ("mar", "Martes"), ("mie", "Miércoles"), ("jue", "Jueves"), ("vie", "Viernes"), ("sab", "Sábado"), ("dom", "Domingo")], max_length=3)),
                ("start_time", models.TimeField()),
                ("end_time", models.TimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="room_assignments", to="oferta.evaluacionescenario")),
                ("group", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="proposed_room_assignments", to="oferta.grupooferta")),
                ("room", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="proposed_assignments", to="oferta.aulaoferta")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_offer_room_assignments", to=settings.AUTH_USER_MODEL)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="cancelled_offer_room_assignments", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("weekday", "start_time", "pk"), "constraints": [
                models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="offer_time_range_valid"),
            ]},
        ),
    ]
