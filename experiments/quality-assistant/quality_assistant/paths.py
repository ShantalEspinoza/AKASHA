"""Paths are anchored to the checked-out project, never accepted from the model."""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
EXPERIMENT_DIR = PACKAGE_DIR.parent
PROJECT_ROOT = EXPERIMENT_DIR.parent.parent
RUN_DIR = EXPERIMENT_DIR / "evidencias" / "_runs"
EVIDENCE_REGISTRY = RUN_DIR / "test_results.json"

# Explicit allowlist: the assistant cannot index arbitrary institutional files.
ALLOWED_SOURCES = (
    "docs/ARQUITECTURA.md",
    "docs/PRUEBAS.md",
    "academia/tests/test_workflow.py",
)

# Named, reproducible Django tests. No shell commands are accepted from an LLM.
ALLOWED_TESTS = {
    "CA03_DRAFT_HIDDEN": (
        "academia.tests.test_workflow.WorkflowTests."
        "test_coordinator_does_not_see_draft_course_or_versions"
    ),
    "CA03_SUBMITTED_VISIBLE": (
        "academia.tests.test_workflow.WorkflowTests."
        "test_coordinator_sees_submitted_version_not_newer_draft"
    ),
    "CA03_CANNOT_EDIT": (
        "academia.tests.test_workflow.WorkflowTests."
        "test_coordinator_cannot_edit_teacher_version"
    ),
}
