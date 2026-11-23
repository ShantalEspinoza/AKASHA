import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from docx import Document

from academia.models import Course, CourseVersion, Institution, InstitutionPolicy, Membership, ReviewEvent
from academia.parser import ParsedCourse
from academia.services import import_course, reuse_version, save_draft, submit_version


class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.university = Institution.objects.create(name="Institución ficticia", slug="ficticia")
        cls.other = Institution.objects.create(name="Otra institución", slug="otra")
        cls.policy = InstitutionPolicy.objects.create(
            institution=cls.university,
            required_fields=["general_objective", "units", "bibliography"],
        )
        InstitutionPolicy.objects.create(
            institution=cls.other, required_fields=["general_objective"]
        )
        user_model = get_user_model()
        cls.teacher = user_model.objects.create_user("docente", password="demonstration-password-1")
        cls.coordinator = user_model.objects.create_user("coordinacion", password="demonstration-password-2")
        cls.other_teacher = user_model.objects.create_user("externo", password="demonstration-password-3")
        cls.membership = Membership.objects.create(
            user=cls.teacher, institution=cls.university, role=Membership.Role.TEACHER
        )
        Membership.objects.create(
            user=cls.coordinator, institution=cls.university, role=Membership.Role.COORDINATOR
        )
        Membership.objects.create(
            user=cls.other_teacher, institution=cls.other, role=Membership.Role.TEACHER
        )

    def make_version(self, *, bibliography="Referencia ficticia"):
        return import_course(
            membership=self.membership, user=self.teacher,
            parsed=ParsedCourse(
                code="PRO101", title="Programación I", general_objective="Programar",
                units=["Variables"], bibliography=bibliography, recognized_sections=5,
            ),
            fallback_code="", fallback_title="",
        )

    def test_creation_and_independent_reuse(self):
        original = self.make_version()
        copy = reuse_version(version=original, user=self.teacher)
        self.assertEqual(copy.number, 2)
        self.assertEqual(copy.based_on_id, original.pk)
        save_draft(version=copy, user=self.teacher, data={
            "general_objective": "Analizar", "units": ["Variables", "Ciclos"],
            "bibliography": "Otra referencia",
        })
        original.refresh_from_db()
        self.assertEqual(original.data["units"], ["Variables"])

    def test_submission_requires_fields_and_locks_version(self):
        version = self.make_version(bibliography="")
        issues = submit_version(version=version, user=self.teacher)
        self.assertEqual([issue.field for issue in issues], ["bibliography"])
        version.refresh_from_db()
        self.assertEqual(version.status, CourseVersion.Status.DRAFT)
        data = dict(version.data, bibliography="Nueva referencia")
        save_draft(version=version, data=data, user=self.teacher)
        self.assertEqual(submit_version(version=version, user=self.teacher), [])
        version.refresh_from_db()
        self.assertEqual(version.status, CourseVersion.Status.SUBMITTED)
        self.assertEqual(version.policy_requirements, self.policy.required_fields)
        self.assertIsNotNone(version.submitted_at)

    def test_teacher_cannot_open_another_institution(self):
        course = Course.objects.create(
            institution=self.other, code="EXT101", title="Curso ajeno", owner=self.other_teacher
        )
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("course_detail", args=[course.pk]))
        self.assertEqual(response.status_code, 404)

    def test_edit_form_prefills_imported_academic_data(self):
        version = self.make_version()
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("edit_version", args=[version.pk]))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form["general_objective"].value(), "Programar")
        self.assertEqual(form["units_text"].value(), "Variables")
        self.assertEqual(form["bibliography"].value(), "Referencia ficticia")


    def test_coordinator_cannot_edit_teacher_version(self):
        version = self.make_version()
        self.client.force_login(self.coordinator)

        draft_response = self.client.get(
            reverse("edit_version", args=[version.pk])
        )
        self.assertEqual(draft_response.status_code, 404)

        submit_version(version=version, user=self.teacher)

        submitted_response = self.client.get(
            reverse("edit_version", args=[version.pk])
        )
        self.assertEqual(submitted_response.status_code, 403)


    def test_invalid_submission_preserves_draft(self):
        version = self.make_version(bibliography="")
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("submit_version", args=[version.pk]))
        self.assertEqual(response.status_code, 302)
        version.refresh_from_db()
        self.assertEqual(version.status, CourseVersion.Status.DRAFT)

    def test_review_records_audit_and_status(self):
        version = self.make_version()
        submit_version(version=version, user=self.teacher)
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("review_version", args=[version.pk]), {
            "decision": "observed", "note": "Revisar referencias",
        })
        self.assertEqual(response.status_code, 302)
        version.refresh_from_db()
        self.assertEqual(version.status, CourseVersion.Status.OBSERVED)
        event = ReviewEvent.objects.get(version=version)
        self.assertEqual(event.note, "Revisar referencias")

    def test_export_uses_document_in_memory(self):
        version = self.make_version()
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("export_version", args=[version.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("wordprocessingml.document", response["Content-Type"])
        doc = Document(io.BytesIO(response.content))
        text = " ".join(p.text for p in doc.paragraphs)
        self.assertIn("PROGRAMA DE ASIGNATURA", text)
        self.assertIn("Programar", text)

    def test_upload_creates_draft_and_redirects_to_review(self):
        doc = Document()
        for line in (
            "Código: PRO102", "Asignatura: Matemática Discreta",
            "Objetivo general: Razonar", "Unidad 1: Lógica", "Bibliografía: Ejemplo",
        ):
            doc.add_paragraph(line)
        buffer = io.BytesIO()
        doc.save(buffer)
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("upload"), {
            "document": SimpleUploadedFile(
                "programa.docx", buffer.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ),
            "fallback_code": "", "fallback_title": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(code="PRO102").exists())

    def test_logged_out_user_is_redirected(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_new_version_remains_editable_after_observation(self):
        version = self.make_version()
        submit_version(version=version, user=self.teacher)
        self.client.force_login(self.coordinator)
        self.client.post(reverse("review_version", args=[version.pk]), {
            "decision": "observed", "note": "Falta precisión",
        })
        next_version = reuse_version(version=version, user=self.teacher)
        self.assertEqual(next_version.status, CourseVersion.Status.DRAFT)
        self.assertEqual(next_version.based_on_id, version.pk)

    def test_coordinator_does_not_see_draft_course_or_versions(self):
        draft = self.make_version()
        self.client.force_login(self.coordinator)
        self.assertEqual(self.client.get(reverse("course_detail", args=[draft.course_id])).status_code, 404)
        for url_name in ("version_detail", "export_version", "review_version"):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name, args=[draft.pk]))
                self.assertEqual(response.status_code, 404)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rows"]), 0)

    def test_coordinator_sees_submitted_version_not_newer_draft(self):
        submitted = self.make_version()
        submit_version(version=submitted, user=self.teacher)
        draft = reuse_version(version=submitted, user=self.teacher)
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rows"]), 1)
        self.assertEqual(response.context["rows"][0]["latest"].pk, submitted.pk)
        history = self.client.get(reverse("course_detail", args=[submitted.course_id]))
        self.assertEqual(history.status_code, 200)
        self.assertEqual([version.pk for version in history.context["versions"]], [submitted.pk])
        self.assertEqual(self.client.get(reverse("version_detail", args=[submitted.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("export_version", args=[submitted.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("version_detail", args=[draft.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("export_version", args=[draft.pk])).status_code, 404)
