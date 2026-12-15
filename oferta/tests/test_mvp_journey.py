"""Pruebas de integracion del MVP (datos sintéticos SOLO en base de pruebas Django)."""
import io
import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from academia.models import Institution, Membership
from oferta.models import ComentarioPiloto, DecisionOferta, EvaluacionEscenario, GrupoOferta, OfertaCarga


DATA = (
    'periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n'
    '2027-1,Sistemas,PRO101,Programacion I,A,10,18,2400.00\n'
    '2027-1,Sistemas,PRO101,Programacion I,B,11,18,2400.00\n'
    '2027-1,Sistemas,PRO101,Programacion I,C,9,18,2400.00\n'
).encode('utf-8')


class MVPJourneyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Institution.objects.create(name='Institucion de prueba A', slug='mvp-prueba-a')
        cls.other = Institution.objects.create(name='Institucion de prueba B', slug='mvp-prueba-b')
        users = get_user_model()
        cls.coord = users.objects.create_user(username='mvp_coord_a', password='solo-pruebas')
        cls.coord_other = users.objects.create_user(username='mvp_coord_b', password='solo-pruebas')
        cls.teacher = users.objects.create_user(username='mvp_teacher_a', password='solo-pruebas')
        Membership.objects.create(user=cls.coord, institution=cls.org, role='coordinator')
        Membership.objects.create(user=cls.coord_other, institution=cls.other, role='coordinator')
        Membership.objects.create(user=cls.teacher, institution=cls.org, role='teacher')

    def upload(self, contents=DATA):
        return self.client.post(reverse('offer_index'), {
            'document': SimpleUploadedFile('pilot_sintetico.csv', contents, content_type='text/csv')
        })

    def create_snapshot_and_assessment(self):
        self.client.force_login(self.coord)
        result = self.upload()
        self.assertEqual(result.status_code, 302)
        snapshot = OfertaCarga.objects.get(institution=self.org)
        groups = list(snapshot.groups.order_by('section'))
        response = self.client.post(
            reverse('offer_scenario', args=[snapshot.pk]) + '?career=Sistemas&code=PRO101',
            {'intent': 'save', 'retained_groups': [str(groups[0].pk), str(groups[1].pk)],
             'explanation': 'Verificar capacidad docente y aulas antes de tomar una decision.'},
        )
        self.assertEqual(response.status_code, 302)
        return snapshot, EvaluacionEscenario.objects.get(snapshot=snapshot)

    def test_end_to_end_upload_scenario_decision_feedback_and_exports(self):
        snapshot, assessment = self.create_snapshot_and_assessment()
        self.assertEqual(self.client.get(reverse('offer_detail', args=[snapshot.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('offer_workflow', args=[snapshot.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('offer_evaluation', args=[snapshot.pk, assessment.pk])).status_code, 200)
        response = self.client.post(reverse('offer_decide', args=[snapshot.pk, assessment.pk]), {
            'result': 'revisar',
            'justification': 'El analisis requiere verificar horarios y disponibilidad antes de ejecutarse.',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(DecisionOferta.objects.filter(assessment=assessment).count(), 1)
        response = self.client.post(reverse('offer_feedback', args=[snapshot.pk]), {
            'helpfulness': '4', 'observation': 'Es necesario revisar el calendario real de aulas.'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ComentarioPiloto.objects.filter(snapshot=snapshot).count(), 1)
        self.assertEqual(self.client.get(reverse('offer_report', args=[snapshot.pk])).status_code, 200)
        decisions_csv = self.client.get(reverse('offer_decision_report', args=[snapshot.pk]))
        self.assertEqual(decisions_csv.status_code, 200)
        self.assertIn('revisar', decisions_csv.content.decode('utf-8-sig'))
        metrics = self.client.get(reverse('offer_validation'))
        self.assertEqual(metrics.status_code, 200)
        self.assertEqual(metrics.context['summary']['snapshots'], 1)
        self.assertEqual(metrics.context['summary']['decisions'], 1)
        self.assertEqual(metrics.context['summary']['feedback'], 1)
        self.assertEqual(GrupoOferta.objects.filter(snapshot=snapshot).count(), 3)
        self.assertEqual(snapshot.period, '2027-1')

    def test_bad_csv_is_rejected_atomically(self):
        self.client.force_login(self.coord)
        response = self.upload(DATA.replace(b',9,18,2400.00', b',99,18,2400.00'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(OfertaCarga.objects.exists())
        self.assertFalse(GrupoOferta.objects.exists())

    def test_cannot_preliminarily_validate_unverified_hypothesis(self):
        snapshot, assessment = self.create_snapshot_and_assessment()
        response = self.client.post(reverse('offer_decide', args=[snapshot.pk, assessment.pk]), {
            'result': 'preliminar', 'justification': 'La validacion preliminar no debe saltarse las comprobaciones.'
        })
        self.assertEqual(response.status_code, 400)
        self.assertFalse(DecisionOferta.objects.exists())

    def test_cross_institution_cannot_read_or_decide(self):
        snapshot, assessment = self.create_snapshot_and_assessment()
        self.client.force_login(self.coord_other)
        for url in (
            reverse('offer_detail', args=[snapshot.pk]),
            reverse('offer_workflow', args=[snapshot.pk]),
            reverse('offer_decision_report', args=[snapshot.pk]),
            reverse('offer_evaluation', args=[snapshot.pk, assessment.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(reverse('offer_decide', args=[snapshot.pk, assessment.pk]), {
            'result': 'revisar', 'justification': 'Intento ajeno que debe rechazarse por institucion.'
        }).status_code, 404)
        self.assertEqual(self.client.get(reverse('offer_validation')).context['summary']['snapshots'], 0)

    def test_teacher_cannot_run_coordinator_journey(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('offer_index')).status_code, 403)
        self.assertEqual(self.client.get(reverse('offer_validation')).status_code, 403)
        self.assertEqual(self.upload().status_code, 403)

    def test_audit_command_scopes_counts_and_avoids_names(self):
        self.create_snapshot_and_assessment()
        other_output = io.StringIO()
        call_command('auditar_mvp', institution='mvp-prueba-b', format='json', stdout=other_output)
        foreign_summary = json.loads(other_output.getvalue())
        self.assertEqual(foreign_summary['cargas'], 0)
        out = io.StringIO()
        call_command('auditar_mvp', institution='mvp-prueba-a', format='json', stdout=out)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary['cargas'], 1)
        self.assertEqual(summary['escenarios'], 1)
        self.assertIsNone(summary['utilidad_media_interna_1a5'])
        self.assertNotIn(self.coord.username, out.getvalue())
        self.assertIn('NO demuestra', out.getvalue())

    def test_audit_requires_explicit_institution(self):
        with self.assertRaises(CommandError):
            call_command('auditar_mvp', stdout=io.StringIO())
        with self.assertRaises(CommandError):
            call_command('auditar_mvp', institution='inexistente', stdout=io.StringIO())

    def test_audit_listing_and_read_only(self):
        out = io.StringIO()
        call_command('auditar_mvp', list_institutions=True, format='json', stdout=out)
        self.assertIn('mvp-prueba-a', json.loads(out.getvalue())['instituciones'])
        self.assertEqual(OfertaCarga.objects.count(), 0)
        self.assertEqual(DecisionOferta.objects.count(), 0)
