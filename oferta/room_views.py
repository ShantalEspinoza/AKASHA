"""Catálogo y planificación de aulas por institución para propuestas, sin reservas oficiales."""
import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from academia.permissions import require_coordinator, require_membership

from .forms import AulaOfertaForm, PropuestaAulaForm
from .models import AsignacionAulaOferta, AulaOferta, EvaluacionEscenario, OfertaCarga, RecursoDocenteOferta, AsignacionDocenteOferta
from .room_planning import evaluate_room_plan
from .staff_planning import evaluate_staff_plan
from .workflow_views import _csv_safe


def _membership(request):
    membership = require_membership(request.user)
    require_coordinator(membership)
    return membership


def _assessment(membership, pk, assessment_id):
    snapshot = get_object_or_404(OfertaCarga, pk=pk, institution_id=membership.institution_id)
    assessment = get_object_or_404(EvaluacionEscenario, pk=assessment_id, snapshot=snapshot)
    return snapshot, assessment


def _rooms_context(membership, form=None):
    rooms = list(AulaOferta.objects.filter(institution_id=membership.institution_id).order_by("code", "pk"))
    active_count = sum(1 for room in rooms if room.active)
    return {
        "membership": membership,
        "form": form if form is not None else AulaOfertaForm(),
        "rooms": rooms,
        "rooms_count": len(rooms),
        "rooms_active_count": active_count,
        "rooms_inactive_count": len(rooms) - active_count,
    }


@login_required
def rooms(request):
    membership = _membership(request)
    if request.method == "POST":
        return _create_room(request, membership)
    return render(request, "oferta/rooms.html", _rooms_context(membership))


def _create_room(request, membership):
    form = AulaOfertaForm(request.POST)
    if not form.is_valid():
        return render(request, "oferta/rooms.html", _rooms_context(membership, form), status=400)
    if AulaOferta.objects.filter(institution_id=membership.institution_id, code=form.cleaned_data["code"]).exists():
        form.add_error("code", "Ya existe un aula con ese código en tu institución.")
        return render(request, "oferta/rooms.html", _rooms_context(membership, form), status=400)
    try:
        with transaction.atomic():
            AulaOferta.objects.create(
                institution_id=membership.institution_id, code=form.cleaned_data["code"],
                capacity=form.cleaned_data["capacity"], description=form.cleaned_data["description"].strip(),
                created_by=request.user,
            )
    except IntegrityError:
        form.add_error("code", "El código de aula ya existe en esta institución.")
        return render(request, "oferta/rooms.html", _rooms_context(membership, form), status=400)
    messages.success(request, "Aula declarada en el catálogo de planificación. No se reserva el espacio.")
    return redirect("offer_rooms")


@login_required
@require_POST
def deactivate_room(request, room_id):
    membership = _membership(request)
    room = get_object_or_404(AulaOferta, pk=room_id, institution_id=membership.institution_id)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Confirma la desactivación del aula.")
    elif room.active:
        AulaOferta.objects.filter(pk=room.pk, institution_id=membership.institution_id).update(active=False)
        messages.success(request, "Aula desactivada. Las propuestas históricas se conservan para auditoría.")
    return redirect("offer_rooms")


def _plan_context(membership, snapshot, assessment, form=None):
    active = list(assessment.room_assignments.filter(cancelled_at__isnull=True)
                  .select_related("group", "room", "created_by"))
    teaching = list(AsignacionDocenteOferta.objects.filter(
        slot__assessment=assessment, slot__cancelled_at__isnull=True, cancelled_at__isnull=True,
    ).select_related("instructor"))
    assigned = {assignment.slot_id: assignment for assignment in teaching}
    for slot in active:
        slot.current_teacher = assigned.get(slot.pk)
    history = list(assessment.room_assignments.filter(cancelled_at__isnull=False)
                   .select_related("group", "room", "cancelled_by").order_by("-cancelled_at")[:20])
    return {
        "membership": membership, "snapshot": snapshot, "assessment": assessment,
        "form": form if form is not None else PropuestaAulaForm(assessment=assessment, institution=membership.institution),
        "slots": active, "cancelled_slots": history, "report": evaluate_room_plan(assessment, active),
        "rooms_count": AulaOferta.objects.filter(institution_id=membership.institution_id, active=True).count(),
        "staff_report": evaluate_staff_plan(assessment),
        "instructors": RecursoDocenteOferta.objects.filter(institution_id=membership.institution_id, active=True).order_by("code"),
    }


@login_required
def room_plan(request, pk, assessment_id):
    membership = _membership(request)
    snapshot, assessment = _assessment(membership, pk, assessment_id)
    if request.method == "POST":
        return _add_slot(request, membership, snapshot, assessment)
    return render(request, "oferta/room_plan.html", _plan_context(membership, snapshot, assessment))


def _add_slot(request, membership, snapshot, assessment):
    form = PropuestaAulaForm(request.POST, assessment=assessment, institution=membership.institution)
    if not form.is_valid():
        return render(request, "oferta/room_plan.html", _plan_context(membership, snapshot, assessment, form), status=400)
    try:
        with transaction.atomic():
            # Pese al bloqueo lógico, SQLite no ofrece un planificador concurrente de reservas.
            locked = EvaluacionEscenario.objects.select_for_update().get(pk=assessment.pk, snapshot=snapshot)
            proposed = AsignacionAulaOferta(
                assessment=locked, group=form.cleaned_data["group"], room=form.cleaned_data["room"],
                weekday=form.cleaned_data["weekday"], start_time=form.cleaned_data["start_time"],
                end_time=form.cleaned_data["end_time"], created_by=request.user,
            )
            proposed.full_clean()
            proposed.save()
    except ValidationError as exc:
        if hasattr(exc, "message_dict"):
            for field, errors in exc.message_dict.items():
                for error in errors:
                    form.add_error(field if field in form.fields else None, error)
        else:
            form.add_error(None, exc)
        return render(request, "oferta/room_plan.html", _plan_context(membership, snapshot, assessment, form), status=400)
    messages.success(request, "Franja propuesta registrada. No se modificó ningún horario oficial.")
    return redirect("offer_room_plan", pk=snapshot.pk, assessment_id=assessment.pk)


@login_required
@require_POST
def cancel_slot(request, pk, assessment_id, slot_id):
    membership = _membership(request)
    snapshot, assessment = _assessment(membership, pk, assessment_id)
    slot = get_object_or_404(AsignacionAulaOferta, pk=slot_id, assessment=assessment)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Confirma que deseas retirar esta franja del borrador.")
    else:
        changed = AsignacionAulaOferta.objects.filter(
            pk=slot.pk, assessment=assessment, cancelled_at__isnull=True,
        ).update(cancelled_by=request.user, cancelled_at=timezone.now())
        messages.success(request, "Franja retirada y conservada en el historial." if changed else "Esta franja ya estaba retirada.")
    return redirect("offer_room_plan", pk=pk, assessment_id=assessment_id)


@login_required
def plan_csv(request, pk, assessment_id):
    membership = _membership(request)
    _snapshot, assessment = _assessment(membership, pk, assessment_id)
    rows = assessment.room_assignments.filter(cancelled_at__isnull=True).select_related("room", "group").order_by("weekday", "start_time", "pk")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="akasha_propuesta_aulas_evaluacion_{assessment.pk}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["evaluacion", "periodo", "grupo", "asignatura", "aula", "dia", "inicio", "fin", "inscritos", "plazas", "docente_recurso", "estado"])
    all_assignments = AsignacionDocenteOferta.objects.filter(
        slot__assessment=assessment, cancelled_at__isnull=True, slot__cancelled_at__isnull=True,
    ).select_related("instructor")
    by_slot = {assigned.slot_id: assigned.instructor.code for assigned in all_assignments}
    for slot in rows:
        writer.writerow([
            assessment.pk, _csv_safe(assessment.snapshot.period), _csv_safe(slot.group.section), _csv_safe(slot.group.subject_code),
            _csv_safe(slot.room.code), slot.get_weekday_display(),
            slot.start_time.strftime("%H:%M"), slot.end_time.strftime("%H:%M"),
            slot.group.students, slot.room.capacity, _csv_safe(by_slot.get(slot.pk, "")), "BORRADOR NO RESERVA",
        ])
    return response
