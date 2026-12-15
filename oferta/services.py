"""Servicio de importación: parseo antes de escritura, transacción y aislamiento institucional."""

from django.db import transaction

from academia.models import Course
from .csv_import import parse_offer_csv
from .models import GrupoOferta, OfertaCarga


@transaction.atomic
def create_snapshot(*, membership, user, file_contents: bytes, filename: str) -> OfertaCarga:
    period, records, digest = parse_offer_csv(file_contents)
    snapshot = OfertaCarga.objects.create(
        institution=membership.institution,
        period=period,
        source_sha256=digest,
        original_filename=filename[:180],
        created_by=user,
    )
    linked_courses = {
        c.code: c
        for c in Course.objects.filter(
            institution_id=membership.institution_id,
            code__in={r.code for r in records},
        )
    }
    GrupoOferta.objects.bulk_create([
        GrupoOferta(
            snapshot=snapshot,
            career=row.career,
            subject_code=row.code,
            subject_name=row.subject,
            section=row.section,
            students=row.students,
            capacity=row.capacity,
            teaching_cost_bs=row.cost,
            source_course=linked_courses.get(row.code),
        )
        for row in records
    ])
    return snapshot
