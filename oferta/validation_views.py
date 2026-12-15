"""Indicadores descriptivos de uso y feedback interno para el piloto de AKASHA.

Sin inferir visitas, conversiones de usuarios o aprendizaje validado.
El acceso está limitado a coordinación de la institución autenticada.
"""
import csv

from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from academia.permissions import require_coordinator, require_membership
from .models import ComentarioPiloto, DecisionOferta, EvaluacionEscenario, OfertaCarga


def _owner(request):
    membership = require_membership(request.user)
    require_coordinator(membership)
    return membership


def _metrics(membership):
    """Contar registros propios, nunca mezclar instituciones ni inventar tráfico."""
    iid = membership.institution_id
    snapshots = OfertaCarga.objects.filter(institution_id=iid)
    assessments = EvaluacionEscenario.objects.filter(snapshot__institution_id=iid)
    decisions = DecisionOferta.objects.filter(assessment__snapshot__institution_id=iid)
    feedback = ComentarioPiloto.objects.filter(snapshot__institution_id=iid)
    rows = []
    # El MVP limita el historial visible a 20 para evitar tablas interminables.
    for snapshot in snapshots.order_by('-created_at','-pk')[:20]:
        own_assessments = assessments.filter(snapshot_id=snapshot.pk)
        own_feedback = feedback.filter(snapshot_id=snapshot.pk)
        rows.append({
            'snapshot': snapshot,
            'assessments': own_assessments.count(),
            'decisions': decisions.filter(assessment__snapshot_id=snapshot.pk).count(),
            'feedback': own_feedback.count(),
        })
    summary = {
        'snapshots': snapshots.count(),
        'assessments': assessments.count(),
        'decisions': decisions.count(),
        'feedback': feedback.count(),
        'respondents': feedback.values('author_id').distinct().count(),
        'average': feedback.aggregate(avg=Avg('helpfulness'))['avg'],
        'snapshots_with_assessments': snapshots.filter(assessments__isnull=False).distinct().count(),
        'snapshots_with_decisions': snapshots.filter(assessments__decisions__isnull=False).distinct().count(),
    }
    return summary, rows


@login_required
@require_GET
@never_cache
def validation(request):
    membership = _owner(request)
    summary, rows = _metrics(membership)
    observations = (
        ComentarioPiloto.objects.filter(snapshot__institution_id=membership.institution_id)
        .exclude(observation='')
        .select_related('snapshot').order_by('-created_at','-pk')[:12]
    )
    return render(request, 'oferta/validation.html', {
        'membership': membership,
        'summary': summary,
        'rows': rows,
        'observations': observations,
    })


@login_required
@require_GET
@never_cache
def validation_csv(request):
    membership = _owner(request)
    summary, rows = _metrics(membership)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="akasha_piloto_indicadores.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['metrica', 'valor'])
    for key, label in (
        ('snapshots', 'cargas_registradas'), ('assessments', 'escenarios_registrados'),
        ('decisions', 'decisiones_documentadas'), ('feedback', 'valoraciones_internas'),
        ('respondents', 'cuentas_que_respondieron'),
        ('snapshots_with_assessments', 'cargas_con_escenario'),
        ('snapshots_with_decisions', 'cargas_con_decision'),
    ):
        writer.writerow([label, summary[key]])
    writer.writerow(['promedio_utilidad_interna_1a5',
                     f"{summary['average']:.2f}" if summary['average'] is not None else ''])
    writer.writerow([])
    writer.writerow(['carga_id','periodo','fecha','escenarios','decisiones','valoraciones'])
    for item in rows:
        snap = item['snapshot']
        # Periodos introducidos por instituciones no pueden convertirse en formulas en Excel.
        period = str(snap.period)
        if period.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
            period = "'" + period
        writer.writerow([
            snap.pk, period, snap.created_at.date().isoformat(),
            item['assessments'], item['decisions'], item['feedback'],
        ])
    # Sin nombres de usuarios, comentarios abiertos, correos ni identificadores personales.
    return response
