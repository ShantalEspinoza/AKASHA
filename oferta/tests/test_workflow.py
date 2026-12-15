"""Pruebas para el flujo institucional sobre el módulo real de AKASHA 0.2.2."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academia.models import Institution, Membership
from oferta.models import DecisionOferta, EvidenciaOferta, EvaluacionEscenario, PoliticaOferta
from oferta.services import create_snapshot
from oferta.workflow import evaluate_feasibility

DATA = (
    "periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n"
    "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,B,11,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,C,9,18,2400.00\n"
).encode("utf-8")


class OfferWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Institution.objects.create(name="Centro A", slug="centro-a")
        cls.other = Institution.objects.create(name="Centro B", slug="centro-b")
        U = get_user_model()
        cls.owner = U.objects.create_user(username="coordinacionA", password="pass123")
        cls.outside = U.objects.create_user(username="coordinacionB", password="pass123")
        cls.teacher = U.objects.create_user(username="docenteB", password="pass123")
        cls.owner_membership = Membership.objects.create(user=cls.owner, institution=cls.org, role="coordinator")
        Membership.objects.create(user=cls.outside, institution=cls.other, role="coordinator")
        Membership.objects.create(user=cls.teacher, institution=cls.org, role="teacher")

    def make_assessment(self, checks=None, compatible=True, capacity=36):
        snap = create_snapshot(membership=self.owner_membership, user=self.owner, file_contents=DATA, filename="datos.csv")
        assessment = EvaluacionEscenario.objects.create(
            snapshot=snap, career="Sistemas", subject_code="PRO101", retained_group_ids=[],
            enrollment=30, proposed_capacity=capacity, baseline_cost_bs="7200.00",
            proposed_cost_bs="4800.00", capacity_compatible=compatible,
            explanation="Revisar horarios, contratos y continuidad académica.",
            constraint_checks=checks or {}, created_by=self.owner,
        )
        return snap, assessment

    def url(self, name, snap, assessment=None, evidence=None):
        ids = [snap.pk]
        if assessment is not None:
            ids.append(assessment.pk)
        if evidence is not None:
            ids.append(evidence.pk)
        return reverse(name, args=ids)

    def post_decision(self, snap, assessment, result="preliminar"):
        return self.client.post(self.url("offer_decide", snap, assessment), {
            "result": result,
            "justification": "Decisión documentada por coordinación para continuar el análisis institucional.",
        })

    def test_index_only_offers_empty_template(self):
        self.client.force_login(self.owner)
        page = self.client.get(reverse("offer_index"))
        self.assertContains(page, "oferta_plantilla_vacia.csv")
        self.assertNotContains(page, "oferta_piloto_corte_a.csv")
        self.assertNotContains(page, "oferta_piloto_corte_b.csv")

    def test_policy_has_local_navigation_but_not_document_dashboard(self):
        self.client.force_login(self.owner)
        page = self.client.get(reverse("offer_policy"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'aria-label="Secciones de Inteligencia de oferta"')
        self.assertContains(page, 'aria-current="page"')
        self.assertContains(page, 'href="' + reverse("offer_staff") + '"')

    def test_initial_policy_and_update_scoped_to_institution(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("offer_policy")).status_code, 200)
        policy = PoliticaOferta.objects.get(institution=self.org)
        self.assertEqual((policy.low_occupancy_pct, policy.high_occupancy_pct), (60, 95))
        self.assertEqual(self.client.post(reverse("offer_policy"), {"low_occupancy_pct": 50, "high_occupancy_pct": 90}).status_code, 302)
        policy.refresh_from_db()
        self.assertEqual(policy.high_occupancy_pct, 90)
        self.assertFalse(PoliticaOferta.objects.filter(institution=self.other).exists())

    def test_rejects_invalid_policy_thresholds(self):
        self.client.force_login(self.owner)
        self.client.get(reverse("offer_policy"))
        response = self.client.post(reverse("offer_policy"), {"low_occupancy_pct": 91, "high_occupancy_pct": 90})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PoliticaOferta.objects.get(institution=self.org).high_occupancy_pct, 95)

    def test_preliminary_decision_rejected_without_evidence(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.owner)
        response = self.post_decision(snap, assessment)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(DecisionOferta.objects.exists())

    def test_other_decisions_allowed_while_pending(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.owner)
        response = self.post_decision(snap, assessment, result="ajustar")
        self.assertEqual(response.status_code, 302)
        d = DecisionOferta.objects.get()
        self.assertFalse(d.evaluation_snapshot["eligible"])
        self.assertEqual(d.result, "ajustar")

    def test_evidence_workflow_and_preliminary_decision(self):
        checks = {key: "reviewed" for key in ("horarios", "contratos", "continuidad", "infraestructura")}
        snap, assessment = self.make_assessment(checks)
        self.client.force_login(self.owner)
        for category in checks:
            response = self.client.post(self.url("offer_add_evidence", snap, assessment), {
                "category": category, "reference": "acta-" + category,
                "description": "Confirmación institucional documentada de la condición " + category,
            })
            self.assertEqual(response.status_code, 302)
        self.assertEqual(EvidenciaOferta.objects.count(), 4)
        self.assertEqual(self.post_decision(snap, assessment).status_code, 400)
        for evidence in EvidenciaOferta.objects.all():
            response = self.client.post(self.url("offer_verify_evidence", snap, assessment, evidence), {"confirmed": "yes"})
            self.assertEqual(response.status_code, 302)
        response = self.post_decision(snap, assessment)
        self.assertEqual(response.status_code, 302)
        item = DecisionOferta.objects.get()
        self.assertTrue(item.evaluation_snapshot["eligible"])
        self.assertEqual(len(item.evaluation_snapshot["verified_references"]), 4)
        self.assertEqual(snap.groups.count(), 3)  # No se altera la fuente original

    def test_high_occupancy_blocks_even_if_capacity_is_enough(self):
        snap, assessment = self.make_assessment(
            checks={key: "reviewed" for key in ("horarios", "contratos", "continuidad", "infraestructura")},
            capacity=30,
        )
        policy = PoliticaOferta.objects.create(institution=self.org, high_occupancy_pct=95)
        result = evaluate_feasibility(assessment, policy, [])
        self.assertFalse(result.eligible)
        self.assertTrue(any("supera" in issue for issue in result.blockers))

    def test_insufficient_capacity_is_always_blocking(self):
        snap, assessment = self.make_assessment(compatible=False, capacity=15)
        policy = PoliticaOferta.objects.create(institution=self.org)
        result = evaluate_feasibility(assessment, policy, [])
        self.assertFalse(result.eligible)
        self.assertTrue(any("capacidad propuesta" in issue for issue in result.blockers))

    def test_cross_institution_references_are_inaccessible(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.url("offer_workflow", snap)).status_code, 404)
        self.assertEqual(self.client.get(self.url("offer_evaluation", snap, assessment)).status_code, 404)
        self.assertEqual(self.client.post(self.url("offer_decide", snap, assessment), {"result": "ajustar", "justification": "No autorizado para esta institución"}).status_code, 404)
        self.assertEqual(self.client.get(self.url("offer_decision_report", snap)).status_code, 404)
        self.assertFalse(DecisionOferta.objects.exists())

    def test_teacher_rejected_for_all_workflow_routes(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("offer_policy")).status_code, 403)
        self.assertEqual(self.client.get(self.url("offer_workflow", snap)).status_code, 403)
        self.assertEqual(self.client.get(self.url("offer_evaluation", snap, assessment)).status_code, 403)

    def test_evidence_not_verified_without_confirmation(self):
        snap, assessment = self.make_assessment()
        evidence = EvidenciaOferta.objects.create(
            assessment=assessment, category="horarios", reference="acta-001", description="Evidencia del acta disponible", created_by=self.owner,
        )
        self.client.force_login(self.owner)
        self.client.post(self.url("offer_verify_evidence", snap, assessment, evidence), {})
        evidence.refresh_from_db()
        self.assertIsNone(evidence.verified_at)

    def test_write_endpoints_do_not_accept_get(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url("offer_add_evidence", snap, assessment)).status_code, 405)
        self.assertEqual(self.client.get(self.url("offer_decide", snap, assessment)).status_code, 405)

    def test_export_is_scoped_and_neutralizes_spreadsheet_formulas(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.owner)
        self.client.post(self.url("offer_decide", snap, assessment), {
            "result": "revisar", "justification": "=IMPORTDATA() Esta fórmula no debe ejecutarse en hojas de cálculo.",
        })
        response = self.client.get(self.url("offer_decision_report", snap))
        self.assertEqual(response.status_code, 200)
        data = response.content.decode("utf-8-sig")
        self.assertIn("'=IMPORTDATA()", data)
        self.assertIn("coordinacionA", data)
        self.assertIn("text/csv", response["Content-Type"])

    def test_report_freezes_original_evaluation(self):
        snap, assessment = self.make_assessment()
        self.client.force_login(self.owner)
        self.post_decision(snap, assessment, result="revisar")
        recorded = DecisionOferta.objects.get().evaluation_snapshot
        PoliticaOferta.objects.filter(institution=self.org).update(high_occupancy_pct=80)
        self.assertEqual(DecisionOferta.objects.get().evaluation_snapshot, recorded)
