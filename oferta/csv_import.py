"""Valida un CSV completo antes de escribir en la base de datos.

No se admiten datos personales ni se actualiza el sistema académico oficial.
"""

import csv
import hashlib
import io
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

MAX_SIZE = 256 * 1024
MAX_ROWS = 300
COLUMNS = ("periodo", "carrera", "codigo", "asignatura", "grupo", "inscritos", "capacidad", "costo_docente_bs")


class InvalidOfferCSV(ValueError):
    pass


@dataclass(frozen=True)
class OfferCSVRow:
    period: str
    career: str
    code: str
    subject: str
    section: str
    students: int
    capacity: int
    cost: Decimal


def _text(value: str | None, name: str, max_chars: int, line: int) -> str:
    value = (value or "").strip()
    if not value or len(value) > max_chars:
        raise InvalidOfferCSV(f"Fila {line}: '{name}' debe tener entre 1 y {max_chars} caracteres.")
    if any(ord(ch) < 32 for ch in value):
        raise InvalidOfferCSV(f"Fila {line}: '{name}' contiene caracteres de control.")
    return value


def _number(value: str | None, name: str, line: int) -> int:
    text = (value or "").strip()
    if not text.isascii() or not text.isdecimal():
        raise InvalidOfferCSV(f"Fila {line}: '{name}' debe ser un entero no negativo.")
    if len(text) > 6:
        raise InvalidOfferCSV(f"Fila {line}: '{name}' excede el límite del piloto.")
    result = int(text)
    if result > 100000:
        raise InvalidOfferCSV(f"Fila {line}: '{name}' excede el límite del piloto.")
    return result


def _cost(value: str | None, line: int) -> Decimal:
    s = (value or "").strip()
    try:
        result = Decimal(s)
    except InvalidOperation as exc:
        raise InvalidOfferCSV(f"Fila {line}: costo_docente_bs no es un decimal válido.") from exc
    if not result.is_finite() or result < 0 or result > Decimal("99999999.99") or result.as_tuple().exponent < -2:
        raise InvalidOfferCSV(f"Fila {line}: costo inválido; utiliza Bs sin separador de miles y hasta dos decimales.")
    try:
        return result.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise InvalidOfferCSV(f"Fila {line}: costo decimal inválido.") from exc


def parse_offer_csv(contents: bytes) -> tuple[str, list[OfferCSVRow], str]:
    if not contents:
        raise InvalidOfferCSV("El archivo está vacío.")
    if len(contents) > MAX_SIZE:
        raise InvalidOfferCSV("Archivo demasiado grande; máximo 256 KiB.")
    try:
        text = contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidOfferCSV("El archivo debe estar codificado en UTF-8.") from exc
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise InvalidOfferCSV("Las columnas deben coincidir con el ejemplo CSV, en el mismo orden.")
        entries = []
        seen = set()
        for line, row in enumerate(reader, start=2):
            if line > MAX_ROWS + 1:
                raise InvalidOfferCSV(f"Se admiten como máximo {MAX_ROWS} grupos por importación.")
            if None in row or any(v is None for v in row.values()):
                raise InvalidOfferCSV(f"Fila {line}: número incorrecto de columnas.")
            item = OfferCSVRow(
                period=_text(row["periodo"], "periodo", 32, line),
                career=_text(row["carrera"], "carrera", 120, line),
                code=_text(row["codigo"], "codigo", 30, line),
                subject=_text(row["asignatura"], "asignatura", 160, line),
                section=_text(row["grupo"], "grupo", 25, line),
                students=_number(row["inscritos"], "inscritos", line),
                capacity=_number(row["capacidad"], "capacidad", line),
                cost=_cost(row["costo_docente_bs"], line),
            )
            if item.capacity < 1 or item.students > item.capacity:
                raise InvalidOfferCSV(f"Fila {line}: capacidad debe ser positiva y no inferior a inscritos.")
            key = (item.career.casefold(), item.code.casefold(), item.section.casefold())
            if key in seen:
                raise InvalidOfferCSV(f"Fila {line}: grupo repetido para esa carrera y asignatura.")
            seen.add(key)
            entries.append(item)
    except csv.Error as exc:
        raise InvalidOfferCSV(f"CSV malformado: {exc}.") from exc
    if not entries:
        raise InvalidOfferCSV("El CSV no contiene grupos.")
    periods = {r.period for r in entries}
    if len(periods) != 1:
        raise InvalidOfferCSV("Todos los grupos deben pertenecer al mismo periodo.")
    names = {}
    for r in entries:
        k = (r.career.casefold(), r.code.casefold())
        if k in names and names[k] != r.subject:
            raise InvalidOfferCSV("Una misma asignatura tiene títulos distintos dentro de la carga.")
        names[k] = r.subject
    return entries[0].period, entries, hashlib.sha256(contents).hexdigest()
