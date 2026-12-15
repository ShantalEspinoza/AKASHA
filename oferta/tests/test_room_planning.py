"""Cobertura del incremento 0.4.0: aislamiento, integridad, detección y auditoría."""
from datetime import time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academia.models import Institution, Membership
from oferta.models import (
    AsignacionAulaOferta, AulaOferta, DecisionOferta, EvaluacionEscenario,
    EvidenciaOferta,
)
from oferta.room_planning import evaluate_room_plan
from oferta.services import create_snapshot

DATA = (
    "periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n"
    "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,B,11,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,C,9,18,2400.00\n"
).encode("utf-8")


class RoomPlanningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Institution.objects.create(name="Universidad A", slug="universidad-a")
        cls.other = Institution.objects.create(name="Universidad B", slug="universidad-b")
        User = get_user_model()
        cls.coord = User.objects.create_user(username="coordA", password="test-pass-123")
        cls.outside = User.objects.create_user(username="coordB", password="test-pass-123")
        cls.teacher = User.objects.create_user(username="teacherA", password="test-pass-123")
        cls.membership = Membership.objects.create(user=cls.coord, institution=cls.org, role="coordinator")
        Membership.objects.create(user=cls.outside, institution=cls.other, role="coordinator")
        Membership.objects.create(user=cls.teacher, institution=cls.org, role="teacher")

    def setUp(self):
        self.snapshot = create_snapshot(
            membership=self.membership, user=self.coord, file_contents=DATA, filename="oferta.csv",
        )
        self.groups = list(self.snapshot.groups.order_by("pk"))
        self.assessment = EvaluacionEscenario.objects.create(
            snapshot=self.snapshot, career="Sistemas", subject_code="PRO101",
            retained_group_ids=[g.pk for g in self.groups], enrollment=30, proposed_capacity=54,
            baseline_cost_bs="7200", proposed_cost_bs="7200", capacity_compatible=True,
            explanation="Revisión previa a cualquier modificación de la oferta académica.",
            constraint_checks={key: "reviewed" for key in (
                "horarios", "contratos", "continuidad", "infraestructura",
            )}, created_by=self.coord,
        )
        self.room = AulaOferta.objects.create(
            institution=self.org, code="B204", capacity=35, created_by=self.coord,
        )
        self.client.force_login(self.coord)

    @property
    def plan_url(self):
        return reverse("offer_room_plan", args=(self.snapshot.pk, self.assessment.pk))

    def slot(self, *, group=None, room=None, day="lun", start="08:00", end="09:00"):
        return self.client.post(self.plan_url, {
            "group": (group or self.groups[0]).pk, "room": (room or self.room).pk,
            "weekday": day, "start_time": start, "end_time": end,
        })

    def room_create(self, code="A101", capacity=30):
        return self.client.post(reverse("offer_rooms"), {
            "code": code, "capacity": capacity, "description": "Aula de docencia",
        })

    def all_evidence_verified(self):
        for category in ("horarios", "contratos", "continuidad", "infraestructura"):
            EvidenciaOferta.objects.create(
                assessment=self.assessment, category=category, reference=f"acta-{category}",
                description="Confirmación documentada y contrastada externamente.",
                created_by=self.coord, verified_by=self.coord, verified_at=timezone.now(),
            )

    def valid_plan(self):
        for idx, g in enumerate(self.groups):
            result = self.slot(group=g, start=f"{8+idx:02}:00", end=f"{9+idx:02}:00")
            self.assertEqual(result.status_code, 302)

    def test_room_creation_and_case_normalization(self):
        self.assertEqual(self.room_create(code="a101").status_code, 302)
        self.assertTrue(AulaOferta.objects.filter(institution=self.org, code="A101").exists())
        self.assertEqual(self.room_create(code="a101").status_code, 400)

    def test_room_rejects_bad_code_and_capacity(self):
        self.assertEqual(self.room_create(code="=SUM()", capacity=25).status_code, 400)
        self.assertEqual(self.room_create(code="A101", capacity=0).status_code, 400)
        self.assertFalse(AulaOferta.objects.filter(code="A101").exists())

    def test_teacher_cannot_access_rooms_or_plan(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("offer_rooms")).status_code, 403)
        self.assertEqual(self.client.post(reverse("offer_rooms"), {"code": "A101", "capacity": 20}).status_code, 403)
        self.assertEqual(self.client.get(self.plan_url).status_code, 403)

    def test_room_catalogue_has_local_navigation_and_counts(self):
        self.assertEqual(self.room_create(code="C305", capacity=42).status_code, 302)
        response = self.client.get(reverse("offer_rooms"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["rooms_count"], 2)
        self.assertEqual(response.context["rooms_active_count"], 2)
        self.assertContains(response, 'aria-label="Secciones de Inteligencia de oferta"')
        self.assertContains(response, 'href="' + reverse("offer_staff") + '"')

    def test_tenant_isolation_on_resource_listing(self):
        alien = AulaOferta.objects.create(institution=self.other, code="O999", capacity=35, created_by=self.outside)
        response = self.client.get(reverse("offer_rooms"))
        self.assertNotContains(response, "O999")
        self.assertEqual(self.slot(room=alien).status_code, 400)
        self.assertEqual(AsignacionAulaOferta.objects.count(), 0)

    def test_tenant_cannot_open_or_change_other_assessment(self):
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.plan_url).status_code, 404)
        self.assertEqual(self.slot().status_code, 404)
        self.assertEqual(self.client.get(reverse("offer_room_plan_csv", args=(self.snapshot.pk, self.assessment.pk))).status_code, 404)

    def test_slot_valid_and_report_requires_all_groups(self):
        self.assertEqual(self.slot().status_code, 302)
        report = evaluate_room_plan(self.assessment)
        self.assertFalse(report.ready)
        self.assertEqual(report.planned_groups, 1)
        self.assertEqual(report.required_groups, 3)
        self.valid_plan_other_two()
        self.assertTrue(evaluate_room_plan(self.assessment).ready)

    def valid_plan_other_two(self):
        for idx, group in enumerate(self.groups[1:], 1):
            self.assertEqual(self.slot(group=group, start=f"{8+idx:02}:00", end=f"{9+idx:02}:00").status_code, 302)

    def test_rejects_room_overlap(self):
        self.assertEqual(self.slot().status_code, 302)
        self.assertEqual(self.slot(group=self.groups[1], start="08:30", end="09:30").status_code, 400)
        self.assertEqual(AsignacionAulaOferta.objects.count(), 1)

    def test_rejects_same_group_overlap_even_in_different_room(self):
        another = AulaOferta.objects.create(institution=self.org, code="B205", capacity=40, created_by=self.coord)
        self.assertEqual(self.slot().status_code, 302)
        self.assertEqual(self.slot(room=another, start="08:30", end="09:30").status_code, 400)
        self.assertEqual(AsignacionAulaOferta.objects.count(), 1)

    def test_adjacent_slots_are_permitted(self):
        self.assertEqual(self.slot().status_code, 302)
        self.assertEqual(self.slot(group=self.groups[1], start="09:00", end="10:00").status_code, 302)
        self.assertEqual(AsignacionAulaOferta.objects.count(), 2)

    def test_merged_groups_need_enough_physical_places_for_total_demand(self):
        self.assessment.retained_group_ids = [self.groups[0].pk, self.groups[1].pk]
        self.assessment.save(update_fields=["retained_group_ids"])
        room_a = AulaOferta.objects.create(institution=self.org, code="R011", capacity=11, created_by=self.coord)
        room_b = AulaOferta.objects.create(institution=self.org, code="R012", capacity=12, created_by=self.coord)
        self.assertEqual(self.slot(group=self.groups[0], room=room_a).status_code, 302)
        self.assertEqual(self.slot(group=self.groups[1], room=room_b, start="09:00", end="10:00").status_code, 302)
        report = evaluate_room_plan(self.assessment)
        self.assertFalse(report.ready)
        self.assertEqual(report.planned_groups, 2)
        self.assertTrue(any("suma de plazas" in item for item in report.issues))

    def test_rejects_room_too_small_or_time_reversed(self):
        small = AulaOferta.objects.create(institution=self.org, code="SM01", capacity=7, created_by=self.coord)
        self.assertEqual(self.slot(room=small).status_code, 400)
        self.assertEqual(self.slot(start="11:00", end="10:00").status_code, 400)
        self.assertFalse(AsignacionAulaOferta.objects.exists())

    def test_rejects_group_not_retained(self):
        self.assessment.retained_group_ids = [self.groups[0].pk]
        self.assessment.save(update_fields=["retained_group_ids"])
        self.assertEqual(self.slot(group=self.groups[1]).status_code, 400)

    def test_soft_cancel_keeps_audit_and_reopens_time(self):
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        url = reverse("offer_cancel_slot", args=(self.snapshot.pk, self.assessment.pk, slot.pk))
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {}).status_code, 302)
        slot.refresh_from_db()
        self.assertIsNone(slot.cancelled_at)
        self.assertEqual(self.client.post(url, {"confirm": "yes"}).status_code, 302)
        slot.refresh_from_db()
        self.assertIsNotNone(slot.cancelled_at)
        self.assertEqual(slot.cancelled_by, self.coord)
        self.assertEqual(self.slot().status_code, 302)
        self.assertEqual(AsignacionAulaOferta.objects.count(), 2)

    def test_deactivation_flags_prior_plans(self):
        self.valid_plan()
        response = self.client.post(reverse("offer_deactivate_room", args=(self.room.pk,)), {"confirm": "yes"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(evaluate_room_plan(self.assessment).ready)
        self.assertEqual(self.slot(start="12:00", end="13:00").status_code, 400)

    def test_preliminary_decision_requires_room_plan_for_real_group_ids(self):
        self.all_evidence_verified()
        target = reverse("offer_decide", args=(self.snapshot.pk, self.assessment.pk))
        payload = {"result": "preliminar", "justification": "Se revisaron las restricciones y se documentó la propuesta institucional."}
        self.assertEqual(self.client.post(target, payload).status_code, 400)
        self.assertFalse(DecisionOferta.objects.exists())
        self.valid_plan()
        self.assertEqual(self.client.post(target, payload).status_code, 302)
        saved = DecisionOferta.objects.get()
        self.assertTrue(saved.evaluation_snapshot["eligible"])
        self.assertTrue(saved.evaluation_snapshot["room_plan"]["ready"])

    def test_frozen_decision_plan_is_immutable_after_cancel(self):
        self.valid_plan()
        target = reverse("offer_decide", args=(self.snapshot.pk, self.assessment.pk))
        response = self.client.post(target, {
            "result": "revisar", "justification": "Se registra el análisis preliminar de horarios y espacios institucionales.",
        })
        self.assertEqual(response.status_code, 302)
        recorded = DecisionOferta.objects.get().evaluation_snapshot
        slot = AsignacionAulaOferta.objects.first()
        self.client.post(reverse("offer_cancel_slot", args=(self.snapshot.pk, self.assessment.pk, slot.pk)), {"confirm": "yes"})
        self.assertEqual(recorded, DecisionOferta.objects.get().evaluation_snapshot)
        self.assertTrue(recorded["room_plan"]["ready"])
        self.assertFalse(evaluate_room_plan(self.assessment).ready)

    def test_plan_export_scoped_and_is_draft(self):
        self.assertEqual(self.slot().status_code, 302)
        response = self.client.get(reverse("offer_room_plan_csv", args=(self.snapshot.pk, self.assessment.pk)))
        self.assertEqual(response.status_code, 200)
        self.assertIn("BORRADOR NO RESERVA", response.content.decode("utf-8-sig"))
        self.assertIn("B204", response.content.decode("utf-8-sig"))
        self.assertIn("text/csv", response["Content-Type"])

    def test_disabling_alien_room_not_allowed(self):
        alien = AulaOferta.objects.create(institution=self.other, code="T500", capacity=30, created_by=self.outside)
        self.assertEqual(self.client.post(reverse("offer_deactivate_room", args=(alien.pk,)), {"confirm": "yes"}).status_code, 404)
        alien.refresh_from_db()
        self.assertTrue(alien.active)
