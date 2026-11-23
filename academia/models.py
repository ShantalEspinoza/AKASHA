from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Institution(models.Model):
    name = models.CharField("Nombre", max_length=160)
    slug = models.SlugField(unique=True)

    def __str__(self) -> str:
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        TEACHER = "teacher", "Docente"
        COORDINATOR = "coordinator", "Coordinación"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT)
    role = models.CharField(max_length=16, choices=Role.choices)

    def __str__(self) -> str:
        return f"{self.user.username} · {self.get_role_display()}"


class InstitutionPolicy(models.Model):
    REQUIRED_FIELDS = ("general_objective", "units", "bibliography")

    institution = models.OneToOneField(Institution, on_delete=models.CASCADE, related_name="policy")
    revision = models.PositiveIntegerField(default=1)
    required_fields = models.JSONField(default=list)
    title = models.CharField(max_length=120, default="Plantilla académica de demostración")

    def clean(self) -> None:
        if not isinstance(self.required_fields, list):
            raise ValidationError({"required_fields": "Debe ser una lista."})
        if len(set(self.required_fields)) != len(self.required_fields):
            raise ValidationError({"required_fields": "No se admiten campos repetidos."})
        if not set(self.required_fields).issubset(self.REQUIRED_FIELDS):
            raise ValidationError({"required_fields": "Existen campos no reconocidos."})

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.get(pk=self.pk)
            if old.required_fields != self.required_fields or old.title != self.title:
                self.revision = old.revision + 1
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.institution.name} · política {self.revision}"


class Course(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="courses")
    code = models.CharField(max_length=30)
    title = models.CharField(max_length=180)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "code"), name="course_code_per_institution"),
        ]
        ordering = ("code",)

    def __str__(self) -> str:
        return f"{self.code} · {self.title}"


class CourseVersion(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Borrador"
        SUBMITTED = "submitted", "Presentado"
        OBSERVED = "observed", "Con observaciones"
        APPROVED = "approved", "Revisado conforme"

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField()
    based_on = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="derived_versions"
    )
    data = models.JSONField(default=dict)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    policy_revision = models.PositiveIntegerField(null=True, blank=True)
    policy_requirements = models.JSONField(default=list)
    policy_title_snapshot = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        ordering = ("-created_at", "-number")
        constraints = [
            models.UniqueConstraint(fields=("course", "number"), name="version_number_per_course"),
            models.CheckConstraint(condition=Q(number__gte=1), name="positive_version_number"),
        ]

    def clean(self) -> None:
        if self.based_on_id and self.based_on.course_id != self.course_id:
            raise ValidationError("La versión de origen debe pertenecer a la misma asignatura.")

    def __str__(self) -> str:
        return f"{self.course.code} · V{self.number}"


class ReviewEvent(models.Model):
    class Decision(models.TextChoices):
        APPROVED = "approved", "Conforme"
        OBSERVED = "observed", "Con observaciones"

    version = models.ForeignKey(CourseVersion, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=12, choices=Decision.choices)
    note = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.version} · {self.get_decision_display()}"
