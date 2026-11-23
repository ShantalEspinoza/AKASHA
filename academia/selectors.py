"""Consultas con alcance institucional y visibilidad según el estado documental."""

from django.shortcuts import get_object_or_404

from .models import Course, CourseVersion, Membership


def visible_courses(membership: Membership):
    queryset = Course.objects.filter(institution=membership.institution)
    if membership.role == Membership.Role.TEACHER:
        queryset = queryset.filter(owner=membership.user)
    else:
        queryset = queryset.filter(
            versions__status__in=[
                CourseVersion.Status.SUBMITTED,
                CourseVersion.Status.OBSERVED,
                CourseVersion.Status.APPROVED,
            ]
        ).distinct()
    return queryset.select_related("owner", "institution")


def visible_course_or_404(membership: Membership, pk: int) -> Course:
    return get_object_or_404(visible_courses(membership), pk=pk)


def visible_versions(membership: Membership):
    queryset = CourseVersion.objects.filter(course__in=visible_courses(membership))
    if membership.role == Membership.Role.COORDINATOR:
        queryset = queryset.exclude(status=CourseVersion.Status.DRAFT)
    return queryset


def visible_version_or_404(membership: Membership, pk: int) -> CourseVersion:
    return get_object_or_404(
        visible_versions(membership).select_related("course", "course__institution", "created_by"),
        pk=pk,
    )
