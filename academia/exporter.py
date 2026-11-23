"""Generación de documentos en memoria. No se guardan archivos subidos."""

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor


def build_docx(*, version, institution_name: str, policy_title: str) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.7)
    section.right_margin = Cm(2.5)
    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)

    title = doc.add_paragraph()
    title.style = "Title"
    title.add_run("PROGRAMA DE ASIGNATURA")
    subtitle = doc.add_paragraph("AKASHA · PROTOTIPO DE DEMOSTRACIÓN")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in subtitle.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(125, 105, 150)

    table = doc.add_table(rows=0, cols=2)
    table.style = "Light Shading Accent 1"
    details = [
        ("Institución", institution_name),
        ("Formato", policy_title),
        ("Asignatura", version.course.title),
        ("Código", version.course.code),
        ("Versión", str(version.number)),
        ("Estado", version.get_status_display()),
    ]
    for label, value in details:
        cells = table.add_row().cells
        cells[0].text = label
        cells[1].text = value

    doc.add_heading("Objetivo general", level=1)
    doc.add_paragraph(version.data.get("general_objective", "") or "No consignado")
    doc.add_heading("Unidades", level=1)
    for unit in version.data.get("units", []):
        doc.add_paragraph(unit, style="List Number")
    if not version.data.get("units"):
        doc.add_paragraph("No consignadas")
    doc.add_heading("Bibliografía", level=1)
    doc.add_paragraph(version.data.get("bibliography", "") or "No consignada")

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Documento de prueba · no corresponde a un formato oficial universitario")
    for run in footer.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(105, 105, 105)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
