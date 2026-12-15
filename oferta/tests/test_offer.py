from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from academia.models import Course, Institution, Membership
from oferta.csv_import import InvalidOfferCSV, parse_offer_csv
from oferta.logic import compare_groups
from oferta.models import ComentarioPiloto, EvaluacionEscenario, GrupoOferta, OfertaCarga
from oferta.services import create_snapshot


HEADER = "periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs\n"
ROWS = (
    "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,B,11,18,2400.00\n"
    "2027-1,Sistemas,PRO101,Programación I,C,9,18,2400.00\n"
)
VALID = (HEADER + ROWS).encode("utf-8")


class ParserTests(TestCase):
    def test_accepts_utf8_and_explicit_decimal(self):
        period, entries, digest = parse_offer_csv(VALID)
        self.assertEqual(period, "2027-1")
        self.assertEqual(entries[0].cost, Decimal("2400.00"))
        self.assertEqual(len(entries), 3)
        self.assertEqual(len(digest), 64)

    def test_detects_duplicate_case_insensitive(self):
        bad = (HEADER + ROWS + "2027-1,sistemas,pro101,Programación I,a,10,18,2400\n").encode()
        with self.assertRaisesRegex(InvalidOfferCSV, "repetido"):
            parse_offer_csv(bad)

    def test_rejects_oversubscription(self):
        with self.assertRaisesRegex(InvalidOfferCSV, "capacidad"):
            parse_offer_csv((HEADER + "2027-1,Sistemas,PRO101,Programación I,A,20,18,2400\n").encode())

    def test_rejects_negative_and_non_finite_cost(self):
        for value in ("-5", "NaN", "Infinity", "1.123"):
            with self.subTest(value=value), self.assertRaises(InvalidOfferCSV):
                parse_offer_csv((HEADER + f"2027-1,Sistemas,PRO101,Programación I,A,10,18,{value}\n").encode())

    def test_rejects_mixed_period(self):
        with self.assertRaisesRegex(InvalidOfferCSV, "mismo periodo"):
            parse_offer_csv((HEADER + ROWS + "2028-1,Sistemas,BAS201,Bases de Datos,A,10,18,2000\n").encode("utf-8"))

    def test_rejects_extra_column(self):
        with self.assertRaises(InvalidOfferCSV):
            parse_offer_csv((HEADER + "2027-1,Sistemas,PRO101,Programación I,A,10,18,2400,IGNORAR\n").encode())

    def test_rejects_oversized_csv(self):
        with self.assertRaises(InvalidOfferCSV):
            parse_offer_csv(b"x" * (256 * 1024 + 1))


class OfferFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.institution = Institution.objects.create(name="Institución piloto", slug="piloto")
        cls.other = Institution.objects.create(name="Institución externa", slug="externa")
        users = get_user_model()
        cls.coordinator = users.objects.create_user(username="coordinadora", password="password-test")
        cls.teacher = users.objects.create_user(username="docente", password="password-test")
        cls.outside = users.objects.create_user(username="ajena", password="password-test")
        Membership.objects.create(user=cls.coordinator, institution=cls.institution, role=Membership.Role.COORDINATOR)
        Membership.objects.create(user=cls.teacher, institution=cls.institution, role=Membership.Role.TEACHER)
        Membership.objects.create(user=cls.outside, institution=cls.other, role=Membership.Role.COORDINATOR)
        cls.course = Course.objects.create(institution=cls.institution, code="PRO101", title="Programación I", owner=cls.teacher)

    def _upload(self, contents=VALID, filename="oferta_demo.csv"):
        return self.client.post(reverse("offer_index"), {"document": SimpleUploadedFile(filename, contents, content_type="text/csv")})

    def _snapshot(self):
        return create_snapshot(
            membership=Membership.objects.get(user=self.coordinator),
            user=self.coordinator, file_contents=VALID, filename="oferta_demo.csv",
        )

    def test_upload_and_course_relation_in_same_institution(self):
        self.client.force_login(self.coordinator)
        response = self._upload()
        self.assertEqual(response.status_code, 302)
        snap = OfertaCarga.objects.get()
        self.assertEqual(snap.period, "2027-1")
        self.assertEqual(snap.groups.count(), 3)
        self.assertEqual(snap.groups.filter(source_course=self.course).count(), 3)
        self.assertEqual(snap.created_by, self.coordinator)

    def test_all_rows_validated_before_any_write(self):
        self.client.force_login(self.coordinator)
        self._upload(VALID.replace(b",9,18,2400.00", b",29,18,2400.00"))
        self.assertFalse(OfertaCarga.objects.exists())
        self.assertFalse(GrupoOferta.objects.exists())

    def test_teacher_cannot_access_module(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("offer_index")).status_code, 403)
        self.assertEqual(self._upload().status_code, 403)

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse("offer_index")).status_code, 302)

    def test_other_institution_cannot_read_snapshot_or_analyze(self):
        snap = self._snapshot()
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(reverse("offer_detail", args=[snap.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101").status_code, 404)

    def test_dashboard_displays_real_aggregates(self):
        snap = self._snapshot()
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("offer_detail", args=[snap.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "55.6")
        self.assertContains(response, "30")
        self.assertContains(response, "7200")

    def test_manual_scenario_recomputes_cost_and_capacity(self):
        snap = self._snapshot()
        groups = list(snap.groups.order_by("section"))
        c = compare_groups(groups, [groups[0].pk, groups[1].pk])
        self.assertEqual(c.enrollment, 30)
        self.assertEqual(c.proposed_capacity, 36)
        self.assertEqual(c.nominal_difference, Decimal("2400.00"))
        self.assertTrue(c.capacity_compatible)

    def test_scenario_record_keeps_original_snapshot_unchanged(self):
        snap = self._snapshot()
        groups = list(snap.groups.order_by("section"))
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
            {"intent": "save", "retained_groups": [str(groups[0].pk), str(groups[1].pk)],
             "explanation": "Verificar horarios y obligaciones docentes antes de decidir."},
        )
        self.assertEqual(response.status_code, 302)
        assessment = EvaluacionEscenario.objects.get()
        self.assertTrue(assessment.capacity_compatible)
        self.assertEqual(assessment.proposed_cost_bs, Decimal("4800.00"))
        self.assertEqual(snap.groups.count(), 3)

    def test_preview_does_not_store_any_assessment(self):
        snap = self._snapshot()
        groups = list(snap.groups.order_by("section"))
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
            {"intent": "preview", "retained_groups": [str(groups[0].pk), str(groups[1].pk)]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ALTERNATIVA EXPLORADA")
        self.assertContains(response, "2400")
        self.assertFalse(EvaluacionEscenario.objects.exists())

    def test_save_requires_documented_human_constraint(self):
        snap = self._snapshot()
        ids = [str(g.pk) for g in snap.groups.all()]
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
            {"intent": "save", "retained_groups": ids, "explanation": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "documenta una restricción")
        self.assertFalse(EvaluacionEscenario.objects.exists())

    def test_capacity_insufficient_is_recorded_as_infeasible_not_recommended(self):
        snap = self._snapshot()
        groups = list(snap.groups.order_by("section"))
        self.client.force_login(self.coordinator)
        self.client.post(reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
                         {"intent": "save", "retained_groups": [str(groups[0].pk)],
                          "explanation": "Capacidad insuficiente, revisar demanda y horarios."})
        assessment = EvaluacionEscenario.objects.get()
        self.assertFalse(assessment.capacity_compatible)

    def test_does_not_accept_group_from_other_snapshot(self):
        snap = self._snapshot()
        snap_other = self._snapshot()
        outside = snap_other.groups.first()
        self.client.force_login(self.coordinator)
        self.client.post(reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
                         {"intent": "save", "retained_groups": [str(outside.pk)],
                          "explanation": "Intento ajeno que no debe quedar registrado."})
        self.assertFalse(EvaluacionEscenario.objects.exists())

    def test_feedback_recorded_only_for_own_institution(self):
        snap = self._snapshot()
        self.client.force_login(self.coordinator)
        r = self.client.post(reverse("offer_feedback", args=[snap.pk]),
                             {"helpfulness": 4, "observation": "Requiere restricciones horarias."})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(ComentarioPiloto.objects.get().helpfulness, 4)
        self.client.force_login(self.outside)
        self.assertEqual(self.client.post(reverse("offer_feedback", args=[snap.pk]), {"helpfulness": 1}).status_code, 404)

    def test_feedback_invalid_rating_does_not_save(self):
        snap = self._snapshot()
        self.client.force_login(self.coordinator)
        self.client.post(reverse("offer_feedback", args=[snap.pk]), {"helpfulness": 9})
        self.assertFalse(ComentarioPiloto.objects.exists())


    # Verificaciones 0.2.1 sobre la misma base de casos de uso.

    def test_old_demo_shortcut_is_rejected_without_side_effects(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("offer_index"), {"intent": "demo"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(OfertaCarga.objects.exists())

    def test_home_explains_manual_csv_upload_without_pilot_downloads(self):
        # AKASHA 0.3.0: solo la plantilla vacía debe estar disponible en la interfaz.
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("offer_index"))
        self.assertContains(response, "Descargar plantilla CSV vacía")
        self.assertContains(response, "oferta_plantilla_vacia.csv")
        self.assertNotContains(response, "oferta_piloto_corte_a.csv")
        self.assertNotContains(response, "oferta_piloto_corte_b.csv")
        self.assertNotContains(response, 'value="demo"')

    def test_offer_navigation_is_local_to_offer_and_does_not_replace_document_dashboard(self):
        self.client.force_login(self.coordinator)
        offer_page = self.client.get(reverse("offer_index"))
        self.assertContains(offer_page, "Inteligencia de oferta")
        self.assertContains(offer_page, 'aria-label="Secciones de Inteligencia de oferta"')
        self.assertContains(offer_page, 'href="' + reverse("offer_staff") + '"')
        self.assertContains(offer_page, 'href="' + reverse("offer_rooms") + '"')
        home = self.client.get(reverse("home"))
        self.assertContains(home, "Visión documental")
        self.assertNotContains(home, 'aria-label="Secciones de Inteligencia de oferta"')

    def test_dashboard_displays_explainable_finding(self):
        snap = self._snapshot()
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("offer_detail", args=[snap.pk]))
        self.assertContains(response, "Capacidad que merece revisión")
        self.assertContains(response, "ocupación agregada 55.6")
        self.assertContains(response, "filtro exploratorio")

    def test_constraints_are_recorded_as_declared_only(self):
        snap = self._snapshot()
        groups = list(snap.groups.order_by("section"))
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("offer_scenario", args=[snap.pk]) + "?career=Sistemas&code=PRO101",
            {"intent": "save", "retained_groups": [str(groups[0].pk), str(groups[1].pk)],
             "explanation": "Existen horarios incompatibles por revisar.",
             "schedule_review": "conflict", "contract_review": "pending", "academic_review": "reviewed"},
        )
        self.assertEqual(response.status_code, 302)
        recorded = EvaluacionEscenario.objects.get()
        self.assertEqual(recorded.constraint_checks["horarios"], "conflict")
        self.assertEqual(recorded.constraint_checks["continuidad"], "reviewed")
        self.assertEqual(snap.groups.count(), 3)
        detail = self.client.get(reverse("offer_detail", args=[snap.pk]))
        self.assertContains(detail, "Restricción identificada")

    def test_login_preserves_django_auth_and_offers_accessible_toggle(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'type="button"')
        self.assertContains(response, 'aria-controls="id_password"')
        self.assertContains(response, 'aria-label="Mostrar contraseña"')
        self.assertContains(response, 'name="password"')


class FindingRulesTests(TestCase):
    def test_empty_enrollment_not_reported_as_savings(self):
        from oferta.findings import evaluate_subject_rows
        findings = evaluate_subject_rows([{
            "name": "Cálculo", "code": "MAT", "groups": 2, "students": 0,
            "capacity": 24, "occupation": 0, "url": "/oferta/simular/",
        }])
        self.assertEqual(findings[0].kind, "needs_data")
        self.assertNotIn("ahorro", findings[0].summary.lower())

    def test_thresholds_do_not_misrepresent_single_small_group(self):
        from oferta.findings import evaluate_subject_rows
        values = [{"name": "Seminario", "code": "S01", "groups": 1,
                   "students": 2, "capacity": 12, "occupation": 16.7, "url": "/demo/"}]
        self.assertEqual(evaluate_subject_rows(values), [])


class OfferHistoricalComparisonTests(TestCase):
    """Pruebas de la extensión 0.2.2; usan exclusivamente registros ficticios."""

    @classmethod
    def setUpTestData(cls):
        cls.institution = Institution.objects.create(name="Institución piloto", slug="piloto")
        cls.other = Institution.objects.create(name="Institución externa", slug="externa")
        users = get_user_model()
        cls.coordinator = users.objects.create_user(username="coordinadora", password="password-test")
        cls.outside = users.objects.create_user(username="ajena", password="password-test")
        Membership.objects.create(user=cls.coordinator, institution=cls.institution, role=Membership.Role.COORDINATOR)
        Membership.objects.create(user=cls.outside, institution=cls.other, role=Membership.Role.COORDINATOR)

    def _two_cuts(self):
        from pathlib import Path
        base = Path(__file__).resolve().parents[2] / "examples"
        m = Membership.objects.get(user=self.coordinator)
        first = create_snapshot(membership=m, user=self.coordinator,
                                file_contents=(base / "oferta_piloto_corte_a.csv").read_bytes(),
                                filename="oferta_piloto_corte_a.csv")
        second = create_snapshot(membership=m, user=self.coordinator,
                                 file_contents=(base / "oferta_piloto_corte_b.csv").read_bytes(),
                                 filename="oferta_piloto_corte_b.csv")
        return first, second

    def test_two_pilot_files_pass_validation_and_share_one_period(self):
        from pathlib import Path
        from oferta.csv_import import parse_offer_csv
        base = Path(__file__).resolve().parents[2] / "examples"
        a, rows_a, _ = parse_offer_csv((base / "oferta_piloto_corte_a.csv").read_bytes())
        b, rows_b, _ = parse_offer_csv((base / "oferta_piloto_corte_b.csv").read_bytes())
        self.assertEqual(a, b)
        self.assertEqual((len(rows_a), len(rows_b)), (6, 6))

    def test_comparison_marks_modified_added_removed_and_no_database_changes(self):
        from oferta.comparison import compare_snapshots
        first, second = self._two_cuts()
        differences = compare_snapshots(second, first)
        self.assertEqual({x.kind for x in differences}, {"modified", "removed", "added"})
        self.assertEqual(next(x for x in differences if x.key[1] == "pro101").enrollment_change, 6)
        self.assertEqual(OfertaCarga.objects.count(), 2)
        self.assertEqual(GrupoOferta.objects.count(), 12)
        self.assertFalse(EvaluacionEscenario.objects.exists())

    def test_comparison_is_read_only_and_presents_source_traceability(self):
        first, second = self._two_cuts()
        self.client.force_login(self.coordinator)
        url = reverse("offer_compare", args=[second.pk]) + f"?reference={first.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dos cortes")
        self.assertContains(response, "Una diferencia no es una decisión")
        self.assertContains(response, first.source_sha256[:14])
        self.assertEqual(OfertaCarga.objects.count(), 2)
        self.assertFalse(EvaluacionEscenario.objects.exists())

    def test_comparison_rejects_different_period_and_same_snapshot(self):
        first, second = self._two_cuts()
        self.client.force_login(self.coordinator)
        r = self.client.get(reverse("offer_compare", args=[second.pk]) + f"?reference={second.pk}")
        self.assertEqual(r.status_code, 404)
        r = self.client.get(reverse("offer_compare", args=[second.pk]) + "?reference=texto")
        self.assertEqual(r.status_code, 404)
        different = create_snapshot(
            membership=Membership.objects.get(user=self.coordinator), user=self.coordinator,
            file_contents=VALID.replace(b"2027-1", b"2028-1"), filename="otro.csv")
        self.assertEqual(self.client.get(
            reverse("offer_compare", args=[second.pk]) + f"?reference={different.pk}").status_code, 404)

    def test_compare_and_export_are_isolated_by_institution(self):
        first, second = self._two_cuts()
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(
            reverse("offer_compare", args=[second.pk]) + f"?reference={first.pk}").status_code, 404)
        self.assertEqual(self.client.get(reverse("offer_report", args=[second.pk])).status_code, 404)

    def test_export_summary_is_csv_with_real_aggregates_and_bom(self):
        first, second = self._two_cuts()
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("offer_report", args=[first.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
        content = response.content.decode("utf-8-sig")
        self.assertIn("PRO101", content)
        self.assertIn("30,54,55.6,7200.00", content)

    def test_export_blocks_csv_formula_injection(self):
        content = (HEADER + "2027-1,Sistemas,COD01,=SUM(1+1),A,10,18,2000.00\n").encode("utf-8")
        snap = create_snapshot(membership=Membership.objects.get(user=self.coordinator),
                               user=self.coordinator, file_contents=content, filename="formulas.csv")
        self.client.force_login(self.coordinator)
        text = self.client.get(reverse("offer_report", args=[snap.pk])).content.decode("utf-8-sig")
        self.assertIn("'=SUM(1+1)", text)
        self.assertNotIn(",=SUM(1+1),", text)

    def test_base_template_uses_svg_not_unicode_glyph(self):
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "offer-nav-icon")
        self.assertContains(response, 'aria-hidden="true"')
        self.assertNotContains(response, '<span class="nav-icon">◷</span>')
