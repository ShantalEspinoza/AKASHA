# Arquitectura técnica de AKASHA

**Estado:** MVP AKASHA 0.6 · **Base verificada:** `main` en commit `0efffce` (16-12-2026) · **Destino:** desarrollo local, no producción.

## Propósito y límites

AKASHA apoya dos trabajos institucionales: (1) gestión y revisión documental de programas académicos y (2) análisis preliminar de oferta académica. **No es un LMS**, no modifica la matrícula ni los horarios oficiales, no acredita la calidad pedagógica y no valida externamente contratos o actas. Las operaciones relevantes requieren revisión humana.

## Decisión de arquitectura

Se implementó un **monolito modular Django 6.1.3** con plantillas HTML, servicios Python, ORM y SQLite local. Los módulos `academia` y `oferta` comparten identidad institucional y autenticación, pero preservan reglas diferenciadas. Véase [ADR-001](ADR-001_MONOLITO_MODULAR.md).

```mermaid
flowchart LR
    U[Docente / Coordinación] --> WEB[HTML, formularios y sesiones Django]
    WEB --> AUTH[Autenticación, membresía, rol y alcance]
    AUTH --> A[academia: versiones, servicios, parser y exportador]
    AUTH --> O[oferta: CSV, escenarios, planificación y decisiones]
    A --> ORM[Django ORM]
    O --> ORM
    ORM --> DB[(SQLite local)]
    A --> DOCX[Salida DOCX en memoria]
    O --> CSV[Resumen CSV y auditoría interna]
```

| Componente | Responsabilidad | Código | Riesgo o límite |
|---|---|---|---|
| Autenticación y autorización | Sesiones, membresía única, roles Docente/Coordinación, aislamiento institucional | `academia/models.py`, `academia/permissions.py`, `academia/selectors.py` | No existe modelo de varios centros por cuenta. |
| Gestión documental | Importar DOCX, extraer campos, editar, versionar, presentar, revisar, exportar | `academia/parser.py`, `services.py`, `validation.py`, `exporter.py`, `views.py` | Solo se reconocen etiquetas y formatos conocidos. |
| Oferta agregada | Validación CSV, fotografías por periodo, indicadores y comparaciones | `oferta/csv_import.py`, `comparison.py`, `findings.py`, `views.py` | No utiliza datos individuales ni los modifica en origen. |
| Decisión institucional | Escenarios, restricciones, referencias y decisión humana registrada | `oferta/workflow.py`, `workflow_views.py`, `models.py` | Referencia marcada como revisada no prueba autenticidad documental. |
| Planificación preliminar | Propuestas de aulas, franjas, disponibilidades y asignaciones docentes | `oferta/room_planning.py`, `room_views.py`, `staff_planning.py`, `staff_views.py` | Sin integración con horarios ni contratos oficiales. |
| Operación y verificación | Pruebas, cobertura, comprobaciones automatizadas | `academia/tests/`, `oferta/tests/`, `.github/workflows/ci.yml` | No sustituye ensayo de concurrencia ni auditoría de seguridad. |

## Modelo de datos: núcleo documental

```mermaid
erDiagram
    INSTITUTION ||--o{ MEMBERSHIP : tiene
    USER ||--o| MEMBERSHIP : posee
    INSTITUTION ||--|| INSTITUTION_POLICY : configura
    INSTITUTION ||--o{ COURSE : contiene
    COURSE ||--o{ COURSE_VERSION : versiona
    COURSE_VERSION ||--o{ REVIEW_EVENT : registra
    COURSE_VERSION o|--o{ COURSE_VERSION : deriva
```

- `Institution`: nombre y `slug` único. `Membership` une una cuenta de Django con una institución y un rol.
- `InstitutionPolicy`: campos obligatorios y revisión de la política; se toma una fotografía de requisitos al presentar.
- `Course`: código único por institución y responsable docente.
- `CourseVersion`: versión numerada, estado (`draft`, `submitted`, `observed`, `approved`), `data` estructurado en JSON, origen opcional y creador.
- `ReviewEvent`: resultado, fecha, revisor y observaciones. Una versión presentada no se edita desde el flujo normal; una nueva versión conserva su antecedente.

## Modelo de datos: oferta y planificación

```mermaid
erDiagram
    INSTITUTION ||--o{ OFERTA_CARGA : recibe
    OFERTA_CARGA ||--o{ GRUPO_OFERTA : contiene
    OFERTA_CARGA ||--o{ EVALUACION_ESCENARIO : analiza
    EVALUACION_ESCENARIO ||--o{ EVIDENCIA_OFERTA : referencia
    EVALUACION_ESCENARIO ||--o{ DECISION_OFERTA : decide
    OFERTA_CARGA ||--o{ COMENTARIO_PILOTO : recibe
    EVALUACION_ESCENARIO ||--o{ ASIGNACION_AULA : propone
    AULA_OFERTA ||--o{ ASIGNACION_AULA : utiliza
    ASIGNACION_AULA ||--o{ ASIGNACION_DOCENTE : asigna
    RECURSO_DOCENTE ||--o{ ASIGNACION_DOCENTE : participa
    RECURSO_DOCENTE ||--o{ DISPONIBILIDAD_DOCENTE : declara
```

Las entidades técnicas se denominan en código `OfertaCarga`, `GrupoOferta`, `EvaluacionEscenario`, `EvidenciaOferta`, `DecisionOferta`, `ComentarioPiloto`, `AulaOferta`, `AsignacionAulaOferta`, `RecursoDocenteOferta`, `DisponibilidadDocenteOferta` y `AsignacionDocenteOferta`. `PoliticaOferta` mantiene umbrales de ocupación por institución.

**Reglas:** una carga es una fotografía identificada mediante SHA-256 de su origen, sin modificación retroactiva de la oferta oficial; las hipótesis registran los IDs de grupos conservados y cálculos agregados; las decisiones son actos humanos de revisión. Las propuestas de franjas pueden retirarse conservando su registro. No equivalen a reservas oficiales.

## Contratos de entrada, salida y errores

| Operación | Entrada | Salida / efecto | Rechazo relevante |
|---|---|---|---|
| Importar programa | `POST /importar/` con DOCX etiquetado (máximo 2 MiB), código/título auxiliares opcionales | Nuevo borrador de `CourseVersion`; redirección al editor | Archivo malformado, tipo incorrecto, sin etiquetas o límites excedidos. |
| Presentar | `POST /versiones/<id>/presentar/`, rol Docente | Estado `submitted` y fotografía de política | Campos requeridos ausentes: sigue `draft`. |
| Revisar | `POST /versiones/<id>/revisar/`, rol Coordinación | `ReviewEvent` y estado `observed`/`approved` | Versión no presentada o rol incorrecto. |
| Importar oferta | `POST /oferta/` con CSV UTF-8, columnas exactas, hasta 300 filas y 256 KiB | `OfertaCarga` y `GrupoOferta` coherentes | Período mixto, grupo duplicado, inscritos superiores a capacidad, coste inválido; sin escritura parcial. |
| Simular oferta | `/oferta/cargas/<id>/simular/` con selección de grupos y explicación | Evaluación registrada sin alterar carga original | Selección ajena, hipótesis incompleta o falta de justificación. |
| Revisar hipótesis | `POST /oferta/cargas/<id>/evaluaciones/<id>/decidir/` | `DecisionOferta` con fundamento | Validación preliminar impedida cuando quedan bloqueos. |
| Exportar | Rutas DOCX/CSV de la aplicación | Descarga generada bajo permisos de rol e institución | Solicitud ajena a la institución rechazada. |

Las rutas son relativas al servidor local. Para exactitud de nombres y parámetros, consultar `academia/urls.py` y `oferta/urls.py`. Los resultados HTML pueden redirigir tras una escritura válida (`302`). Un acceso prohibido puede responder `403` o `404` según se deniegue la acción o se oculte la existencia de un recurso.

## Flujos observables

```mermaid
flowchart TD
    A[Docente: DOCX] --> B[Extracción y borrador]
    B --> C{Campos requeridos completos?}
    C -- No --> D[Informar pendientes; conservar borrador]
    D --> B
    C -- Sí --> E[Presentar a coordinación]
    E --> F[Coordinación: revisar]
    F --> G[Estado e historial persistentes]
```

```mermaid
flowchart TD
    A[Coordinación: CSV agregado] --> B[Validación total antes de escritura]
    B --> C{Datos válidos?}
    C -- No --> D[Rechazar sin registros parciales]
    C -- Sí --> E[Fotografía y métricas]
    E --> F[Hipótesis y condiciones]
    F --> G[Evidencias / aulas / recursos]
    G --> H[Decisión humana]
    H --> I[Historial y exportación]
```

## Acoplamiento, consistencia y límites

- Los cálculos y validaciones críticas se implementan en módulos importables independientemente de la capa HTML; esto facilita probar las reglas sin navegador.
- `academia/services.py` utiliza transacciones para el flujo documental y aplica comprobaciones de estado/rol.
- `oferta/csv_import.py` valida la totalidad del archivo antes de persistir; `oferta/services.py` concentra creación de fotografías.
- SQLite y `runserver` se mantienen para demo reproducible. No se ha acreditado un despliegue concurrente o institucional real; `select_for_update()` no ofrece en SQLite la semántica de bloqueo por fila de otros motores.
- La disponibilidad docente es declarada, no contrastada con RR. HH.; la verificación de referencias de evidencia es administrativa, no pericial.
- La gestión de datos personales reales, backups operativos, integración con sistemas académicos y una evaluación de seguridad de producción son trabajos pendientes.

**Referencias de mantenimiento:** [Pruebas](PRUEBAS.md) · [Trazabilidad](TRAZABILIDAD.md) · [Riesgos](SEGURIDAD_Y_RIESGOS.md) · [Operación](OPERACION_Y_RECUPERACION.md).
