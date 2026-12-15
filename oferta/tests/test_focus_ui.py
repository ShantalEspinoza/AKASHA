"""Regresión de estructura UX 0.5.5. No altera datos ni persiste registros."""
from pathlib import Path

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase


class FocusUi055Tests(SimpleTestCase):
    @staticmethod
    def source(template):
        return (Path(settings.BASE_DIR) / "templates" / "oferta" / template).read_text(encoding="utf-8")

    def test_templates_compile(self):
        for name in ("index.html", "detail.html", "scenario.html", "evaluation.html", "workflow.html"):
            with self.subTest(template=name):
                self.assertIsNotNone(get_template("oferta/" + name))

    def test_index_keeps_import_and_history(self):
        html = self.source("index.html")
        self.assertIn("offer-ui-055", html)
        self.assertIn('name="intent" value="upload"', html)
        self.assertIn("{% url 'offer_detail' snapshot.pk %}", html)
        self.assertIn("oferta_plantilla_vacia.csv", html)

    def test_detail_preserves_indicators_and_scenario_navigation(self):
        html = self.source("detail.html")
        for token in ("{{ occupation }}", "{{ students }}", "{{ total_cost", "{{ row.url }}", "{{ finding.context }}"):
            self.assertIn(token, html)
        self.assertIn("¿Por qué aparece?", html)
        self.assertIn("{% url 'offer_feedback' snapshot.pk %}", html)

    def test_scenario_keeps_preview_save_and_constraints(self):
        html = self.source("scenario.html")
        for token in ('value="preview"', 'value="save"', "form.retained_groups", "form.schedule_review", "form.contract_review", "form.academic_review", "form.infrastructure_review"):
            self.assertIn(token, html)

    def test_evaluation_has_three_landmarks_and_both_post_actions(self):
        html = self.source("evaluation.html")
        for token in ('id="oferta-condiciones"', 'id="oferta-evidencias"', 'id="oferta-decision"', "{% url 'offer_decide' snapshot.pk assessment.pk %}", "{% url 'offer_add_evidence' snapshot.pk assessment.pk %}", "{% url 'offer_verify_evidence' snapshot.pk assessment.pk item.pk %}"):
            self.assertIn(token, html)
        self.assertIn("report.blockers", html)
        self.assertIn("room_report.issues", html)
        self.assertIn("staff_report.issues", html)
        self.assertIn("Historial de decisiones", html)

    def test_workflow_keeps_decisions_export_and_links(self):
        html = self.source("workflow.html")
        self.assertIn("{% url 'offer_evaluation' snapshot.pk a.pk %}", html)
        self.assertIn("{% url 'offer_decision_report' snapshot.pk %}", html)
        self.assertIn("{{ a.latest_decision.get_result_display }}", html)

    def test_scope_does_not_modify_documentary_dashboard(self):
        css = (Path(settings.BASE_DIR) / "static" / "css" / "oferta.css").read_text(encoding="utf-8")
        self.assertIn(".offer-ui-055", css)
        self.assertIn("prefers-reduced-motion", css)
