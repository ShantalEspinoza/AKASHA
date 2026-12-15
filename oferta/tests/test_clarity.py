from pathlib import Path

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase


class OfferClarityTests(SimpleTestCase):
    """Regresiones del incremento de claridad: solo vista y contenido."""

    @staticmethod
    def source(filename):
        return (Path(settings.BASE_DIR) / "templates" / "oferta" / filename).read_text(encoding="utf-8")

    def test_templates_compile(self):
        for filename in ("index.html", "detail.html", "scenario.html", "evaluation.html", "workflow.html"):
            with self.subTest(template=filename):
                self.assertIsNotNone(get_template("oferta/" + filename))

    def test_index_preserves_real_import_and_history(self):
        html = self.source("index.html")
        self.assertIn('name="intent" value="upload"', html)
        self.assertIn("oferta_plantilla_vacia.csv", html)
        self.assertIn("{% url 'offer_detail' snapshot.pk %}", html)
        self.assertNotIn("oferta_piloto_corte_a.csv", html)

    def test_detail_shows_interpretation_without_hiding_actions(self):
        html = self.source("detail.html")
        self.assertIn("¿Cómo interpretar ocupación, capacidad y costo?", html)
        self.assertIn("Explorar escenarios", html)
        self.assertIn("{% url 'offer_evaluation' snapshot.pk a.pk %}", html)

    def test_scenario_keeps_preview_and_save_explicit(self):
        html = self.source("scenario.html")
        self.assertIn('value="preview"', html)
        self.assertIn('value="save"', html)
        self.assertIn("¿Qué todavía no demuestra esta alternativa?", html)
        self.assertIn("form.retained_groups", html)

    def test_evaluation_keeps_evidence_and_decision_posts(self):
        html = self.source("evaluation.html")
        self.assertIn('aria-label="Lectura rápida de la evaluación"', html)
        self.assertIn("{% url 'offer_add_evidence' snapshot.pk assessment.pk %}", html)
        self.assertIn("{% url 'offer_decide' snapshot.pk assessment.pk %}", html)
        self.assertIn("Historial inmutable", html)

    def test_workflow_keeps_scenarios_and_exports(self):
        html = self.source("workflow.html")
        self.assertIn("{% url 'offer_evaluation' snapshot.pk a.pk %}", html)
        self.assertIn("{% url 'offer_decision_report' snapshot.pk %}", html)
        self.assertIn("¿Cómo se aplican los criterios?", html)
