"""Cálculos deterministas; no generan recomendaciones de cierre ni prometen ahorros."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Comparison:
    enrollment: int
    current_capacity: int
    proposed_capacity: int
    baseline_cost: Decimal
    proposed_cost: Decimal
    capacity_compatible: bool

    @property
    def nominal_difference(self) -> Decimal:
        return self.baseline_cost - self.proposed_cost

    @property
    def occupancy_pct(self) -> Decimal:
        if not self.current_capacity:
            return Decimal("0.0")
        return (Decimal(100) * self.enrollment / self.current_capacity).quantize(Decimal("0.1"))


def compare_groups(all_groups, retained_ids) -> Comparison:
    """selected groups are a manually supplied capacity hypothesis, not an assignment plan."""
    groups = list(all_groups)
    retained_ids = {int(pk) for pk in retained_ids}
    allowed_ids = {g.pk for g in groups}
    if not groups or not retained_ids or not retained_ids.issubset(allowed_ids):
        raise ValueError("Se debe conservar al menos un grupo del conjunto evaluado.")
    kept = [g for g in groups if g.pk in retained_ids]
    enrollment = sum(g.students for g in groups)
    baseline_capacity = sum(g.capacity for g in groups)
    proposed_capacity = sum(g.capacity for g in kept)
    return Comparison(
        enrollment=enrollment,
        current_capacity=baseline_capacity,
        proposed_capacity=proposed_capacity,
        baseline_cost=sum((g.teaching_cost_bs for g in groups), Decimal("0.00")),
        proposed_cost=sum((g.teaching_cost_bs for g in kept), Decimal("0.00")),
        capacity_compatible=proposed_capacity >= enrollment,
    )
