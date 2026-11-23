"""Extracción determinista de secciones en DOCX; no interpreta documentos arbitrarios."""

import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 12 * 1024 * 1024
MAX_PARTS = 500
MAX_TEXT_CHARS = 60_000


class DocumentParseError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedCourse:
    code: str
    title: str
    general_objective: str
    units: list[str]
    bibliography: str
    recognized_sections: int


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower().strip()


def _field_from_label(label: str) -> str | None:
    key = _normalize(label).replace(".", "")
    if key in ("codigo", "codigo de asignatura"):
        return "code"
    if key in ("asignatura", "nombre de asignatura", "nombre de la asignatura"):
        return "title"
    if key in ("objetivo general", "objetivo de la asignatura"):
        return "general_objective"
    if re.fullmatch(r"unidad(?:\s+\d+)?", key):
        return "units"
    if key in ("bibliografia", "referencias bibliograficas"):
        return "bibliography"
    return None


def _check_docx_file(payload: bytes) -> None:
    if not payload or len(payload) > MAX_FILE_BYTES:
        raise DocumentParseError("El archivo debe ocupar entre 1 byte y 2 MB.")
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as container:
            parts = container.infolist()
            names = {part.filename for part in parts}
            total = sum(part.file_size for part in parts)
            if (
                len(parts) > MAX_PARTS
                or total > MAX_UNCOMPRESSED_BYTES
                or "word/document.xml" not in names
                or "[Content_Types].xml" not in names
            ):
                raise DocumentParseError("El DOCX no cumple los límites o su estructura es inválida.")
            if any(part.filename.lower().endswith("vbaproject.bin") for part in parts):
                raise DocumentParseError("No se aceptan documentos con macros.")
    except (zipfile.BadZipFile, OSError) as exc:
        raise DocumentParseError("El archivo no es un DOCX válido.") from exc


def _document_lines(document):
    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            if block.text.strip():
                yield block.text.strip()
        elif isinstance(block, Table):
            for row in block.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if len(cells) >= 2 and _field_from_label(cells[0].rstrip(": ")):
                    yield f"{cells[0].rstrip(': ')}: {cells[1]}"
                else:
                    for cell in cells:
                        if cell:
                            yield cell


def parse_docx(payload: bytes) -> ParsedCourse:
    _check_docx_file(payload)
    try:
        document = Document(io.BytesIO(payload))
    except Exception as exc:
        raise DocumentParseError("No fue posible leer el contenido del DOCX.") from exc
    fields: dict[str, str] = {"code": "", "title": "", "general_objective": "", "bibliography": ""}
    units: list[str] = []
    active: str | None = None
    buffer: list[str] = []
    recognized_sections = 0
    total_length = 0

    def flush() -> None:
        if not active:
            return
        value = "\n".join(buffer).strip()
        if active == "units":
            if value:
                if len(value) > 500 or len(units) >= 30:
                    raise DocumentParseError("Se admiten hasta 30 unidades de 500 caracteres.")
                units.append(value)
        elif value and not fields[active]:
            limits = {"code": 30, "title": 180, "general_objective": 5000, "bibliography": 5000}
            if len(value) > limits[active]:
                raise DocumentParseError("Una sección excede el límite admitido.")
            fields[active] = value

    for line in _document_lines(document):
        total_length += len(line)
        if total_length > MAX_TEXT_CHARS:
            raise DocumentParseError("El contenido excede el límite admitido para la demostración.")
        if ":" in line:
            label, value = line.split(":", 1)
            found = _field_from_label(label)
            if found:
                flush()
                active = found
                buffer = [value.strip()] if value.strip() else []
                recognized_sections += 1
                continue
        if active:
            buffer.append(line)
    flush()
    if recognized_sections == 0:
        raise DocumentParseError("No se encontraron las etiquetas admitidas en esta versión.")
    return ParsedCourse(
        code=fields["code"].upper().strip(),
        title=fields["title"].strip(),
        general_objective=fields["general_objective"].strip(),
        units=units,
        bibliography=fields["bibliography"].strip(),
        recognized_sections=recognized_sections,
    )
