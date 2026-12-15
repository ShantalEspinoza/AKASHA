"""Comprobaciones reproducibles de un borrador de aulas, SIN acceso al calendario oficial."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RoomPlanReport:
    ready: bool
    planned_groups: int
    required_groups: int
    active_slots: int
    issues: tuple[str, ...]
    notes: tuple[str, ...]

    def serializable(self):
        return {
            "ready": self.ready,
            "planned_groups": self.planned_groups,
            "required_groups": self.required_groups,
            "active_slots": self.active_slots,
            "issues": list(self.issues),
            "notes": list(self.notes),
        }


def evaluate_room_plan(assessment, slots=None):
    """Verifica cobertura y conflictos SOLO dentro de una hipótesis, nunca la ocupación real.

    Los grupos conservados provienen del snapshot y no se modifican.
    Un grupo puede tener múltiples sesiones no superpuestas en la misma semana.
    """
    if slots is None:
        slots = list(assessment.room_assignments.filter(cancelled_at__isnull=True)
                     .select_related("group", "room"))
    else:
        slots = list(slots)
    from .models import GrupoOferta
    required = {int(i) for i in (assessment.retained_group_ids or [])}
    valid_group_ids = set(GrupoOferta.objects.filter(
        snapshot_id=assessment.snapshot_id, pk__in=required,
    ).values_list("pk", flat=True))
    issues = []
    if not required:
        issues.append("La evaluación no contiene grupos conservados identificables.")
    if valid_group_ids != required:
        issues.append("La selección de grupos no coincide con la carga original.")
    planned = set()
    # La capacidad util por grupo no puede superar el aula mas pequena usada
    # en sus sesiones, pues cada sesion debe admitir a ese grupo completo.
    capacity_per_group = {}
    for slot in slots:
        if slot.group_id not in valid_group_ids:
            issues.append(f"La franja {slot.pk} corresponde a un grupo ajeno a la propuesta.")
        else:
            planned.add(slot.group_id)
            capacity_per_group[slot.group_id] = min(
                capacity_per_group.get(slot.group_id, slot.room.capacity), slot.room.capacity,
            )
        if slot.room.institution_id != assessment.snapshot.institution_id:
            issues.append(f"La franja {slot.pk} utiliza un aula de otra institución.")
        if slot.group.snapshot_id != assessment.snapshot_id:
            issues.append(f"La franja {slot.pk} utiliza un grupo de otra carga.")
        if slot.room.capacity < slot.group.students:
            issues.append(f"El aula {slot.room.code} no cubre la demanda del grupo {slot.group.section}.")
        if not slot.room.active:
            issues.append(f"El aula {slot.room.code} fue desactivada.")
        if slot.start_time >= slot.end_time:
            issues.append(f"La franja {slot.pk} tiene una hora final inválida.")
    missing = valid_group_ids - planned
    if not missing and valid_group_ids and sum(capacity_per_group.values()) < assessment.enrollment:
        issues.append(
            "La suma de plazas utiles de las aulas propuestas no cubre toda la demanda de la asignatura."
        )
    if missing:
        issues.append(f"Faltan sesiones de aula para {len(missing)} grupo(s) de la hipótesis.")
    for i, slot in enumerate(slots):
        for other in slots[i + 1:]:
            if (slot.weekday == other.weekday and slot.start_time < other.end_time
                    and other.start_time < slot.end_time):
                if slot.room_id == other.room_id:
                    issues.append(f"El aula {slot.room.code} tiene franjas solapadas en la propuesta.")
                if slot.group_id == other.group_id:
                    issues.append(f"El grupo {slot.group.section} tiene franjas solapadas en la propuesta.")
    notes = (
        "Este borrador NO reserva aulas ni consulta horarios oficiales, docentes, mantenimiento o festivos.",
        "Una franja por grupo es el mínimo del piloto: no garantiza que cubra todas las horas de la materia.",
        "Revisa la evidencia institucional de infraestructura y horarios antes de una decisión humana.",
    )
    return RoomPlanReport(not issues, len(planned), len(valid_group_ids), len(slots), tuple(dict.fromkeys(issues)), notes)
