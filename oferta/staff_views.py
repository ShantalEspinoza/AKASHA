"""Catálogo docente pseudonimizado y disponibilidades declaradas por periodo e institución."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from academia.permissions import require_coordinator, require_membership
from .forms import DisponibilidadDocenteForm, RecursoDocenteForm
from .models import (
    AsignacionAulaOferta, AsignacionDocenteOferta, DisponibilidadDocenteOferta,
    EvaluacionEscenario, OfertaCarga, RecursoDocenteOferta,
)


def _membership(request):
    membership = require_membership(request.user)
    require_coordinator(membership)
    return membership


def _context(membership, *, teacher_form=None, availability_form=None, selected=None, resource_id=None):
    resources = list(RecursoDocenteOferta.objects.filter(institution_id=membership.institution_id)
                     .prefetch_related("availability").order_by("code", "pk"))
    resources_by_id = {resource.pk: resource for resource in resources}
    if selected is not None:
        # La vista que recibe selected ya lo ha consultado con institution_id.
        current_resource = resources_by_id.get(selected.pk)
    elif resource_id is not None:
        if not isinstance(resource_id, str) or not resource_id.isascii() or not resource_id.isdigit():
            from django.http import Http404
            raise Http404("Identificador de recurso inválido.")
        current_resource = resources_by_id.get(int(resource_id))
        if current_resource is None:
            from django.http import Http404
            raise Http404("Recurso docente no disponible en esta institución.")
    else:
        current_resource = next((r for r in resources if r.active), resources[0] if resources else None)
    recent_periods = list(OfertaCarga.objects.filter(institution_id=membership.institution_id)
                          .order_by("-created_at").values_list("period", flat=True).distinct()[:10])
    active_count = sum(1 for resource in resources if resource.active)
    available_count = sum(1 for resource in resources if resource.active
                          for entry in resource.availability.all() if entry.cancelled_at is None)
    current_availability = (sorted(current_resource.availability.all(),
                                  key=lambda entry: (entry.period, entry.weekday, entry.start_time, entry.pk))
                            if current_resource is not None else [])
    return {
        "membership": membership, "resources": resources, "resources_count": len(resources),
        "active_count": active_count, "available_count": available_count,
        "current_resource": current_resource, "current_availability": current_availability,
        "recent_periods": recent_periods,
        "teacher_form": teacher_form if teacher_form is not None else RecursoDocenteForm(),
        "availability_form": availability_form if availability_form is not None else DisponibilidadDocenteForm(),
        "selected": selected,
    }


@login_required
def staff(request):
    membership = _membership(request)
    if request.method == "POST":
        form = RecursoDocenteForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["code"]
            if RecursoDocenteOferta.objects.filter(institution_id=membership.institution_id, code=code).exists():
                form.add_error("code", "Ya existe un recurso con ese código en tu institución.")
            else:
                try:
                    RecursoDocenteOferta.objects.create(
                        institution_id=membership.institution_id, code=code, created_by=request.user,
                    )
                except IntegrityError:
                    form.add_error("code", "El código ya existe.")
                else:
                    messages.success(request, "Recurso docente registrado para planificación (sin datos personales).")
                    return redirect("offer_staff")
        return render(request, "oferta/staff.html", _context(membership, teacher_form=form), status=400)
    return render(request, "oferta/staff.html", _context(membership, resource_id=request.GET.get("resource")))


@login_required
@require_POST
def add_availability(request, instructor_id):
    membership = _membership(request)
    instructor = get_object_or_404(RecursoDocenteOferta, pk=instructor_id, institution_id=membership.institution_id, active=True)
    form = DisponibilidadDocenteForm(request.POST)
    if form.is_valid():
        entry = DisponibilidadDocenteOferta(instructor=instructor, created_by=request.user, **form.cleaned_data)
        try:
            with transaction.atomic():
                entry.full_clean()
                entry.save()
        except ValidationError as exc:
            if hasattr(exc, "message_dict"):
                for field, errors in exc.message_dict.items():
                    for msg in errors:
                        form.add_error(field if field in form.fields else None, msg)
            else:
                form.add_error(None, exc)
        else:
            messages.success(request, "Disponibilidad declarada registrada para el periodo indicado.")
            return redirect("offer_staff")
    return render(request, "oferta/staff.html", _context(membership, availability_form=form, selected=instructor), status=400)


@login_required
@require_POST
def cancel_availability(request, entry_id):
    membership = _membership(request)
    entry = get_object_or_404(DisponibilidadDocenteOferta, pk=entry_id, instructor__institution_id=membership.institution_id)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Confirma el retiro de la disponibilidad declarada.")
    else:
        changed = DisponibilidadDocenteOferta.objects.filter(pk=entry.pk, cancelled_at__isnull=True).update(
            cancelled_at=timezone.now(), cancelled_by=request.user,
        )
        messages.success(request, "Disponibilidad retirada con historial." if changed else "La disponibilidad ya estaba retirada.")
    return redirect("offer_staff")


@login_required
@require_POST
def deactivate_staff(request, instructor_id):
    membership = _membership(request)
    instructor = get_object_or_404(RecursoDocenteOferta, pk=instructor_id, institution_id=membership.institution_id)
    if request.POST.get("confirm") == "yes":
        RecursoDocenteOferta.objects.filter(pk=instructor.pk).update(active=False)
        messages.success(request, "Recurso desactivado; las asignaciones históricas permanecen registradas.")
    else:
        messages.error(request, "Confirma la desactivación del recurso.")
    return redirect("offer_staff")


def _slot(membership, pk, assessment_id, slot_id):
    snapshot = get_object_or_404(OfertaCarga, pk=pk, institution_id=membership.institution_id)
    assessment = get_object_or_404(EvaluacionEscenario, pk=assessment_id, snapshot=snapshot)
    return get_object_or_404(AsignacionAulaOferta, pk=slot_id, assessment=assessment, cancelled_at__isnull=True)


@login_required
@require_POST
def assign_staff(request, pk, assessment_id, slot_id):
    membership = _membership(request)
    slot = _slot(membership, pk, assessment_id, slot_id)
    instructor_id = request.POST.get("instructor", "")
    if not instructor_id.isascii() or not instructor_id.isdigit():
        messages.error(request, "Selecciona un recurso docente válido.")
        return redirect("offer_room_plan", pk=pk, assessment_id=assessment_id)
    instructor = get_object_or_404(RecursoDocenteOferta, pk=instructor_id,
                                   institution_id=membership.institution_id, active=True)
    if AsignacionDocenteOferta.objects.filter(slot=slot, cancelled_at__isnull=True).exists():
        messages.error(request, "Retira primero la asignación docente actual para reasignar esta franja.")
        return redirect("offer_room_plan", pk=pk, assessment_id=assessment_id)
    item = AsignacionDocenteOferta(slot=slot, instructor=instructor, created_by=request.user)
    try:
        with transaction.atomic():
            item.full_clean()
            item.save()
    except (ValidationError, IntegrityError) as exc:
        messages.error(request, f"No se pudo asignar el recurso: {exc}")
    else:
        messages.success(request, "Recurso docente asignado al borrador; no se modificaron contratos ni horarios oficiales.")
    return redirect("offer_room_plan", pk=pk, assessment_id=assessment_id)


@login_required
@require_POST
def unassign_staff(request, pk, assessment_id, slot_id, assignment_id):
    membership = _membership(request)
    slot = _slot(membership, pk, assessment_id, slot_id)
    assignment = get_object_or_404(AsignacionDocenteOferta, pk=assignment_id, slot=slot)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Confirma el retiro del recurso docente.")
    else:
        updated = AsignacionDocenteOferta.objects.filter(pk=assignment.pk, cancelled_at__isnull=True).update(
            cancelled_at=timezone.now(), cancelled_by=request.user,
        )
        messages.success(request, "Asignación retirada; queda en historial." if updated else "Asignación ya retirada.")
    return redirect("offer_room_plan", pk=pk, assessment_id=assessment_id)
