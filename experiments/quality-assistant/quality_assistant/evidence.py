"""Only Django's real test process can produce passing test receipts."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .paths import ALLOWED_TESTS, EVIDENCE_REGISTRY, PROJECT_ROOT, RUN_DIR


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def project_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT,
            stderr=subprocess.DEVNULL, timeout=5, text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None


def run_django_test(test_id: str) -> dict:
    """Execute an exact allowlisted Django test; never accept commands or paths from agents."""
    if test_id not in ALLOWED_TESTS:
        raise ValueError("Identificador de prueba no permitido")
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    try:
        execution = subprocess.run(
            [sys.executable, "manage.py", "test", ALLOWED_TESTS[test_id], "--noinput", "-v", "1"],
            cwd=PROJECT_ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90, check=False,
        )
        raw = (execution.stdout + "\n" + execution.stderr)[-10_000:]
        successful = execution.returncode == 0 and "OK" in raw and "Ran 1 test" in raw
        error = None if successful else "La prueba Django no terminó correctamente; revisar salida local."
        exit_code = execution.returncode
    except (subprocess.TimeoutExpired, OSError) as exc:
        raw = f"Error al ejecutar la prueba: {type(exc).__name__}"
        successful, exit_code, error = False, None, raw

    result = {
        "test_id": test_id,
        "django_test": ALLOWED_TESTS[test_id],
        "status": "passed" if successful else "failed",
        "recorded_at": _now(),
        "commit": project_commit(),
        "duration_seconds": round(time.monotonic() - started, 3),
        "exit_code": exit_code,
        "output_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "message": error or "Django ejecutó la prueba y devolvió OK.",
    }
    if EVIDENCE_REGISTRY.exists():
        old = json.loads(EVIDENCE_REGISTRY.read_text(encoding="utf-8"))
        results = old.get("results", {})
    else:
        results = {}
    results[test_id] = result
    staged = EVIDENCE_REGISTRY.with_suffix(".tmp")
    staged.write_text(json.dumps({"generated_at": _now(), "results": results},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    staged.replace(EVIDENCE_REGISTRY)
    # Full output stays local and excluded by .gitignore; do not paste logs containing secrets.
    (RUN_DIR / f"{test_id}.log").write_text(raw, encoding="utf-8")
    return result


def lookup_test_result(test_id: str, registry: Path = EVIDENCE_REGISTRY) -> dict:
    if test_id not in ALLOWED_TESTS:
        return {"status": "invalid_id", "test_id": test_id,
                "allowed_ids": list(ALLOWED_TESTS)}
    if not registry.is_file():
        return {"status": "no_evidence", "test_id": test_id,
                "message": "Aún no se registró una ejecución real de Django."}
    if registry.stat().st_size > 100_000:
        return {"status": "invalid_registry", "test_id": test_id}
    try:
        payload = json.loads(registry.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError, OSError):
        return {"status": "invalid_registry", "test_id": test_id}
    result = payload.get("results", {}).get(test_id)
    if not isinstance(result, dict):
        return {"status": "no_evidence", "test_id": test_id}
    if result.get("django_test") != ALLOWED_TESTS[test_id] or result.get("status") not in {"passed", "failed"}:
        return {"status": "invalid_registry", "test_id": test_id}
    return {key: result.get(key) for key in (
        "test_id", "django_test", "status", "recorded_at", "commit", "exit_code",
        "output_sha256", "message",
    )}
