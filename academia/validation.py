from dataclasses import dataclass


FIELD_LABELS = {
    "general_objective": "Objetivo general",
    "units": "Unidades",
    "bibliography": "Bibliografía",
}


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    message: str


def validate_academic_data(data: dict, required_fields: list[str]) -> list[ValidationIssue]:
    issues = []
    for field in required_fields:
        value = data.get(field)
        if isinstance(value, list):
            present = any(isinstance(item, str) and item.strip() for item in value)
        else:
            present = isinstance(value, str) and bool(value.strip())
        if not present:
            issues.append(ValidationIssue(field, f"Falta: {FIELD_LABELS[field]}."))
    return issues
