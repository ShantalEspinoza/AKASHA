"""Pruebas de recursos docentes 0.5.0: permisos, periodos, disponibilidad, auditoría."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academia.models import Institution, Membership
from oferta.models import (
    AsignacionAulaOferta, AsignacionDocenteOferta, AulaOferta,
    DisponibilidadDocenteOferta, EvaluacionEscenario, RecursoDocenteOferta,
)
from oferta.services import create_snapshot
from oferta.staff_planning import evaluate_staff_plan

DATA = (
    "periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n"
    "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,B,11,18,2400.00\n"
).encode("utf-8")


class StaffPlanningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Institution.objects.create(name="Universidad Uno", slug="uni-uno")
        cls.other = Institution.objects.create(name="Universidad Dos", slug="uni-dos")
        User = get_user_model()
        cls.coord = User.objects.create_user(username="staffcoord", password="fake-pass-123")
        cls.other_coord = User.objects.create_user(username="othercoord", password="fake-pass-123")
        cls.teacher_user = User.objects.create_user(username="staffteacher", password="fake-pass-123")
        Membership.objects.create(user=cls.coord, institution=cls.org, role="coordinator")
        Membership.objects.create(user=cls.other_coord, institution=cls.other, role="coordinator")
        Membership.objects.create(user=cls.teacher_user, institution=cls.org, role="teacher")

    def setUp(self):
        membership = Membership.objects.get(user=self.coord)
        self.snapshot = create_snapshot(membership=membership, user=self.coord, file_contents=DATA, filename="oferta.csv")
        self.groups = list(self.snapshot.groups.order_by("pk"))
        self.assessment = EvaluacionEscenario.objects.create(
            snapshot=self.snapshot, career="Sistemas", subject_code="PRO101",
            retained_group_ids=[g.pk for g in self.groups], enrollment=21,
            proposed_capacity=36, baseline_cost_bs="4800", proposed_cost_bs="4800",
            capacity_compatible=True, explanation="Revisión preliminar de recursos y horarios.",
            created_by=self.coord,
        )
        self.room_a = AulaOferta.objects.create(institution=self.org, code="A101", capacity=40, created_by=self.coord)
        self.room_b = AulaOferta.objects.create(institution=self.org, code="B201", capacity=40, created_by=self.coord)
        self.instructor = RecursoDocenteOferta.objects.create(institution=self.org, code="DOC-01", created_by=self.coord)
        self.client.force_login(self.coord)

    def availability(self, teacher=None, period="2027-1", day="lun", start="08:00", end="12:00"):
        return self.client.post(reverse("offer_staff_availability", args=((teacher or self.instructor).pk,)), {
            "period": period, "weekday": day, "start_time": start, "end_time": end,
        })

    def slot(self, group=None, room=None, start="08:00", end="09:00"):
        return self.client.post(reverse("offer_room_plan", args=(self.snapshot.pk, self.assessment.pk)), {
            "group": (group or self.groups[0]).pk, "room": (room or self.room_a).pk,
            "weekday": "lun", "start_time": start, "end_time": end,
        })

    def assignment(self, slot, teacher=None):
        return self.client.post(reverse("offer_staff_assign", args=(self.snapshot.pk, self.assessment.pk, slot.pk)), {
            "instructor": (teacher or self.instructor).pk,
        })

    def test_resource_creation_and_duplicate_code(self):
        self.assertEqual(self.client.post(reverse("offer_staff"), {"code": "doc-03"}).status_code, 302)
        self.assertTrue(RecursoDocenteOferta.objects.filter(institution=self.org, code="DOC-03").exists())
        self.assertEqual(self.client.post(reverse("offer_staff"), {"code": "DOC-03"}).status_code, 400)

    def test_rejects_invalid_identifier(self):
        self.assertEqual(self.client.post(reverse("offer_staff"), {"code": "=CMD(1)"}).status_code, 400)
        self.assertFalse(RecursoDocenteOferta.objects.filter(code="=CMD(1)").exists())

    def test_teacher_account_cannot_manage_catalogue_or_assign(self):
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        self.client.force_login(self.teacher_user)
        self.assertEqual(self.client.get(reverse("offer_staff")).status_code, 403)
        self.assertEqual(self.client.post(reverse("offer_staff"), {"code": "DOC-04"}).status_code, 403)
        self.assertEqual(self.assignment(slot).status_code, 403)

    def test_cross_tenant_references_rejected(self):
        other = RecursoDocenteOferta.objects.create(institution=self.other, code="DOC-OTHER", created_by=self.other_coord)
        self.assertNotContains(self.client.get(reverse("offer_staff")), "DOC-OTHER")
        self.assertEqual(self.availability(teacher=other).status_code, 404)
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        self.assertEqual(self.assignment(slot, teacher=other).status_code, 404)
        self.assertEqual(AsignacionDocenteOferta.objects.count(), 0)

    def test_cross_tenant_cannot_see_or_cancel_availability(self):
        self.assertEqual(self.availability().status_code, 302)
        entry = DisponibilidadDocenteOferta.objects.get()
        self.client.force_login(self.other_coord)
        response = self.client.get(reverse("offer_staff"))
        self.assertEqual(response.status_code, 200)
        # El placeholder DOC-015 contiene el prefijo DOC-01; buscar texto parcial
        # generaba un falso positivo. Comprobar el queryset institucional real.
        self.assertNotIn(self.instructor.pk, [resource.pk for resource in response.context["resources"]])
        self.assertIsNone(response.context["current_resource"])
        self.assertEqual(self.client.post(reverse("offer_staff_availability_cancel", args=(entry.pk,)), {"confirm": "yes"}).status_code, 404)
        self.assertIsNone(DisponibilidadDocenteOferta.objects.get(pk=entry.pk).cancelled_at)

    def test_invalid_hours_and_overlapping_availability(self):
        self.assertEqual(self.availability(start="09:00", end="08:00").status_code, 400)
        self.assertEqual(self.availability().status_code, 302)
        self.assertEqual(self.availability(start="11:00", end="13:00").status_code, 400)
        self.assertEqual(DisponibilidadDocenteOferta.objects.count(), 1)

    def test_availability_restricted_by_period_and_time(self):
        self.assertEqual(self.availability(period="2028-1").status_code, 302)
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        self.assertEqual(self.assignment(slot).status_code, 302)
        self.assertFalse(AsignacionDocenteOferta.objects.exists())
        self.assertEqual(self.availability(period="2027-1", start="09:00", end="11:00").status_code, 302)
        self.assertEqual(self.assignment(slot).status_code, 302)
        self.assertFalse(AsignacionDocenteOferta.objects.exists())
        self.assertEqual(self.availability(period="2027-1", start="08:00", end="09:00").status_code, 302)
        self.assertEqual(self.assignment(slot).status_code, 302)
        self.assertEqual(AsignacionDocenteOferta.objects.count(), 1)
        self.assertTrue(evaluate_staff_plan(self.assessment).ready)

    def test_invalid_instructor_payload_does_not_crash(self):
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        response = self.client.post(reverse("offer_staff_assign", args=(self.snapshot.pk, self.assessment.pk, slot.pk)), {"instructor": "abc"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(AsignacionDocenteOferta.objects.exists())

    def test_same_teacher_cannot_overlap_in_same_hypothesis(self):
        self.assertEqual(self.availability().status_code, 302)
        self.assertEqual(self.slot().status_code, 302)
        self.assertEqual(self.slot(group=self.groups[1], room=self.room_b, start="08:30", end="09:30").status_code, 302)
        slots = list(AsignacionAulaOferta.objects.order_by("pk"))
        self.assertEqual(self.assignment(slots[0]).status_code, 302)
        self.assertEqual(self.assignment(slots[1]).status_code, 302)
        self.assertEqual(AsignacionDocenteOferta.objects.count(), 1)
        self.assertFalse(evaluate_staff_plan(self.assessment).ready)

    def test_teacher_cancellation_keeps_history_and_can_reassign(self):
        self.assertEqual(self.availability().status_code, 302)
        self.assertEqual(self.slot().status_code, 302)
        slot = AsignacionAulaOferta.objects.get()
        self.assignment(slot)
        item = AsignacionDocenteOferta.objects.get()
        url = reverse("offer_staff_unassign", args=(self.snapshot.pk, self.assessment.pk, slot.pk, item.pk))
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {}).status_code, 302)
        self.assertIsNone(AsignacionDocenteOferta.objects.get(pk=item.pk).cancelled_at)
        self.assertEqual(self.client.post(url, {"confirm": "yes"}).status_code, 302)
        item.refresh_from_db()
        self.assertIsNotNone(item.cancelled_at)
        self.assignment(slot)
        self.assertEqual(AsignacionDocenteOferta.objects.count(), 2)
        self.assertTrue(evaluate_staff_plan(self.assessment).ready)

    def test_retracting_availability_invalidates_report(self):
        self.availability()
        self.slot()
        slot = AsignacionAulaOferta.objects.get()
        self.assignment(slot)
        self.assertTrue(evaluate_staff_plan(self.assessment).ready)
        entry = DisponibilidadDocenteOferta.objects.get()
        self.client.post(reverse("offer_staff_availability_cancel", args=(entry.pk,)), {"confirm": "yes"})
        self.assertFalse(evaluate_staff_plan(self.assessment).ready)

    def test_preliminary_decision_records_teacher_state_without_changing_old_gate(self):
        self.slot()
        target = reverse("offer_decide", args=(self.snapshot.pk, self.assessment.pk))
        # Requires evidence; REVIEW decision records a frozen report even with pending teaching resources.
        response = self.client.post(target, {
            "result": "revisar", "justification": "Se mantienen pendientes de confirmación externa las condiciones docentes y horarios.",
        })
        self.assertEqual(response.status_code, 302)
        from oferta.models import DecisionOferta
        snapshot = DecisionOferta.objects.latest("pk").evaluation_snapshot
        self.assertIn("staff_plan", snapshot)
        self.assertFalse(snapshot["staff_plan"]["ready"])

    def test_staff_code_in_room_csv_export(self):
        self.availability()
        self.slot()
        slot = AsignacionAulaOferta.objects.get()
        self.assignment(slot)
        response = self.client.get(reverse("offer_room_plan_csv", args=(self.snapshot.pk, self.assessment.pk)))
        self.assertEqual(response.status_code, 200)
        self.assertIn("docente_recurso", response.content.decode("utf-8-sig"))
        self.assertIn("DOC-01", response.content.decode("utf-8-sig"))

    def test_staff_page_is_navigable_and_preserves_document_home(self):
        response = self.client.get(reverse("offer_staff"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-label="Secciones de Inteligencia de oferta"')
        self.assertContains(response, 'href="' + reverse("offer_rooms") + '"')
        self.assertContains(response, 'href="' + reverse("offer_index") + '"')
        self.assertEqual(response.context["current_resource"].pk, self.instructor.pk)
        self.assertEqual(response.context["resources_count"], 1)
        home = self.client.get(reverse("home"))
        self.assertContains(home, "Visión documental")

    def test_staff_filter_scopes_selected_resource_to_institution(self):
        other = RecursoDocenteOferta.objects.create(institution=self.other, code="DOC-OTHER", created_by=self.other_coord)
        response = self.client.get(reverse("offer_staff") + f"?resource={self.instructor.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["current_resource"].pk, self.instructor.pk)
        self.assertNotContains(response, "DOC-OTHER")
        self.assertEqual(self.client.get(reverse("offer_staff") + f"?resource={other.pk}").status_code, 404)
        self.assertEqual(self.client.get(reverse("offer_staff") + "?resource=abc").status_code, 404)

    def test_staff_availability_context_only_shows_selected_resource(self):
        second = RecursoDocenteOferta.objects.create(institution=self.org, code="DOC-02", created_by=self.coord)
        self.assertEqual(self.availability().status_code, 302)
        self.assertEqual(self.availability(teacher=second, day="mar").status_code, 302)
        response = self.client.get(reverse("offer_staff") + f"?resource={second.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["current_resource"].pk, second.pk)
        self.assertEqual(len(response.context["current_availability"]), 1)
        self.assertEqual(response.context["current_availability"][0].instructor_id, second.pk)
        self.assertEqual(response.context["available_count"], 2)

    def test_invalid_availability_keeps_selected_resource_and_errors(self):
        response = self.availability(start="12:00", end="09:00")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.context["current_resource"].pk, self.instructor.pk)
        self.assertContains(response, 'id="staff-period"', status_code=400)
        self.assertTrue(response.context["availability_form"].errors)
