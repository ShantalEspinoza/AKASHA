# Trazabilidad funcional — AKASHA 0.6

**Referencia de código:** `main`, commit `0efffce` (16-12-2026). La matriz vincula necesidades con comportamientos existentes; no representa una aprobación formal de usuarios externos.

| Requisito / necesidad | Historia de usuario | Criterio de aceptación verificable | Prueba automatizada | Estado observado | Evidencia |
|---|---|---|---|---|---|
| RF-01 · Reutilizar programas sin recapturar todo | HU-01 · Como docente quiero importar DOCX etiquetado para iniciar un borrador editable. | DOCX válido genera versión y abre editor con campos extraídos. | `academia.tests.test_workflow.WorkflowTests.test_upload_creates_draft_and_redirects_to_review` | Aprobado (suite 146/146) | Código `academia/parser.py`, `services.py`; PR #2. |
| RF-02 · Evitar entregas documentales incompletas | HU-02 · Como docente quiero saber qué campos faltan antes de presentar. | La presentación con bibliografía ausente falla y conserva `draft`; al completarla puede presentar. | `academia.tests.test_workflow.WorkflowTests.test_invalid_submission_preserves_draft` | Aprobado y observado manualmente con PRO101/V4 | Capturas de aceptación local 16-12-2026 (fuera del repositorio). |
| RF-03 · Preservar historial y separación de funciones | HU-03 · Como Coordinación quiero registrar una decisión sobre la versión presentada sin editar un borrador docente. | Revisión produce evento y estado; borradores ajenos al rol permanecen invisibles. | `academia.tests.test_workflow.WorkflowTests.test_review_records_audit_and_status`; `test_coordinator_does_not_see_draft_course_or_versions` | Aprobado; V4 pasó a «Revisado conforme» | Historial de V4 `coordinacion_demo`, 16-12-2026 01:26. |
| RF-04 · Analizar oferta sin alterar datos fuente | HU-04 · Como Coordinación quiero cargar oferta agregada y comparar escenarios para fundamentar una decisión. | CSV válido crea fotografía; escenario registra la selección; decisión y reportes se recuperan sin modificar la carga. | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_end_to_end_upload_scenario_decision_feedback_and_exports` | Aprobado | `oferta/csv_import.py`, `views.py`, `workflow_views.py`. |
| RF-05 · Rechazar entradas inconsistentes | HU-05 · Como Coordinación quiero detectar CSV incorrectos antes de importar. | Si la matrícula de un grupo excede capacidad, no se crean ni carga ni grupos. | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_bad_csv_is_rejected_atomically` | Aprobado (prueba focalizada) | Ejecución local de cuatro pruebas del 16-12-2026. |
| RF-06 · Proteger la segregación institucional | HU-06 · Como usuario autorizado quiero ver solo datos de mi institución y rol. | Recursos de otra institución no permiten lectura ni decisión. | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_cross_institution_cannot_read_or_decide` | Aprobado (prueba focalizada) | `academia/permissions.py`, selectores y vistas de oferta. |

## Cambios de alcance documentables

1. **Del ciclo documental al análisis de oferta agregada.** El MVP inicial atendía importación, versiones y revisión; la funcionalidad de oferta se desarrolló por incrementos posteriores. Ambos módulos comparten la institución y la autenticación, sin convertir indicadores en actos automáticos.
2. **Del análisis básico a decisiones justificadas.** Se añadieron referencias de evidencia, planificación preliminar de aulas/docentes y controles de viabilidad; se mantiene la revisión humana.
3. **De pantallas completas a lectura progresiva.** Los refinamientos de experiencia 0.5.4–0.6 mejoraron navegación y claridad, sin cambiar el contrato de base de datos.
4. **De suite de tests a cobertura exigible.** En 0.6 se añadió `.coveragerc` y medición en CI. Resultado local registrado: 84,3 %.

## Responsabilidades y alcance de la evidencia

Los commits del repositorio sirven para demostrar cambios publicados, **pero no atribuyen automáticamente la autoría individual de cada línea ni la ejecución personal de una prueba**. Las fichas de Shantal Espinoza y André Zubieta deben basarse en verificaciones que cada uno pueda explicar y respaldar. La aceptación manual descrita corresponde al entorno sintético; la validación con docentes reales se documentará tras recibir las respuestas observadas.

[Arquitectura](ARQUITECTURA.md) · [Pruebas](PRUEBAS.md) · [Riesgos](SEGURIDAD_Y_RIESGOS.md)
