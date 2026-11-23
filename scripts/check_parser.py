"""Prueba rápida del motor de lectura sin servidor ni base de datos."""

from pathlib import Path

from academia.parser import parse_docx
from academia.validation import validate_academic_data

sample = Path(__file__).resolve().parent.parent / "examples" / "programa_demo.docx"
parsed = parse_docx(sample.read_bytes())
issues = validate_academic_data(
    {
        "general_objective": parsed.general_objective,
        "units": parsed.units,
        "bibliography": parsed.bibliography,
    },
    ["general_objective", "units", "bibliography"],
)
print(f"Asignatura: {parsed.title} ({parsed.code})")
print(f"Unidades reconocidas: {len(parsed.units)}")
print(f"Campos pendientes: {len(issues)}")
for issue in issues:
    print(f"- {issue.message}")
