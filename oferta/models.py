from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from academia.models import Course, Institution


class OfertaCarga(models.Model):
    """Fotografía inmutable de datos agregados de un periodo, no una oferta oficial."""

    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="offer_snapshots")
    period = models.CharField("Periodo", max_length=32)
    source_sha256 = models.CharField(max_length=64)
    original_filename = models.CharField(max_length=180)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self):
        return f"{self.institution} · {self.period} · carga {self.pk}"


class GrupoOferta(models.Model):
    snapshot = models.ForeignKey(OfertaCarga, on_delete=models.CASCADE, related_name="groups")
    career = models.CharField("Carrera", max_length=120)
    subject_code = models.CharField("Código", max_length=30)
    subject_name = models.CharField("Asignatura", max_length=160)
    section = models.CharField("Grupo", max_length=25)
    students = models.PositiveIntegerField("Inscritos")
    capacity = models.PositiveIntegerField("Capacidad")
    teaching_cost_bs = models.DecimalField("Costo estimado Bs", max_digits=12, decimal_places=2)
    source_course = models.ForeignKey(Course, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ("career", "subject_code", "section")
        constraints = [
            models.UniqueConstraint(fields=("snapshot", "career", "subject_code", "section"), name="offer_unique_group_per_snapshot"),
            models.CheckConstraint(condition=Q(capacity__gte=1), name="offer_positive_capacity"),
            models.CheckConstraint(condition=Q(students__lte=F("capacity")), name="offer_enrollment_within_capacity"),
            models.CheckConstraint(condition=Q(teaching_cost_bs__gte=0), name="offer_nonnegative_cost"),
        ]

    def clean(self):
        errors = {}
        if self.capacity is not None and self.students is not None and self.students > self.capacity:
            errors["students"] = "Los inscritos no pueden superar la capacidad en este piloto."
        if self.source_course_id and self.snapshot_id and self.source_course.institution_id != self.snapshot.institution_id:
            errors["source_course"] = "La asignatura vinculada pertenece a otra institución."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.subject_code} · {self.section}"


class EvaluacionEscenario(models.Model):
    """Hipótesis registrada; no es aprobación ni modificación de la oferta."""

    snapshot = models.ForeignKey(OfertaCarga, on_delete=models.CASCADE, related_name="assessments")
    career = models.CharField(max_length=120)
    subject_code = models.CharField(max_length=30)
    retained_group_ids = models.JSONField(default=list)
    enrollment = models.PositiveIntegerField()
    proposed_capacity = models.PositiveIntegerField()
    baseline_cost_bs = models.DecimalField(max_digits=14, decimal_places=2)
    proposed_cost_bs = models.DecimalField(max_digits=14, decimal_places=2)
    capacity_compatible = models.BooleanField(default=False)
    explanation = models.TextField(max_length=800)
    # Declaraciones del evaluador: no constituyen verificación documental independiente.
    constraint_checks = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)


class ComentarioPiloto(models.Model):
    """Feedback voluntario de usuarios autorizados durante el piloto."""

    snapshot = models.ForeignKey(OfertaCarga, on_delete=models.CASCADE, related_name="pilot_feedback")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    helpfulness = models.PositiveSmallIntegerField()
    observation = models.TextField(max_length=600, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(helpfulness__gte=1) & Q(helpfulness__lte=5), name="offer_feedback_rating_range")]
        ordering = ("-created_at",)


class PoliticaOferta(models.Model):
    """Umbrales de revisión por institución; no son reglas de matrícula oficiales."""

    institution = models.OneToOneField(Institution, on_delete=models.PROTECT, related_name="offer_policy")
    low_occupancy_pct = models.PositiveSmallIntegerField(default=60)
    high_occupancy_pct = models.PositiveSmallIntegerField(default=95)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if not (0 <= self.low_occupancy_pct < self.high_occupancy_pct <= 100):
            raise ValidationError("Los límites de ocupación deben cumplir 0 ≤ mínimo < máximo ≤ 100.")


class EvidenciaOferta(models.Model):
    """Referencia a evidencia institucional, sin adjuntar información personal."""

    class Tipo(models.TextChoices):
        HORARIOS = "horarios", "Horarios"
        CONTRATOS = "contratos", "Disponibilidad y contratos docentes"
        CONTINUIDAD = "continuidad", "Continuidad académica"
        INFRAESTRUCTURA = "infraestructura", "Infraestructura y aulas"

    assessment = models.ForeignKey(EvaluacionEscenario, on_delete=models.PROTECT, related_name="evidences")
    category = models.CharField(max_length=25, choices=Tipo.choices)
    reference = models.CharField(max_length=140)
    description = models.TextField(max_length=800)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="offer_evidences_created")
    created_at = models.DateTimeField(auto_now_add=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="offer_evidences_verified")
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("created_at", "pk")


class DecisionOferta(models.Model):
    """Acto humano inmutable: decisión de estudio, no ejecución de la oferta."""

    class Resultado(models.TextChoices):
        REVISAR = "revisar", "Continuar revisión"
        AJUSTAR = "ajustar", "Solicitar ajustes"
        DESCARTAR = "descartar", "Descartar hipótesis"
        PRELIMINAR = "preliminar", "Validar preliminarmente para planificación"

    assessment = models.ForeignKey(EvaluacionEscenario, on_delete=models.PROTECT, related_name="decisions")
    result = models.CharField(max_length=20, choices=Resultado.choices)
    justification = models.TextField(max_length=1500)
    evaluation_snapshot = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-pk")


class AulaOferta(models.Model):
    """Catálogo institucional para SIMULAR uso de aulas; no es una reserva oficial."""

    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="offer_classrooms")
    code = models.CharField("Código interno", max_length=24)
    description = models.CharField("Descripción", max_length=120, blank=True)
    capacity = models.PositiveIntegerField("Capacidad declarada")
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("code", "pk")
        constraints = [
            models.UniqueConstraint(fields=("institution", "code"), name="offer_unique_room_by_institution"),
            models.CheckConstraint(condition=Q(capacity__gte=1), name="offer_room_capacity_positive"),
        ]

    def __str__(self):
        return f"{self.code} ({self.capacity} plazas)"


class AsignacionAulaOferta(models.Model):
    """Franja propuesta; cancelaciones auditables, sin modificar calendario oficial."""

    class Dia(models.TextChoices):
        LUN = "lun", "Lunes"
        MAR = "mar", "Martes"
        MIE = "mie", "Miércoles"
        JUE = "jue", "Jueves"
        VIE = "vie", "Viernes"
        SAB = "sab", "Sábado"
        DOM = "dom", "Domingo"

    assessment = models.ForeignKey(EvaluacionEscenario, on_delete=models.PROTECT, related_name="room_assignments")
    group = models.ForeignKey(GrupoOferta, on_delete=models.PROTECT, related_name="proposed_room_assignments")
    room = models.ForeignKey(AulaOferta, on_delete=models.PROTECT, related_name="proposed_assignments")
    weekday = models.CharField(max_length=3, choices=Dia.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_offer_room_assignments")
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="cancelled_offer_room_assignments")

    class Meta:
        ordering = ("weekday", "start_time", "pk")
        constraints = [
            models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="offer_time_range_valid"),
        ]

    def clean(self):
        errors = {}
        if self.start_time is not None and self.end_time is not None and self.start_time >= self.end_time:
            errors["end_time"] = "La hora final debe ser posterior a la inicial."
        if self.assessment_id and self.group_id:
            if self.group.snapshot_id != self.assessment.snapshot_id:
                errors["group"] = "El grupo no pertenece a esta evaluación."
            elif self.group_id not in (self.assessment.retained_group_ids or []):
                errors["group"] = "Solo puedes planificar grupos conservados en la hipótesis."
        if self.assessment_id and self.room_id:
            if self.room.institution_id != self.assessment.snapshot.institution_id:
                errors["room"] = "El aula pertenece a otra institución."
            elif not self.room.active:
                errors["room"] = "El aula está desactivada."
        if self.room_id and self.group_id and self.room.capacity < self.group.students:
            errors["room"] = "La capacidad del aula no cubre a los inscritos del grupo."
        if (self.assessment_id and self.group_id and self.room_id
                and self.weekday and self.start_time and self.end_time):
            conflicts = AsignacionAulaOferta.objects.filter(
                assessment_id=self.assessment_id, cancelled_at__isnull=True,
                weekday=self.weekday, start_time__lt=self.end_time, end_time__gt=self.start_time,
            ).exclude(pk=self.pk).filter(Q(group_id=self.group_id) | Q(room_id=self.room_id))
            if conflicts.exists():
                errors["start_time"] = "Existe un cruce horario con este grupo o aula dentro de la misma propuesta."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.group} · {self.room.code} · {self.get_weekday_display()}"


class RecursoDocenteOferta(models.Model):
    """Identificador interno de docente para un borrador; sin datos personales."""

    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="offer_instructors")
    code = models.CharField("Código institucional", max_length=24)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("code", "pk")
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="offer_teacher_code_in_institution")]

    def __str__(self):
        return self.code


class DisponibilidadDocenteOferta(models.Model):
    """Franja semanal DECLARADA para un periodo, no sincronizada con RR. HH."""

    instructor = models.ForeignKey(RecursoDocenteOferta, on_delete=models.PROTECT, related_name="availability")
    period = models.CharField(max_length=32)
    weekday = models.CharField(max_length=3, choices=AsignacionAulaOferta.Dia.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_availability_created")
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="staff_availability_cancelled")

    class Meta:
        ordering = ("period", "weekday", "start_time", "pk")
        constraints = [models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="offer_staff_availability_time_valid")]

    def clean(self):
        errors = {}
        if self.start_time is not None and self.end_time is not None and self.start_time >= self.end_time:
            errors["end_time"] = "La hora final debe ser posterior a la inicial."
        if not self.period or not self.period.strip() or self.period != self.period.strip():
            errors["period"] = "Indica un periodo válido, sin espacios al principio o al final."
        if (self.instructor_id and self.period and self.weekday and self.start_time and self.end_time
                and self.start_time < self.end_time):
            overlapping = DisponibilidadDocenteOferta.objects.filter(
                instructor_id=self.instructor_id, period=self.period, weekday=self.weekday,
                cancelled_at__isnull=True, start_time__lt=self.end_time, end_time__gt=self.start_time,
            ).exclude(pk=self.pk)
            if overlapping.exists():
                errors["start_time"] = "La disponibilidad se solapa con otra franja declarada de este periodo."
        if errors:
            raise ValidationError(errors)


class AsignacionDocenteOferta(models.Model):
    """Asignación docente a una franja de aula del borrador, con historial."""

    slot = models.ForeignKey(AsignacionAulaOferta, on_delete=models.PROTECT, related_name="instructor_assignments")
    instructor = models.ForeignKey(RecursoDocenteOferta, on_delete=models.PROTECT, related_name="proposed_teaching")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_assignments_created")
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="staff_assignments_cancelled")

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [models.UniqueConstraint(
            fields=("slot",), condition=Q(cancelled_at__isnull=True), name="offer_one_active_teacher_per_slot",
        )]

    def clean(self):
        errors = {}
        if self.slot_id and self.instructor_id:
            slot, instructor = self.slot, self.instructor
            if slot.cancelled_at:
                errors["slot"] = "No puedes asignar docentes a una franja retirada."
            if instructor.institution_id != slot.assessment.snapshot.institution_id:
                errors["instructor"] = "El docente pertenece a otra institución."
            if not instructor.active:
                errors["instructor"] = "El recurso docente está desactivado."
            if not DisponibilidadDocenteOferta.objects.filter(
                instructor=instructor, period=slot.assessment.snapshot.period,
                weekday=slot.weekday, start_time__lte=slot.start_time, end_time__gte=slot.end_time,
                cancelled_at__isnull=True,
            ).exists():
                errors["instructor"] = "No hay disponibilidad declarada que cubra íntegramente esta franja y periodo."
            overlapping = AsignacionDocenteOferta.objects.filter(
                instructor=instructor, cancelled_at__isnull=True,
                slot__assessment=slot.assessment, slot__cancelled_at__isnull=True,
                slot__weekday=slot.weekday, slot__start_time__lt=slot.end_time,
                slot__end_time__gt=slot.start_time,
            ).exclude(slot=slot)
            if overlapping.exists():
                errors["instructor"] = "El docente ya tiene otra sesión solapada en esta propuesta."
            if AsignacionDocenteOferta.objects.filter(slot=slot, cancelled_at__isnull=True).exclude(pk=self.pk).exists():
                errors["slot"] = "La franja ya tiene un docente activo; retíralo antes de reasignar."
        if errors:
            raise ValidationError(errors)
