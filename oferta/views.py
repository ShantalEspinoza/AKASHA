from collections import defaultdict
import csv
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from academia.permissions import require_coordinator, require_membership

from .comparison import aggregate_by_subject, compare_snapshots
from .csv_import import InvalidOfferCSV
from .forms import AssessmentForm, OfferUploadForm, PilotFeedbackForm
from .findings import evaluate_subject_rows
from .logic import compare_groups
from .models import ComentarioPiloto, EvaluacionEscenario, OfertaCarga
from .services import create_snapshot


def coordinator(request):
    membership = require_membership(request.user)
    require_coordinator(membership)
    return membership


def owned_snapshot(pk, membership):
    return get_object_or_404(OfertaCarga, pk=pk, institution_id=membership.institution_id)


@login_required
def index(request):
    membership = coordinator(request)
    # El piloto exige subir una fotografía preparada por el usuario; la ruta demo antigua
    # se rechaza explícitamente para no registrar datos ficticios con un clic accidental.
    if request.method == "POST" and request.POST.get("intent") == "demo":
        return HttpResponseBadRequest("La carga automática de demostración está deshabilitada. Descarga y sube un CSV preparado.")

    form = OfferUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        uploaded = form.cleaned_data["document"]
        try:
            snapshot = create_snapshot(
                membership=membership,
                user=request.user,
                file_contents=uploaded.read(),
                filename=uploaded.name,
            )
        except InvalidOfferCSV as exc:
            form.add_error("document", str(exc))
        else:
            messages.success(request, "Carga registrada como fotografía independiente. La oferta original no fue modificada.")
            return redirect("offer_detail", pk=snapshot.pk)
    snapshots = (OfertaCarga.objects.filter(institution_id=membership.institution_id)
                 .select_related("created_by").order_by("-created_at", "-id")[:20])
    return render(request, "oferta/index.html", {"membership": membership, "form": form, "snapshots": snapshots})


@login_required
def detail(request, pk):
    membership = coordinator(request)
    snapshot = owned_snapshot(pk, membership)
    groups = list(snapshot.groups.select_related("source_course"))
    by_subject = defaultdict(list)
    for group in groups:
        by_subject[(group.career, group.subject_code, group.subject_name)].append(group)
    rows = []
    for (career, code, name), items in sorted(by_subject.items()):
        enrolled = sum(x.students for x in items)
        capacity = sum(x.capacity for x in items)
        cost = sum((x.teaching_cost_bs for x in items), Decimal("0"))
        query = urlencode({"career": career, "code": code})
        rows.append({
            "career": career, "code": code, "name": name, "groups": len(items),
            "students": enrolled, "capacity": capacity,
            "occupation": round(100 * enrolled / capacity, 1) if capacity else 0,
            "cost": cost, "url": reverse("offer_scenario", kwargs={"pk": snapshot.pk}) + "?" + query,
            "linked": any(i.source_course_id is not None for i in items),
        })
    total_students = sum(g.students for g in groups)
    total_capacity = sum(g.capacity for g in groups)
    total_cost = sum((g.teaching_cost_bs for g in groups), Decimal("0"))
    review_labels = {"pending": "Pendiente", "reviewed": "Revisión declarada", "conflict": "Restricción identificada"}
    assessments = list(snapshot.assessments.select_related("created_by")[:8])
    for assessment in assessments:
        checks = assessment.constraint_checks or {}
        assessment.constraint_summary = [
            (name, review_labels.get(checks.get(key), "Pendiente"))
            for key, name in (("horarios", "Horarios"), ("contratos", "Contratos"), ("continuidad", "Continuidad"), ("infraestructura", "Infraestructura"))
        ]
    previous_snapshots = list(
        OfertaCarga.objects.filter(institution_id=membership.institution_id, period=snapshot.period)
        .exclude(pk=snapshot.pk).order_by("-created_at", "-id")[:30]
    )
    return render(request, "oferta/detail.html", {
        "membership": membership,
        "previous_snapshots": previous_snapshots,
        "snapshot": snapshot,
        "rows": rows,
        "n_groups": len(groups),
        "students": total_students,
        "capacity": total_capacity,
        "occupation": round(total_students / total_capacity * 100, 1) if total_capacity else 0,
        "total_cost": total_cost,
        "findings": evaluate_subject_rows(rows),
        "assessments": assessments,
        "feedback_count": snapshot.pilot_feedback.count(),
        "feedback_form": PilotFeedbackForm(),
    })


@login_required
def scenario(request, pk):
    membership = coordinator(request)
    snapshot = owned_snapshot(pk, membership)
    career, code = request.GET.get("career", ""), request.GET.get("code", "")
    groups = list(snapshot.groups.filter(career=career, subject_code=code).order_by("section"))
    if not groups:
        raise Http404("No existe esa asignatura en la carga de tu institución.")
    form = AssessmentForm(request.POST or None, groups=groups)
    comparison = None
    if request.method == "POST" and form.is_valid():
        try:
            comparison = compare_groups(groups, form.cleaned_data["retained_groups"])
        except ValueError as exc:
            form.add_error("retained_groups", str(exc))
        else:
            if request.POST.get("intent") == "save":
                explanation = (form.cleaned_data["explanation"] or "").strip()
                if len(explanation) < 15:
                    form.add_error("explanation", "Antes de guardar, documenta una restricción de al menos 15 caracteres.")
                else:
                    EvaluacionEscenario.objects.create(
                        snapshot=snapshot,
                        career=career,
                        subject_code=code,
                        retained_group_ids=[int(x) for x in form.cleaned_data["retained_groups"]],
                        enrollment=comparison.enrollment,
                        proposed_capacity=comparison.proposed_capacity,
                        baseline_cost_bs=comparison.baseline_cost,
                        proposed_cost_bs=comparison.proposed_cost,
                        capacity_compatible=comparison.capacity_compatible,
                        explanation=explanation,
                        constraint_checks={
                            "horarios": form.cleaned_data.get("schedule_review") or "pending",
                            "contratos": form.cleaned_data.get("contract_review") or "pending",
                            "continuidad": form.cleaned_data.get("academic_review") or "pending",
                            "infraestructura": form.cleaned_data.get("infrastructure_review") or "pending",
                        },
                        created_by=request.user,
                    )
                    messages.success(request, "Hipótesis registrada para revisión humana. No se modificó la oferta académica.")
                    return redirect("offer_detail", pk=pk)
            elif request.POST.get("intent") != "preview":
                form.add_error(None, "Selecciona Previsualizar o Registrar evaluación.")
    all_group_ids = [str(g.pk) for g in groups]
    baseline = compare_groups(groups, all_group_ids)
    return render(request, "oferta/scenario.html", {
        "membership": membership,
        "snapshot": snapshot,
        "form": form,
        "groups": groups,
        "career": career,
        "code": code,
        "title": groups[0].subject_name,
        "baseline": baseline,
        "comparison": comparison,
        "back_url": reverse("offer_detail", kwargs={"pk": pk}),
    })


@login_required
@require_POST
def feedback(request, pk):
    membership = coordinator(request)
    snapshot = owned_snapshot(pk, membership)
    form = PilotFeedbackForm(request.POST)
    if form.is_valid():
        comment: ComentarioPiloto = form.save(commit=False)
        comment.snapshot = snapshot
        comment.author = request.user
        comment.save()
        messages.success(request, "Gracias. Se registró tu valoración; no se utilizará como una decisión automática.")
    else:
        messages.error(request, "No se pudo guardar el feedback. Selecciona una valoración de 1 a 5.")
    return redirect("offer_detail", pk=pk)


def _csv_safe(value):
    """Neutraliza texto que Excel podría interpretar como fórmula al abrir un CSV."""
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


@login_required
def report(request, pk):
    membership = coordinator(request)
    snapshot = owned_snapshot(pk, membership)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="akasha_resumen_carga_{snapshot.pk}.csv"'
    # BOM de UTF-8: permite leer correctamente los acentos en Excel Windows.
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["periodo", "carrera", "codigo", "asignatura", "grupos", "inscritos", "capacidad", "ocupacion_pct", "costo_docente_bs"])
    for item in aggregate_by_subject(snapshot).values():
        writer.writerow([
            _csv_safe(snapshot.period), _csv_safe(item.career), _csv_safe(item.code),
            _csv_safe(item.name), item.groups, item.students, item.capacity,
            str(item.occupation), str(item.cost),
        ])
    return response


@login_required
def compare(request, pk):
    membership = coordinator(request)
    snapshot = owned_snapshot(pk, membership)
    try:
        reference = int(request.GET.get("reference", ""))
    except (ValueError, TypeError):
        raise Http404("Selecciona una carga de referencia válida.")
    previous = get_object_or_404(
        OfertaCarga,
        pk=reference,
        institution_id=membership.institution_id,
        period=snapshot.period,
    )
    try:
        differences = compare_snapshots(snapshot, previous)
    except ValueError as exc:
        raise Http404(str(exc)) from exc
    totals = {
        "changed": sum(row.kind == "modified" for row in differences),
        "added": sum(row.kind == "added" for row in differences),
        "removed": sum(row.kind == "removed" for row in differences),
        "unchanged": sum(row.kind == "unchanged" for row in differences),
    }
    return render(request, "oferta/compare.html", {
        "membership": membership, "snapshot": snapshot, "previous": previous,
        "differences": differences, "totals": totals,
    })
