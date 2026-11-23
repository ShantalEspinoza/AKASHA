from django.core.exceptions import PermissionDenied

from .models import Course, CourseVersion, Membership


def require_membership(user) -> Membership:
    if not user.is_authenticated:
        raise PermissionDenied("Se requiere iniciar sesión.")
    try:
        return Membership.objects.select_related("institution").get(user=user)
    except Membership.DoesNotExist as exc:
        raise PermissionDenied("Tu cuenta no tiene una institución asignada.") from exc


def require_teacher(membership: Membership) -> None:
    if membership.role != Membership.Role.TEACHER:
        raise PermissionDenied("Esta acción corresponde a un docente.")


def require_coordinator(membership: Membership) -> None:
    if membership.role != Membership.Role.COORDINATOR:
        raise PermissionDenied("Esta acción corresponde a coordinación.")


def can_view_course(membership: Membership, course: Course) -> bool:
    if course.institution_id != membership.institution_id:
        return False
    return membership.role == Membership.Role.COORDINATOR or course.owner_id == membership.user_id


def can_edit_version(membership: Membership, version: CourseVersion) -> bool:
    return (
        membership.role == Membership.Role.TEACHER
        and version.course.institution_id == membership.institution_id
        and version.course.owner_id == membership.user_id
    )
