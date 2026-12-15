"""Regresión del tablero de validación del MVP: aislamiento y exportación."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academia.models import Institution, Membership
from oferta.models import ComentarioPiloto, DecisionOferta, EvaluacionEscenario, OfertaCarga
from oferta.services import create_snapshot

DATA = (
    "periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n"
    "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400.00\n"
).encode('utf-8')


class PilotValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Institution.objects.create(name='Centro A', slug='validacion-a')
        cls.other_org = Institution.objects.create(name='Centro B', slug='validacion-b')
        U = get_user_model()
        cls.coord = U.objects.create_user(username='valid_coord', password='tests-only')
        cls.teacher = U.objects.create_user(username='valid_teacher', password='tests-only')
        cls.other_coord = U.objects.create_user(username='valid_other', password='tests-only')
        Membership.objects.create(user=cls.coord, institution=cls.org, role='coordinator')
        Membership.objects.create(user=cls.teacher, institution=cls.org, role='teacher')
        Membership.objects.create(user=cls.other_coord, institution=cls.other_org, role='coordinator')

    def snapshot(self, user=None):
        user = user or self.coord
        membership = Membership.objects.get(user=user)
        return create_snapshot(membership=membership, user=user, file_contents=DATA, filename='test.csv')

    def test_requires_login(self):
        self.assertEqual(self.client.get(reverse('offer_validation')).status_code, 302)
        self.assertEqual(self.client.get(reverse('offer_validation_csv')).status_code, 302)

    def test_teacher_forbidden(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('offer_validation')).status_code, 403)
        self.assertEqual(self.client.get(reverse('offer_validation_csv')).status_code, 403)

    def test_empty_state_does_not_invent_feedback(self):
        self.client.force_login(self.coord)
        page = self.client.get(reverse('offer_validation'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Todavía no hay observaciones escritas.')
        self.assertContains(page, 'No equivalen a validación de mercado')

    def test_correct_aggregates_for_own_institution(self):
        snap = self.snapshot()
        ev = EvaluacionEscenario.objects.create(
            snapshot=snap, career='Sistemas', subject_code='PRO101',
            retained_group_ids=[], enrollment=10, proposed_capacity=18,
            baseline_cost_bs='2400.00', proposed_cost_bs='2400.00',
            capacity_compatible=True, explanation='Propuesta bajo revisión.',
            created_by=self.coord,
        )
        DecisionOferta.objects.create(
            assessment=ev, result='revisar', justification='Revisar la viabilidad',
            created_by=self.coord,
        )
        ComentarioPiloto.objects.create(snapshot=snap, author=self.coord, helpfulness=4, observation='Falta un calendario.')
        self.client.force_login(self.coord)
        page = self.client.get(reverse('offer_validation'))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context['summary']['snapshots'], 1)
        self.assertEqual(page.context['summary']['assessments'], 1)
        self.assertEqual(page.context['summary']['decisions'], 1)
        self.assertEqual(page.context['summary']['feedback'], 1)
        self.assertEqual(page.context['summary']['respondents'], 1)
        self.assertContains(page, 'Falta un calendario.')

    def test_other_institution_records_are_invisible(self):
        foreign = self.snapshot(self.other_coord)
        ComentarioPiloto.objects.create(snapshot=foreign, author=self.other_coord,
                                       helpfulness=1, observation='MENSAJE_PRIVADO_DE_OTRA_UNIVERSIDAD')
        self.client.force_login(self.coord)
        page = self.client.get(reverse('offer_validation'))
        self.assertEqual(page.context['summary']['snapshots'], 0)
        self.assertEqual(page.context['summary']['feedback'], 0)
        self.assertNotContains(page, 'MENSAJE_PRIVADO_DE_OTRA_UNIVERSIDAD')
        export = self.client.get(reverse('offer_validation_csv'))
        self.assertNotIn('MENSAJE_PRIVADO_DE_OTRA_UNIVERSIDAD',export.content.decode('utf-8'))
        self.assertNotIn(f',{foreign.pk},',export.content.decode('utf-8'))

    def test_csv_headers_no_usernames_or_free_text(self):
        snap = self.snapshot()
        ComentarioPiloto.objects.create(snapshot=snap,author=self.coord,helpfulness=5,
                                      observation='NUNCA_EXPORTAR_ESTE_COMENTARIO')
        self.client.force_login(self.coord)
        export=self.client.get(reverse('offer_validation_csv'))
        self.assertEqual(export.status_code, 200)
        self.assertEqual(export['Content-Type'].split(';')[0], 'text/csv')
        self.assertIn('cargas_registradas',export.content.decode('utf-8-sig'))
        self.assertNotIn('NUNCA_EXPORTAR_ESTE_COMENTARIO',export.content.decode('utf-8'))
        self.assertNotIn(self.coord.username,export.content.decode('utf-8'))

    def test_navigation_is_local_and_preserves_dashboard(self):
        self.client.force_login(self.coord)
        page=self.client.get(reverse('offer_index'))
        self.assertContains(page, reverse('offer_validation'))
        self.assertNotContains(page, 'oferta_piloto_corte_a.csv')
        validation=self.client.get(reverse('offer_validation'))
        self.assertContains(validation, 'aria-current="page"')
        self.assertContains(validation, 'OFERTA / VALIDACIÓN')

    def test_report_is_read_only_and_uses_get(self):
        self.client.force_login(self.coord)
        self.assertEqual(self.client.post(reverse('offer_validation')).status_code, 405)
        self.assertEqual(self.client.post(reverse('offer_validation_csv')).status_code, 405)
        self.assertEqual(OfertaCarga.objects.count(), 0)
