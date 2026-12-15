"""Estado de cobertura docente declarada; ninguna asignación equivale a contrato o reserva."""
from dataclasses import dataclass
from .models import AsignacionDocenteOferta, DisponibilidadDocenteOferta


@dataclass(frozen=True)
class StaffPlanReport:
    ready: bool
    covered_slots: int
    total_slots: int
    issues: tuple[str, ...]
    notes: tuple[str, ...]

    def serializable(self):
        return {
            "ready": self.ready, "covered_slots": self.covered_slots,
            "total_slots": self.total_slots, "issues": list(self.issues), "notes": list(self.notes),
        }


def evaluate_staff_plan(assessment):
    slots = list(assessment.room_assignments.filter(cancelled_at__isnull=True).select_related("room", "group"))
    teachers = list(AsignacionDocenteOferta.objects.filter(
        slot__assessment=assessment, slot__cancelled_at__isnull=True, cancelled_at__isnull=True,
    ).select_related("slot", "instructor"))
    by_slot = {}
    for assignment in teachers:
        by_slot.setdefault(assignment.slot_id, []).append(assignment)
    issues = []
    covered = 0
    for slot in slots:
        assigned = by_slot.get(slot.pk, [])
        if not assigned:
            issues.append(f"Falta un recurso docente para {slot.group.subject_code} · {slot.group.section} ({slot.get_weekday_display()} {slot.start_time:%H:%M}).")
            continue
        if len(assigned) > 1:
            issues.append(f"La franja {slot.pk} tiene más de una asignación docente activa.")
            continue
        instructor = assigned[0].instructor
        if not instructor.active or instructor.institution_id != assessment.snapshot.institution_id:
            issues.append(f"El recurso {instructor.code} está desactivado o no pertenece a la institución.")
            continue
        valid = DisponibilidadDocenteOferta.objects.filter(
            instructor=instructor, cancelled_at__isnull=True, period=assessment.snapshot.period,
            weekday=slot.weekday, start_time__lte=slot.start_time, end_time__gte=slot.end_time,
        ).exists()
        if not valid:
            issues.append(f"{instructor.code} ya no tiene disponibilidad declarada para la franja {slot.pk} en {assessment.snapshot.period}.")
            continue
        covered += 1
    for i, first in enumerate(teachers):
        for second in teachers[i + 1:]:
            a, b = first.slot, second.slot
            if (first.instructor_id == second.instructor_id and a.pk != b.pk
                    and a.weekday == b.weekday and a.start_time < b.end_time and b.start_time < a.end_time):
                issues.append(f"El recurso {first.instructor.code} tiene dos franjas propuestas solapadas.")
    if not slots:
        issues.append("Todavía no hay franjas de aula a las cuales asignar recursos docentes.")
    notes = (
        "Disponibilidad semanal declarada: no confirma contratos, vacaciones, feriados ni asignación oficial.",
        "Las hipótesis son independientes; no se consideran choques con otros escenarios o calendarios reales.",
    )
    return StaffPlanReport(not issues, covered, len(slots), tuple(dict.fromkeys(issues)), notes)
