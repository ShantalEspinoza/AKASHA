"""Flujo institucional de revisión y decisión con límites por institución."""
import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from academia.permissions import require_coordinator, require_membership
from .forms import DecisionOfertaForm, EvidenciaOfertaForm, PoliticaOfertaForm
from .models import DecisionOferta, EvidenciaOferta, EvaluacionEscenario, OfertaCarga, PoliticaOferta
from .workflow import evaluate_feasibility
from .room_planning import evaluate_room_plan
from .staff_planning import evaluate_staff_plan


def _membership(request):
    membership = require_membership(request.user)
    require_coordinator(membership)
    return membership


def _snapshot(pk, membership):
    return get_object_or_404(OfertaCarga, pk=pk, institution_id=membership.institution_id)


def _assessment(snapshot, assessment_id):
    return get_object_or_404(EvaluacionEscenario, pk=assessment_id, snapshot=snapshot)


def _policy(membership):
    # Default policy: does not silently require each institution to fill out a form.
    policy, _ = PoliticaOferta.objects.get_or_create(institution_id=membership.institution_id)
    return policy


def _csv_safe(value):
    value = str(value or "")
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value


@login_required
def policy(request):
    membership = _membership(request)
    policy_obj = _policy(membership)
    form = PoliticaOfertaForm(
        request.POST or None,
        initial={"low_occupancy_pct": policy_obj.low_occupancy_pct,
                 "high_occupancy_pct": policy_obj.high_occupancy_pct},
    )
    if request.method == "POST" and form.is_valid():
        policy_obj.low_occupancy_pct = form.cleaned_data["low_occupancy_pct"]
        policy_obj.high_occupancy_pct = form.cleaned_data["high_occupancy_pct"]
        policy_obj.updated_by = request.user
        policy_obj.full_clean()
        policy_obj.save()
        messages.success(request, "Umbrales guardados. Se aplican a nuevas revisiones; no cambian decisiones históricas.")
        return redirect("offer_policy")
    return render(request, "oferta/policy.html", {"membership": membership, "form": form, "policy": policy_obj})


@login_required
def workflow(request, pk):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    assessments = list(snapshot.assessments.select_related("created_by").prefetch_related("decisions", "evidences"))
    for item in assessments:
        item.latest_decision = next(iter(item.decisions.all()), None)
        item.evidence_total = len(item.evidences.all())
    return render(request, "oferta/workflow.html", {
        "membership": membership, "snapshot": snapshot, "assessments": assessments,
        "policy": _policy(membership),
    })


def _evaluation_context(membership, snapshot, assessment, *, evidence_form=None, decision_form=None):
    evidences = list(assessment.evidences.select_related("created_by", "verified_by"))
    report = evaluate_feasibility(assessment, _policy(membership), evidences)
    checks = assessment.constraint_checks or {}
    labels = (("horarios", "Horarios"), ("contratos", "Docentes y contratos"),
              ("continuidad", "Continuidad académica"), ("infraestructura", "Aulas"))
    return {
        "membership": membership, "snapshot": snapshot, "assessment": assessment,
        "evidences": evidences, "report": report,
        "room_report": evaluate_room_plan(assessment),
        "staff_report": evaluate_staff_plan(assessment),
        "checks": [(title, {"pending": "Pendiente", "reviewed": "Revisado (declarado)", "conflict": "Conflicto"}.get(checks.get(key), "Pendiente")) for key, title in labels],
        "evidence_form": evidence_form or EvidenciaOfertaForm(),
        "decision_form": decision_form or DecisionOfertaForm(),
        "decisions": assessment.decisions.select_related("created_by")[:30],
    }


@login_required
def evaluation(request, pk, assessment_id):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    assessment = _assessment(snapshot, assessment_id)
    return render(request, "oferta/evaluation.html", _evaluation_context(membership, snapshot, assessment))


@login_required
@require_POST
def add_evidence(request, pk, assessment_id):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    assessment = _assessment(snapshot, assessment_id)
    form = EvidenciaOfertaForm(request.POST)
    if not form.is_valid():
        return render(request, "oferta/evaluation.html", _evaluation_context(membership, snapshot, assessment, evidence_form=form), status=400)
    EvidenciaOferta.objects.create(
        assessment=assessment, category=form.cleaned_data["category"],
        reference=form.cleaned_data["reference"].strip(),
        description=form.cleaned_data["description"].strip(), created_by=request.user,
    )
    messages.success(request, "Referencia registrada. Revisa la fuente original antes de marcarla como comprobada.")
    return redirect("offer_evaluation", pk=pk, assessment_id=assessment_id)


@login_required
@require_POST
def verify_evidence(request, pk, assessment_id, evidence_id):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    assessment = _assessment(snapshot, assessment_id)
    get_object_or_404(EvidenciaOferta, pk=evidence_id, assessment=assessment)
    if request.POST.get("confirmed") != "yes":
        messages.error(request, "Confirma que consultaste la referencia original antes de marcarla como revisada.")
        return redirect("offer_evaluation", pk=pk, assessment_id=assessment_id)
    # Una marca es definitiva y lleva autor y fecha; no se alteran referencias históricas.
    updated = EvidenciaOferta.objects.filter(pk=evidence_id, assessment=assessment, verified_at__isnull=True).update(
        verified_by=request.user, verified_at=timezone.now(),
    )
    messages.success(request, "Revisión registrada con responsable y fecha." if updated else "La referencia ya había sido revisada.")
    return redirect("offer_evaluation", pk=pk, assessment_id=assessment_id)


@login_required
@require_POST
def decide(request, pk, assessment_id):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    assessment = _assessment(snapshot, assessment_id)
    form = DecisionOfertaForm(request.POST)
    if not form.is_valid():
        return render(request, "oferta/evaluation.html", _evaluation_context(membership, snapshot, assessment, decision_form=form), status=400)
    with transaction.atomic():
        # Reevalúa el estado en el momento de registrar, sin confiar en datos del navegador.
        evidences = list(assessment.evidences.select_related("verified_by"))
        report = evaluate_feasibility(assessment, _policy(membership), evidences)
        room_report = evaluate_room_plan(assessment)
        outcome = form.cleaned_data["result"]
        rooms_required = bool(assessment.retained_group_ids)
        if outcome == DecisionOferta.Resultado.PRELIMINAR and (
            not report.eligible or (rooms_required and not room_report.ready)
        ):
            form.add_error("result", "No se puede validar preliminarmente: revisa evidencias, restricciones y el borrador de aulas.")
            return render(request, "oferta/evaluation.html", _evaluation_context(membership, snapshot, assessment, decision_form=form), status=400)
        frozen = report.serializable()
        frozen["room_plan"] = room_report.serializable()
        frozen["staff_plan"] = evaluate_staff_plan(assessment).serializable()
        frozen["eligible"] = bool(report.eligible and (not rooms_required or room_report.ready))
        frozen["room_plan_required"] = rooms_required
        DecisionOferta.objects.create(
            assessment=assessment, result=outcome,
            justification=form.cleaned_data["justification"].strip(),
            evaluation_snapshot=frozen, created_by=request.user,
        )
    messages.success(request, "Decisión registrada con trazabilidad. No se ha modificado la oferta oficial.")
    return redirect("offer_evaluation", pk=pk, assessment_id=assessment_id)


@login_required
def decision_report(request, pk):
    membership = _membership(request)
    snapshot = _snapshot(pk, membership)
    decisions = DecisionOferta.objects.filter(assessment__snapshot=snapshot).select_related("assessment", "created_by")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="akasha_decisiones_carga_{snapshot.pk}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["carga", "periodo", "evaluacion", "carrera", "asignatura", "resultado", "justificacion", "autor", "fecha", "ocupacion_pct", "apta_preliminarmente", "observaciones"])
    for decision in decisions:
        a = decision.assessment
        proof = decision.evaluation_snapshot or {}
        writer.writerow([
            snapshot.pk, _csv_safe(snapshot.period), a.pk, _csv_safe(a.career),
            _csv_safe(a.subject_code), decision.result, _csv_safe(decision.justification),
            _csv_safe(decision.created_by.username), decision.created_at.isoformat(),
            proof.get("occupancy_pct", ""), proof.get("eligible", False),
            _csv_safe(" | ".join(proof.get("blockers", []))),
        ])
    return response
