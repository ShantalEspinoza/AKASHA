"""Señales descriptivas para orientar revisión humana; no son recomendaciones ni predicciones."""
from dataclasses import dataclass
from decimal import Decimal

LOW_OCCUPANCY = Decimal("60")
HIGH_OCCUPANCY = Decimal("90")


@dataclass(frozen=True)
class Finding:
    kind: str
    headline: str
    summary: str
    context: str
    url: str


def evaluate_subject_rows(rows):
    """Opera solo sobre agregados de una fotografía; no estima ahorros reales."""
    findings = []
    for row in rows:
        enrolled = row["students"]
        capacity = row["capacity"]
        pct = Decimal(enrolled) * 100 / Decimal(capacity) if capacity else Decimal("0")
        label = f'{row["name"]} · {row["code"]}'
        if enrolled == 0:
            findings.append(Finding(
                "needs_data", "Sin demanda registrada",
                f"{label}: los grupos figuran con cero inscritos.",
                "Verificar si el CSV representa una etapa previa a inscripciones o datos incompletos.",
                row["url"],
            ))
        elif row["groups"] >= 2 and pct < LOW_OCCUPANCY:
            findings.append(Finding(
                "review", "Capacidad que merece revisión",
                f'{label}: {row["groups"]} grupos; ocupación agregada {row["occupation"]} %.',
                "La ocupación inferior al 60 % es solo un filtro exploratorio; no autoriza consolidar grupos.",
                row["url"],
            ))
        elif pct >= HIGH_OCCUPANCY:
            findings.append(Finding(
                "attention", "Capacidad ajustada",
                f'{label}: ocupación agregada {row["occupation"]} %.',
                "Comprobar horarios y cupos antes de inferir falta de capacidad.",
                row["url"],
            ))
    priority = {"needs_data": 0, "review": 1, "attention": 2}
    return sorted(findings, key=lambda finding: priority[finding.kind])
