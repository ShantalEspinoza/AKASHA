"""Resumen local, de solo lectura, para evidencias del piloto.

NO cuantifica usuarios externos, conversiones ni pruebas de usabilidad.
"""
import json

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Avg

from academia.models import Institution
from oferta.models import ComentarioPiloto, DecisionOferta, EvaluacionEscenario, OfertaCarga


class Command(BaseCommand):
    help = "Inventario de actividad de oferta por institucion (sin escritura ni datos personales)."

    def add_arguments(self, parser):
        parser.add_argument('--institution', metavar='SLUG', help='Slug de la institucion a consultar.')
        parser.add_argument('--list-institutions', action='store_true', help='Lista slugs disponibles (sin cifras).')
        parser.add_argument('--format', choices=('text', 'json'), default='text')

    def handle(self, *args, **options):
        slug = options['institution']
        if options['list_institutions']:
            if slug:
                raise CommandError('Usa --list-institutions o --institution, no ambos.')
            slugs = list(Institution.objects.order_by('slug').values_list('slug', flat=True))
            if options['format'] == 'json':
                self.stdout.write(json.dumps({'instituciones': slugs}, ensure_ascii=False))
            else:
                self.stdout.write('Instituciones disponibles (slugs):')
                for item in slugs:
                    self.stdout.write(f'  {item}')
            return
        if not slug:
            raise CommandError('Indica --institution SLUG o --list-institutions.')
        institution = Institution.objects.filter(slug=slug).first()
        if institution is None:
            raise CommandError('No se encontro una institucion con ese slug.')

        ident = institution.pk
        snapshots = OfertaCarga.objects.filter(institution_id=ident)
        assessments = EvaluacionEscenario.objects.filter(snapshot__institution_id=ident)
        decisions = DecisionOferta.objects.filter(assessment__snapshot__institution_id=ident)
        feedback = ComentarioPiloto.objects.filter(snapshot__institution_id=ident)
        average = feedback.aggregate(value=Avg('helpfulness'))['value']
        summary = {
            'institucion_slug': institution.slug,
            'cargas': snapshots.count(),
            'escenarios': assessments.count(),
            'decisiones': decisions.count(),
            'valoraciones_internas': feedback.count(),
            'cuentas_que_respondieron': feedback.values('author_id').distinct().count(),
            'utilidad_media_interna_1a5': round(float(average), 2) if average is not None else None,
            'cargas_con_decisiones': snapshots.filter(assessments__decisions__isnull=False).distinct().count(),
            'advertencia': 'Actividad interna: NO demuestra validacion con usuarios externos, visitas o conversiones.',
        }
        if options['format'] == 'json':
            self.stdout.write(json.dumps(summary, ensure_ascii=False, sort_keys=True))
            return
        self.stdout.write('AKASHA - auditoria descriptiva del MVP (solo lectura)')
        for label, key in (
            ('Institucion (slug)', 'institucion_slug'),
            ('Cargas', 'cargas'), ('Escenarios', 'escenarios'),
            ('Decisiones', 'decisiones'), ('Valoraciones internas', 'valoraciones_internas'),
            ('Cuentas que respondieron', 'cuentas_que_respondieron'),
            ('Utilidad promedio 1-5', 'utilidad_media_interna_1a5'),
            ('Cargas con decisiones', 'cargas_con_decisiones'),
        ):
            value = summary[key]
            self.stdout.write(f'{label}: {value if value is not None else "sin datos"}')
        self.stdout.write('ADVERTENCIA: ' + summary['advertencia'])
