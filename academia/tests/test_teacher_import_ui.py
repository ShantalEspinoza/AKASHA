"""Contratos de presentación del flujo docente, sin modificar la lógica de negocio."""
from pathlib import Path

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase


class TeacherImportUiTests(SimpleTestCase):
    @staticmethod
    def source(path):
        return (Path(settings.BASE_DIR) / path).read_text(encoding="utf-8")

    def test_import_template_compiles_and_preserves_submission(self):
        self.assertIsNotNone(get_template("academia/upload.html"))
        html = self.source("templates/academia/upload.html")
        for item in ('method="post"', 'enctype="multipart/form-data"',
                     "{% csrf_token %}", "{{ form.document }}",
                     "{{ form.fallback_code }}", "{{ form.fallback_title }}"):
            with self.subTest(item=item):
                self.assertIn(item, html)

    def test_optional_fields_reveal_on_errors_and_have_labels(self):
        html = self.source("templates/academia/upload.html")
        self.assertIn("form.fallback_code.errors or form.fallback_title.errors", html)
        self.assertIn("form.fallback_code.id_for_label", html)
        self.assertIn("form.fallback_title.id_for_label", html)
        self.assertIn("teacher-import-optional", html)

    def test_role_navigation_uses_svg_and_marks_current_page(self):
        html = self.source("templates/base.html")
        self.assertIn("teacher-nav-icon", html)
        self.assertIn("{% url 'upload' %}", html)
        self.assertIn('aria-current="page"', html)
        self.assertIn('focusable="false"', html)

    def test_file_feedback_is_progressive_and_accessible(self):
        html = self.source("templates/academia/upload.html")
        js = self.source("static/js/teacher_upload.js")
        css = self.source("static/css/akasha_refinement.css")
        self.assertIn('aria-live="polite"', html)
        self.assertIn("teacher_upload.js", html)
        self.assertIn("input.files", js)
        self.assertIn(".teacher-import", css)
        self.assertIn("@media (max-width: 790px)", css)
