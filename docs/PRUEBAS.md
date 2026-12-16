# Pruebas y calidad de AKASHA

**Línea base:** AKASHA 0.6, `main` en `0efffce` (16-12-2026). Este registro distingue ejecución local observada, pruebas codificadas y tareas pendientes.

## Resultado confirmado

| Evidencia | Resultado | Fuente |
|---|---|---|
| Suite completa local | **146/146 aprobadas** | Salida de `manage.py test` proporcionada el 16-12-2026 |
| Cobertura combinada de instrucciones y ramas | **84,3 %** | Coverage.py 7.18.0, reporte local `htmlcov/index.html` |
| Cobertura de instrucciones | 88,1 % | Informe de cobertura local |
| Cobertura de ramas | 69,4 % | Informe de cobertura local |
| Comprobación de Django | Sin incidencias | `manage.py check` |
| Migraciones | Sin cambios pendientes | `manage.py makemigrations --check --dry-run` |
| Cuatro verificaciones focalizadas | **4/4 aprobadas** (6,109 s) | `academia.tests.test_workflow` y `oferta.tests.test_mvp_journey` |
| CI en GitHub | PR #2 mostró comprobaciones exitosas | [Pull Request #2](https://github.com/ShantalEspinoza/AKASHA/pull/2) |

**Alcance de cobertura:** paquetes `academia` y `oferta`, incluyendo reglas, vistas, modelos y administración; se excluyen explícitamente migraciones, archivos de tests y `__init__.py` mediante `.coveragerc`. No se excluyeron módulos de negocio para inflar el porcentaje. El comando `academia/management/commands/seed_demo.py` figura con 0 %, y permanece declarado como límite. La cobertura no implica ausencia de defectos.

## Reproducción

Desde una instalación nueva con dependencias y migraciones completas, usar `requirements-dev.txt`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m coverage run --rcfile=.coveragerc manage.py test -v 1
.\.venv\Scripts\python.exe -m coverage report --rcfile=.coveragerc --fail-under=60
.\.venv\Scripts\python.exe -m coverage html --rcfile=.coveragerc
```

El umbral automático es 60 %. La configuración GitHub Actions se encuentra en `.github/workflows/ci.yml` y ejecuta comprobaciones y genera artefactos `coverage.xml` y `coverage.json`. Para acreditar una nueva entrega, asociar ejecución, fecha y commit al informe correspondiente; una ejecución anterior no verifica cambios futuros.

## Catálogo de pruebas representativas

| Categoría | Prueba existente | Comportamiento comprobado |
|---|---|---|
| Componente / reglas | `academia.tests.test_parser` → `test_extracts_fields_and_units` | Extracción determinista DOCX etiquetado. |
| Componente / fallo | `academia.tests.test_parser` → `test_rejects_invalid_zip` | Archivo DOCX inválido rechazado. |
| Componente / validación | `oferta.tests.test_offer` → `test_rejects_oversubscription` | Inscritos superiores a capacidad rechazados. |
| Integración | `academia.tests.test_workflow.WorkflowTests.test_upload_creates_draft_and_redirects_to_review` | Upload DOCX → registro → editor. |
| Integración | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_end_to_end_upload_scenario_decision_feedback_and_exports` | CSV → hipótesis → decisión → valoración interna → exportación. |
| Excepción / atomicidad | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_bad_csv_is_rejected_atomically` | Archivo inválido no crea carga ni grupos. |
| Autorización | `academia.tests.test_workflow.WorkflowTests.test_coordinator_does_not_see_draft_course_or_versions` | Borradores privados de docente no visibles para Coordinación. |
| Autorización | `academia.tests.test_workflow.WorkflowTests.test_teacher_cannot_open_another_institution` | Docente no accede a otra institución. |
| Aislamiento | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_cross_institution_cannot_read_or_decide` | Lectura/decisión de otra institución rechazada. |
| Restricción de decisión | `oferta.tests.test_mvp_journey.MVPJourneyTests.test_cannot_preliminarily_validate_unverified_hypothesis` | No valida preliminarmente sin comprobaciones. |

Para ejecutar las cuatro pruebas focalizadas de seguridad y excepciones:

```powershell
.\.venv\Scripts\python.exe manage.py test `
  academia.tests.test_workflow.WorkflowTests.test_coordinator_does_not_see_draft_course_or_versions `
  academia.tests.test_workflow.WorkflowTests.test_teacher_cannot_open_another_institution `
  oferta.tests.test_mvp_journey.MVPJourneyTests.test_cross_institution_cannot_read_or_decide `
  oferta.tests.test_mvp_journey.MVPJourneyTests.test_bad_csv_is_rejected_atomically `
  -v 2
```

## Aceptación manual: mismo recurso PRO101 / V4

**Fecha de observación:** 16-12-2026 (hora local). **Entorno:** Django `127.0.0.1:8000`, institución demostrativa, cuentas sintéticas por rol.

| ID | Acción / condición | Esperado | Observado |
|---|---|---|---|
| ACC-01 | Docente presenta V4 sin bibliografía obligatoria | Rechazo y persistencia en `draft` | Mensaje «No se presentó: Falta: Bibliografía», estado borrador conservado. |
| ACC-02 | Docente completa bibliografía y guarda | Campo persistido, sin presentar todavía | Mensaje de guardado y comprobación «Datos requeridos completos». |
| ACC-03 | Docente presenta V4 corregida | Cambio a `submitted` | Mensaje «Versión presentada a coordinación» y estado Presentado. |
| ACC-04 | Coordinación registra revisión de la **misma V4** | Evento de revisión y estado actualizado | Estado «Revisado conforme», historial «Conforme», `coordinacion_demo`, 16-12-2026 01:26. |

Las capturas proceden de un entorno ficticio local. **No se publican capturas con datos privados** en el repositorio; almacenar las evidencias de la presentación en una carpeta de entrega autorizada y enlazarlas allí si corresponde. `approved` indica revisión documental conforme, **no** evaluación pedagógica ni reconocimiento institucional oficial.

## Hallazgos y limitaciones conocidos

| ID | Gravedad | Estado | Evidencia y tratamiento |
|---|---|---|---|
| CAL-01 | Media | Corregido | El recorrido inicial confundía a quien usó la app por la cantidad de texto y la navegación; se refinó en 0.5.4/0.5.5/0.6; faltan pruebas externas comparativas. |
| CAL-02 | Media | Riesgo abierto | `seed_demo.py` registra 0 % de cobertura en la ejecución local; se mantiene identificado, sin afirmar verificación automática del comando. |
| CAL-03 | Alta para producción | Riesgo abierto | Sin prueba de concurrencia multiusuario ni despliegue operativo; SQLite y el servidor de desarrollo solo se consideran entorno piloto. |

La valoración de facilidad recogida por el equipo corresponde a una **autoevaluación**, no a una tasa de satisfacción poblacional. Las respuestas de encuestas docentes deberán incorporarse solo cuando estén disponibles y verificadas.

## Límites de lo acreditado

Las pruebas no equivalen a pruebas de penetración; no certifican protección completa de archivos, ausencia de vulnerabilidades, compatibilidad con cualquier DOCX, reducción efectiva de costos, integraciones externas ni fiabilidad en producción. Véase [Seguridad y riesgos](SEGURIDAD_Y_RIESGOS.md) y [Operación y recuperación](OPERACION_Y_RECUPERACION.md).
