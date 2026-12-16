"""Contratos mínimos de accesibilidad y carga del sistema visual.

Estas pruebas no sustituyen una prueba visual en navegador ni una auditoría WCAG.
"""
from pathlib import Path

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase


class VisualSystemTests(SimpleTestCase):
    @staticmethod
    def source(relative):
        return (Path(settings.BASE_DIR) / relative).read_text(encoding="utf-8")

    def test_base_keeps_skip_link_role_navigation_and_focus_css(self):
        html = self.source("templates/base.html")
        self.assertIn('class="skip-link"', html)
        self.assertIn('aria-current="page"', html)
        self.assertIn("css/akasha_refinement.css", html)
        self.assertIn("{% block extra_css %}{% endblock %}", html)

    def test_login_keeps_csrf_and_password_visibility(self):
        html = self.source("templates/registration/login.html")
        self.assertIn("{% csrf_token %}", html)
        self.assertIn('id="toggle-password"', html)
        self.assertIn("css/akasha_refinement.css", html)

    def test_stylesheet_has_accessibility_and_mobile_support(self):
        css = self.source("static/css/akasha_refinement.css")
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("max-width: 480px", css)
        self.assertIn("offer-metrics", css)

    def test_existing_offer_templates_compile(self):
        for template in ("oferta/index.html", "oferta/detail.html", "oferta/evaluation.html"):
            with self.subTest(template=template):
                self.assertIsNotNone(get_template(template))
