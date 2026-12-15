"""Comparación descriptiva de dos fotografías del MISMO periodo y la misma institución.

No infiere causalidad, ahorros realizados ni factibilidad operativa. No escribe en la BD.
"""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SubjectAggregate:
    career: str
    code: str
    name: str
    groups: int
    students: int
    capacity: int
    cost: Decimal

    @property
    def occupation(self) -> Decimal:
        if self.capacity == 0:
            return Decimal("0.0")
        return (Decimal(self.students) * 100 / Decimal(self.capacity)).quantize(Decimal("0.1"))


@dataclass(frozen=True)
class SubjectDelta:
    key: tuple[str, str]
    name: str
    previous: SubjectAggregate | None
    current: SubjectAggregate | None
    kind: str  # unchanged, modified, added, removed

    @property
    def cost_change(self) -> Decimal:
        return (self.current.cost if self.current else Decimal("0")) - (self.previous.cost if self.previous else Decimal("0"))

    @property
    def enrollment_change(self) -> int:
        return (self.current.students if self.current else 0) - (self.previous.students if self.previous else 0)


def aggregate_by_subject(snapshot):
    """Agrega grupos usando una llave institucional/carrera/código sin mezclar carreras."""
    grouped = {}
    for row in snapshot.groups.all():
        key = (row.career.casefold(), row.subject_code.casefold())
        current = grouped.get(key)
        if current is None:
            grouped[key] = SubjectAggregate(
                career=row.career, code=row.subject_code, name=row.subject_name,
                groups=1, students=row.students, capacity=row.capacity,
                cost=row.teaching_cost_bs,
            )
        else:
            grouped[key] = SubjectAggregate(
                career=current.career, code=current.code, name=current.name,
                groups=current.groups + 1, students=current.students + row.students,
                capacity=current.capacity + row.capacity,
                cost=current.cost + row.teaching_cost_bs,
            )
    return grouped


def compare_snapshots(current, previous):
    """Devuelve deltas de periodo; eleva error si la comparación sería engañosa."""
    if current.pk == previous.pk or current.institution_id != previous.institution_id or current.period != previous.period:
        raise ValueError("Solo se comparan fotografías distintas de la misma institución y periodo.")
    a = aggregate_by_subject(previous)
    b = aggregate_by_subject(current)
    result = []
    for key in sorted(a.keys() | b.keys()):
        before, after = a.get(key), b.get(key)
        if before is None:
            kind = "added"
        elif after is None:
            kind = "removed"
        elif (before.groups, before.students, before.capacity, before.cost) != (
                after.groups, after.students, after.capacity, after.cost):
            kind = "modified"
        else:
            kind = "unchanged"
        result.append(SubjectDelta(key, (after or before).name, before, after, kind))
    return result
