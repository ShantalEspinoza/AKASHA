from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .exporter import build_docx
from .forms import CourseDataForm, ReviewForm, UploadForm
from .models import CourseVersion, InstitutionPolicy
from .parser import DocumentParseError, parse_docx
from .permissions import (
    can_edit_version,
    require_coordinator,
    require_membership,
    require_teacher,
)
from .selectors import (
    visible_course_or_404,
    visible_courses,
    visible_version_or_404,
    visible_versions,
)
from .services import WorkflowError, import_course, reuse_version, review_version, save_draft, submit_version
from .validation import validate_academic_data


def _page(request, template: str, context: dict):
    context["membership"] = require_membership(request.user)
    return render(request, template, context)


@login_required
def home(request):
    membership = require_membership(request.user)
    courses = list(
        visible_courses(membership).prefetch_related(
            Prefetch(
                "versions",
                queryset=visible_versions(membership).order_by("-number"),
                to_attr="visible_versions",
            )
        )
    )
    rows = []
    for course in courses:
        latest = course.visible_versions[0] if course.visible_versions else None
        rows.append({"course": course, "latest": latest})
    counts = {
        "courses": len(rows),
        "submitted": sum(row["latest"] is not None and row["latest"].status == "submitted" for row in rows),
        "observed": sum(row["latest"] is not None and row["latest"].status == "observed" for row in rows),
        "approved": sum(row["latest"] is not None and row["latest"].status == "approved" for row in rows),
    }
    return _page(request, "academia/home.html", {"rows": rows, "counts": counts})


@login_required
def upload(request):
    membership = require_membership(request.user)
    require_teacher(membership)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            parsed = parse_docx(form.cleaned_data["document"].read())
            version = import_course(
                membership=membership,
                user=request.user,
                parsed=parsed,
                fallback_code=form.cleaned_data["fallback_code"],
                fallback_title=form.cleaned_data["fallback_title"],
            )
        except (DocumentParseError, WorkflowError) as exc:
            form.add_error("document", str(exc))
        else:
            messages.success(request, "Información reconocida. Revisa los campos antes de presentarla.")
            return redirect("edit_version", pk=version.pk)
    return _page(request, "academia/upload.html", {"form": form})


@login_required
def course_detail(request, pk):
    membership = require_membership(request.user)
    course = visible_course_or_404(membership, pk)
    versions = (
        visible_versions(membership).filter(course=course)
        .select_related("based_on")
        .order_by("-number")
    )
    return _page(request, "academia/course_detail.html", {"course": course, "versions": versions})


@login_required
def version_detail(request, pk):
    membership = require_membership(request.user)
    version = visible_version_or_404(membership, pk)
    policy = InstitutionPolicy.objects.get(institution=membership.institution)
    required_fields = (
        version.policy_requirements
        if version.policy_revision is not None
        else policy.required_fields
    )
    issues = validate_academic_data(version.data, required_fields)
    return _page(request, "academia/version_detail.html", {
        "version": version,
        "issues": issues,
        "reviews": version.reviews.select_related("reviewer").all(),
        "can_edit": can_edit_version(membership, version),
        "policy": policy,
        "display_policy_revision": version.policy_revision or policy.revision,
    })


@login_required
def edit_version(request, pk):
    membership = require_membership(request.user)
    version = visible_version_or_404(membership, pk)
    if not can_edit_version(membership, version):
        raise PermissionDenied
    if version.status != CourseVersion.Status.DRAFT:
        messages.warning(request, "Esta versión es histórica. Reutilízala para editar una nueva.")
        return redirect("version_detail", pk=pk)
    if request.method == "POST":
        form = CourseDataForm(request.POST)
    else:
        form = CourseDataForm(academic_data=version.data)
    if request.method == "POST" and form.is_valid():
        try:
            save_draft(version=version, data=form.academic_data(), user=request.user)
        except WorkflowError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Cambios guardados en el borrador.")
            return redirect("version_detail", pk=pk)
    return _page(request, "academia/edit_version.html", {"version": version, "form": form})


@login_required
@require_POST
def submit(request, pk):
    membership = require_membership(request.user)
    version = visible_version_or_404(membership, pk)
    if not can_edit_version(membership, version):
        raise PermissionDenied
    try:
        issues = submit_version(version=version, user=request.user)
    except WorkflowError as exc:
        messages.error(request, str(exc))
    else:
        if issues:
            messages.error(request, "No se presentó: " + " ".join(issue.message for issue in issues))
        else:
            messages.success(request, "Versión presentada a coordinación.")
    return redirect("version_detail", pk=pk)


@login_required
@require_POST
def reuse(request, pk):
    membership = require_membership(request.user)
    version = visible_version_or_404(membership, pk)
    if not can_edit_version(membership, version):
        raise PermissionDenied
    next_version = reuse_version(version=version, user=request.user)
    messages.success(request, f"Versión {next_version.number} creada sin alterar la anterior.")
    return redirect("edit_version", pk=next_version.pk)


@login_required
def export(request, pk):
    membership = require_membership(request.user)
    version = visible_version_or_404(membership, pk)
    policy = InstitutionPolicy.objects.get(institution=membership.institution)
    document = build_docx(
        version=version,
        institution_name=membership.institution.name,
        policy_title=version.policy_title_snapshot or policy.title,
    )
    response = HttpResponse(
        document, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="akasha-{version.course.code.lower()}-v{version.number}.docx"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def review(request, pk):
    membership = require_membership(request.user)
    require_coordinator(membership)
    version = visible_version_or_404(membership, pk)
    if version.status != CourseVersion.Status.SUBMITTED:
        messages.error(request, "Solo es posible revisar versiones presentadas.")
        return redirect("version_detail", pk=pk)
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            review_version(
                version=version,
                reviewer=request.user,
                decision=form.cleaned_data["decision"],
                note=form.cleaned_data["note"],
            )
        except WorkflowError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Revisión registrada y disponible en el historial.")
            return redirect("version_detail", pk=pk)
    return _page(request, "academia/review.html", {"form": form, "version": version})
