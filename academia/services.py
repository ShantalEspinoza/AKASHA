"""Casos de uso. Las vistas no modifican directamente el ciclo de vida del documento."""

from copy import deepcopy
import re

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import Course, CourseVersion, InstitutionPolicy, Membership, ReviewEvent
from .validation import validate_academic_data


class WorkflowError(ValueError):
    pass


def _next_version_number(course: Course) -> int:
    maximum = course.versions.aggregate(value=Max("number"))["value"]
    return (maximum or 0) + 1


@transaction.atomic
def import_course(*, membership, user, parsed, fallback_code: str, fallback_title: str):
    if membership.user_id != user.pk or membership.role != Membership.Role.TEACHER:
        raise WorkflowError("La importación corresponde a un docente autorizado.")
    code = (parsed.code or fallback_code).strip().upper()
    title = (parsed.title or fallback_title).strip()
    if not code or not title:
        raise WorkflowError("El documento debe incluir código y nombre, o debes indicarlos aparte.")
    if not re.fullmatch(r"[A-Z0-9_-]{1,30}", code):
        raise WorkflowError("El código solo puede contener letras, números, guiones o guion bajo.")
    if len(title) > 180:
        raise WorkflowError("El nombre de la asignatura excede el límite permitido.")

    course = Course.objects.filter(institution=membership.institution, code=code).first()
    if course and course.owner_id != user.pk:
        raise WorkflowError("Esta asignatura ya pertenece a otro docente de la institución.")
    if course is None:
        course = Course.objects.create(
            institution=membership.institution, code=code, title=title, owner=user
        )
    course = Course.objects.select_for_update().get(pk=course.pk)
    if course.title != title:
        raise WorkflowError("El código existe con un nombre distinto; revisa el archivo.")

    previous = course.versions.order_by("-number").first()
    version = CourseVersion.objects.create(
        course=course,
        number=_next_version_number(course),
        based_on=previous,
        created_by=user,
        data={
            "general_objective": parsed.general_objective,
            "units": parsed.units,
            "bibliography": parsed.bibliography,
        },
    )
    return version


@transaction.atomic
def reuse_version(*, version: CourseVersion, user) -> CourseVersion:
    course = Course.objects.select_for_update().get(pk=version.course_id)
    if course.owner_id != user.pk:
        raise WorkflowError("No puedes reutilizar una asignatura ajena.")
    return CourseVersion.objects.create(
        course=course,
        number=_next_version_number(course),
        based_on=version,
        created_by=user,
        data=deepcopy(version.data),
    )


@transaction.atomic
def save_draft(*, version: CourseVersion, data: dict, user) -> None:
    locked = CourseVersion.objects.select_for_update().select_related("course").get(pk=version.pk)
    if locked.course.owner_id != user.pk:
        raise WorkflowError("No puedes editar una asignatura ajena.")
    if locked.status != CourseVersion.Status.DRAFT:
        raise WorkflowError("Esta versión ya fue presentada. Crea una nueva para modificarla.")
    locked.data = deepcopy(data)
    locked.save(update_fields=["data"])


@transaction.atomic
def submit_version(*, version: CourseVersion, user):
    locked = CourseVersion.objects.select_for_update().select_related("course__institution").get(pk=version.pk)
    if locked.course.owner_id != user.pk:
        raise WorkflowError("No puedes presentar una asignatura ajena.")
    if locked.status != CourseVersion.Status.DRAFT:
        raise WorkflowError("Solo es posible presentar una versión en borrador.")
    policy = InstitutionPolicy.objects.get(institution=locked.course.institution)
    issues = validate_academic_data(locked.data, policy.required_fields)
    if issues:
        return issues
    locked.status = CourseVersion.Status.SUBMITTED
    locked.submitted_at = timezone.now()
    locked.policy_revision = policy.revision
    locked.policy_requirements = list(policy.required_fields)
    locked.policy_title_snapshot = policy.title
    locked.save(update_fields=["status", "submitted_at", "policy_revision", "policy_requirements", "policy_title_snapshot"])
    return []


@transaction.atomic
def review_version(*, version: CourseVersion, reviewer, decision: str, note: str) -> None:
    locked = CourseVersion.objects.select_for_update().select_related("course").get(pk=version.pk)
    if not Membership.objects.filter(
        user=reviewer, institution_id=locked.course.institution_id,
        role=Membership.Role.COORDINATOR,
    ).exists():
        raise WorkflowError("Esta revisión corresponde a coordinación de la institución.")
    if locked.status != CourseVersion.Status.SUBMITTED:
        raise WorkflowError("Únicamente se pueden revisar entregas presentadas.")
    if decision not in ReviewEvent.Decision.values:
        raise ValidationError("Resultado de revisión desconocido.")
    if decision == ReviewEvent.Decision.OBSERVED and not note.strip():
        raise WorkflowError("La revisión con observaciones requiere una explicación.")
    ReviewEvent.objects.create(version=locked, reviewer=reviewer, decision=decision, note=note.strip())
    locked.status = decision
    locked.save(update_fields=["status"])
