"""Datos ficticios para ejecutar la demostración local (DEBUG=True únicamente)."""

import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from academia.models import Institution, InstitutionPolicy, Membership


class Command(BaseCommand):
    help = "Crea usuarios de demostración con contraseñas aleatorias; solo en desarrollo local."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Los datos demo solo se crean con DJANGO_DEBUG=True.")
        institution, _ = Institution.objects.get_or_create(
            slug="institucion-demo", defaults={"name": "Institución demostrativa"}
        )
        InstitutionPolicy.objects.get_or_create(
            institution=institution,
            defaults={
                "title": "Programa de asignatura · Plantilla demostrativa",
                "required_fields": ["general_objective", "units", "bibliography"],
            },
        )
        user_model = get_user_model()
        for name, role in (
            ("docente_demo", Membership.Role.TEACHER),
            ("coordinacion_demo", Membership.Role.COORDINATOR),
        ):
            if user_model.objects.filter(username=name).exists():
                self.stdout.write(f"{name}: ya existe; su contraseña no ha cambiado.")
                continue
            password = secrets.token_urlsafe(16)
            user = user_model.objects.create_user(username=name, password=password)
            Membership.objects.create(user=user, institution=institution, role=role)
            self.stdout.write(f"{name} | contraseña local temporal: {password}")
        self.stdout.write(self.style.SUCCESS("Institución y usuarios demo listos."))
