"""Estas pruebas no requieren Django: se pueden ejecutar con python-docx."""

import io
import unittest
import zipfile

from docx import Document

from academia.parser import DocumentParseError, parse_docx
from academia.validation import validate_academic_data


def docx_bytes(*lines: str) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    stream = io.BytesIO()
    doc.save(stream)
    return stream.getvalue()


class ParserTests(unittest.TestCase):
    def test_extracts_fields_and_units(self):
        parsed = parse_docx(docx_bytes(
            "Código: PRO101", "Asignatura: Programación I",
            "Objetivo general: Construir algoritmos", "Unidad 1: Variables",
            "Unidad 2: Control de flujo", "Bibliografía: Material de práctica",
        ))
        self.assertEqual(parsed.code, "PRO101")
        self.assertEqual(parsed.title, "Programación I")
        self.assertEqual(parsed.units, ["Variables", "Control de flujo"])
        self.assertEqual(parsed.recognized_sections, 6)

    def test_accents_and_case_are_recognized(self):
        parsed = parse_docx(docx_bytes("CÓDIGO: PRO101", "BIBLIOGRAFÍA: Texto de ejemplo"))
        self.assertEqual(parsed.code, "PRO101")
        self.assertEqual(parsed.bibliography, "Texto de ejemplo")

    def test_reads_simple_table(self):
        doc = Document()
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Asignatura"
        table.cell(0, 1).text = "Cálculo I"
        stream = io.BytesIO()
        doc.save(stream)
        parsed = parse_docx(stream.getvalue())
        self.assertEqual(parsed.title, "Cálculo I")

    def test_rejects_unrecognized_document(self):
        with self.assertRaises(DocumentParseError):
            parse_docx(docx_bytes("Texto sin etiquetas"))

    def test_rejects_invalid_zip(self):
        with self.assertRaises(DocumentParseError):
            parse_docx(b"not a docx")

    def test_rejects_large_uncompressed_package(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", "test")
            archive.writestr("word/document.xml", "x" * (13 * 1024 * 1024))
        with self.assertRaises(DocumentParseError):
            parse_docx(stream.getvalue())

    def test_rejects_untruncated_long_unit(self):
        with self.assertRaises(DocumentParseError):
            parse_docx(docx_bytes("Unidad 1: " + "x" * 501))

    def test_missing_requirements_produce_specific_issues(self):
        issues = validate_academic_data(
            {"general_objective": "", "units": ["Variables"], "bibliography": ""},
            ["general_objective", "units", "bibliography"],
        )
        self.assertEqual([issue.field for issue in issues], ["general_objective", "bibliography"])


if __name__ == "__main__":
    unittest.main()
