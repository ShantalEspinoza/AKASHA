# Seguridad y riesgos de AKASHA 0.6

**Ámbito:** prototipo local con datos sintéticos/agregados autorizados. Estos controles no certifican aptitud para producción.

## Matriz priorizada

Escalas cualitativas: probabilidad (P) e impacto (I) baja/media/alta; prioridad de atención estimada para el entorno piloto, no derivada de estadísticas externas.

| ID | Activo | Amenaza / causa | P | I | Prioridad | Control comprobable | Riesgo residual |
|---|---|---|---|---|---|---|---|
| SEG-01 | Documentos, escenarios y decisiones | Acceso entre instituciones o por rol no autorizado | Media | Alta | **Alta** | Membresía, selectores con filtro institucional y pruebas de denegación | Cambios futuros de vistas podrían omitir controles; repetir tests por ruta. |
| SEG-02 | Integridad de datos y servicios | DOCX/CSV inválido, sobredimensionado o manipulaciones de entrada | Media | Alta | **Alta** | Validación de tipo/tamaño, reglas CSV, comprobación completa previa a escritura, pruebas negativas | Formatos arbitrarios, archivos maliciosos y cargas no previstas requieren controles adicionales. |
| SEG-03 | Sesiones, credenciales y base SQLite | Uso de secretos de demostración o publicación accidental de datos | Media | Alta | **Alta** | Clave obligatoria cuando `DEBUG=False`, cookies protegidas en configuración no-debug, `.gitignore` y revisión humana antes del push | Falta auditoría de despliegue, rotación de secretos y operación HTTPS real. |
| SEG-04 | Disponibilidad/integridad | Concurrencia de escrituras y ausencia de backup automatizado operativo | Media | Alta | Alta en producción | Transacciones donde existen; ensayo de recuperación de configuración local | No probado RPO/RTO ni recuperación de DB frente a corrupción/pérdida. |
| SEG-05 | Veracidad de decisiones | Confundir evidencia declarada o costos estimados con aprobación oficial | Alta | Media | Media/Alta | Estados explícitos, restricciones pendientes, decisiones humanas e indicación de carácter preliminar | Se requiere validación con fuentes y autoridades reales. |

## Verificaciones de seguridad reproducibles

| ID | Test | Esperado | Observado en 16-12-2026 |
|---|---|---|---|
| SEC-01 | `WorkflowTests.test_coordinator_does_not_see_draft_course_or_versions` | Coordinación no ve borrador del docente | OK |
| SEC-02 | `WorkflowTests.test_teacher_cannot_open_another_institution` | Docente no lee otra institución | OK |
| SEC-03 | `MVPJourneyTests.test_cross_institution_cannot_read_or_decide` | Denegación de lectura y decisiones entre instituciones | OK |
| SEC-04 | `MVPJourneyTests.test_bad_csv_is_rejected_atomically` | Entrada inválida y cero registros parciales | OK |

**Ejecución focalizada:** 4 pruebas encontradas, 4 superadas, 6,109 s, con base temporal de pruebas. Véase comando exacto en [PRUEBAS.md](PRUEBAS.md). Los casos SEC-01 a SEC-03 verifican autorización; SEC-04 verifica integridad de entrada, no detección de malware.

## Medidas actuales y límites

- Django incluye CSRF, sesiones, control de autenticación y middleware de seguridad. Existen denegaciones `403` por rol; ciertos recursos no visibles se ocultan como `404`.
- El parser DOCX y el CSV aplican validaciones específicas: estos filtros **no** sustituyen escaneo antivirus ni sanitización integral.
- El contenido de oferta utiliza grupos agregados y códigos de docentes, no expedientes individuales. No publicar capturas, respuestas nominales de encuestas, bases SQLite, tokens ni credenciales.
- En desarrollo local puede usarse clave de ejemplo con `DEBUG=True`; **nunca** convertir esta configuración en despliegue productivo. Los requisitos de HTTPS y las cookies seguras deben verificarse en un entorno real antes de exponer el servicio.
- Las evidencias señaladas como revisadas en AKASHA no autentican externamente actas, contratos ni políticas.

## Riesgos y límites no resueltos

No hay prueba de penetración, escaneo de dependencias, backup/restore de base de datos operativo, análisis de concurrencia, evaluación de cumplimiento de datos personales o monitoreo. Un equipo institucional debe determinar responsables, probabilidad, impacto, controles adicionales y umbrales antes de un piloto real.

[Arquitectura](ARQUITECTURA.md) · [Pruebas](PRUEBAS.md) · [Recuperación](OPERACION_Y_RECUPERACION.md)
