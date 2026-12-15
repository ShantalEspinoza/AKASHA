"""Evaluación trazable de viabilidad; no ejecuta cambios en la oferta oficial."""
from dataclasses import dataclass
from decimal import Decimal

CONDITIONS = (
    ("horarios", "Horarios"),
    ("contratos", "Disponibilidad docente y contratos"),
    ("continuidad", "Continuidad académica"),
    ("infraestructura", "Aulas e infraestructura"),
)


@dataclass(frozen=True)
class Result:
    occupancy: Decimal
    blockers: tuple[str, ...]
    notices: tuple[str, ...]
    verified_references: dict[str, list[str]]

    @property
    def eligible(self):
        return not self.blockers

    def serializable(self):
        return {
            "occupancy_pct": str(self.occupancy),
            "eligible": self.eligible,
            "blockers": list(self.blockers),
            "notices": list(self.notices),
            "verified_references": self.verified_references,
        }


def evaluate_feasibility(assessment, policy, evidences):
    """Separa cálculos comprobables de revisiones declaradas por personas.

    La evidencia es únicamente una referencia registrada en AKASHA. Su verificación
    administrativa NO confirma la veracidad del documento original.
    """
    occupancy = (Decimal(assessment.enrollment) * 100 / Decimal(assessment.proposed_capacity)).quantize(
        Decimal("0.1")
    ) if assessment.proposed_capacity else Decimal("0")
    blockers, notices = [], []
    verified_refs = {key: [] for key, _ in CONDITIONS}
    for ev in evidences:
        if ev.verified_by_id and ev.category in verified_refs:
            verified_refs[ev.category].append(ev.reference)
    if not assessment.capacity_compatible or assessment.proposed_capacity < assessment.enrollment:
        blockers.append("La capacidad propuesta no cubre a todos los inscritos del conjunto analizado.")
    if assessment.proposed_capacity == 0:
        blockers.append("La capacidad propuesta debe ser positiva.")
    if occupancy > policy.high_occupancy_pct:
        blockers.append(
            f"La ocupación propuesta ({occupancy} %) supera el límite configurado ({policy.high_occupancy_pct} %)."
        )
    if occupancy < policy.low_occupancy_pct:
        notices.append(
            f"Ocupación por debajo del umbral de observación institucional ({policy.low_occupancy_pct} %)."
        )
    checks = assessment.constraint_checks or {}
    for key, label in CONDITIONS:
        current = checks.get(key, "pending")
        if current == "conflict":
            blockers.append(f"{label}: se declaró una restricción sin resolver.")
        elif current != "reviewed":
            blockers.append(f"{label}: revisión todavía pendiente.")
        if not verified_refs[key]:
            blockers.append(f"{label}: no hay una referencia de evidencia marcada como revisada.")
    notices.append(
        "Este resultado es preliminar: las referencias se comprueban fuera de AKASHA y la oferta académica no se modifica."
    )
    return Result(occupancy, tuple(blockers), tuple(notices), verified_refs)
