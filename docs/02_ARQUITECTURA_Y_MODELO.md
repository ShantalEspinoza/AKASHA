# Arquitectura y modelo de datos · AKASHA 0.1

## Decisiones de arquitectura (ADR resumidos)

| ADR | Decisión | Motivo | Límite conocido |
|---|---|---|---|
| ADR-001 | Django 6.1 + plantillas HTML | Autenticación, ORM, formularios y pruebas en una pila mantenible | No desacopla frontend en SPA; deliberado |
| ADR-002 | SQLite local | Instalación sencilla, demostración sin servidores | No es decisión de base institucional de producción |
| ADR-003 | Monolito modular | Reduce complejidad de infraestructura para dos desarrolladores | Modularidad se mide por dependencias, no cantidad de carpetas |
| ADR-004 | Parser DOCX determinista con etiquetas | Comportamiento verificable y fallos explícitos | No admite documentos arbitrarios, PDF ni OCR |
| ADR-005 | Versiones en JSONField (solo contenido delimitado) | Flexibilidad para campos documentales de 0.1 | No resuelve consultas curriculares complejas; normalizar al validarlo |
| ADR-006 | Datos estructurados persistentes; origen descartado | Reduce retención innecesaria de documentos | Se pierde el DOCX original; aviso al usuario |
| ADR-007 | Exportación DOCX en memoria | Evita acumulación de archivos repetidos | No genera todavía un Word oficial certificado |
| ADR-008 | Un usuario = una institución en el MVP | Permisos más fáciles de probar, reduce complejidad de contexto | No permite usuario multinstitución en esta entrega |

## Arquitectura lógica

```mermaid
flowchart TD
    D[Docente] --> UI[Interfaz Django / Forms]
    C[Coordinación] --> UI
    UI --> V[Views / permisos / selectores]
    V --> S[Casos de uso / services]
    S --> X[Parser DOCX]
    S --> R[Reglas institucionales]
    S --> DB[(SQLite / Django ORM)]
    V --> E[Exportador DOCX]
    E --> O[Documento de demostración]
```

Las vistas **orquestan** solicitudes y autorizaciones. Los servicios implementan operaciones de negocio bajo transacciones (`transaction.atomic`). El parser y el validador no dependen del ORM y pueden probarse aisladamente.

## Modelo relacional para StarUML

```mermaid
erDiagram
    INSTITUTION ||--o{ MEMBERSHIP : tiene
    USER ||--o| MEMBERSHIP : pertenece
    INSTITUTION ||--|| INSTITUTION_POLICY : define
    INSTITUTION ||--o{ COURSE : registra
    USER ||--o{ COURSE : responsable
    COURSE ||--o{ COURSE_VERSION : contiene
    COURSE_VERSION ||--o{ REVIEW_EVENT : registra
    USER ||--o{ REVIEW_EVENT : revisa

    INSTITUTION {
        bigint id PK
        string name
        string slug UK
    }
    USER {
        bigint id PK
        string username UK
    }
    MEMBERSHIP {
        bigint id PK
        bigint institution_id FK
        bigint user_id FK,UK
        string role
    }
    INSTITUTION_POLICY {
        bigint id PK
        bigint institution_id FK,UK
        int revision
        json required_fields
        string title
    }
    COURSE {
        bigint id PK
        bigint institution_id FK
        bigint owner_id FK
        string code
        string title
    }
    COURSE_VERSION {
        bigint id PK
        bigint course_id FK
        bigint based_on_id FK
        bigint created_by_id FK
        int number
        json data
        string status
        int policy_revision
        json policy_requirements
        string policy_title_snapshot
    }
    REVIEW_EVENT {
        bigint id PK
        bigint version_id FK
        bigint reviewer_id FK
        string decision
        text note
        datetime created_at
    }
```

`CourseVersion.based_on` es una autorrelación `0..1` a una versión de la misma asignatura; también incluye FK de autor a `USER`. Se omiten líneas para no sobrecargar la imagen, pero **sí deben representarse en StarUML**.

Restricciones DB: `UNIQUE(institution,code)`, `UNIQUE(course,number)`, `CHECK(number>=1)`. `Membership.user` es `OneToOne`, por lo que un usuario pertenece a una sola institución en 0.1. El modelo Django Auth proporciona campos de usuario y hashes de contraseñas.

Contenido de `CourseVersion.data`:

```json
{
  "general_objective": "Diseñar algoritmos",
  "units": ["Introducción", "Variables", "Control de flujo"],
  "bibliography": "Material de práctica"
}
```

El curso mantiene código/nombre; no se duplican en todas las versiones porque la edición de metadatos del curso está deliberadamente fuera del MVP. El modelo no conserva todavía cambios históricos del **nombre del curso**; antes de admitir ese cambio habrá que versionarlo.

## Estados y transiciones

```mermaid
stateDiagram-v2
    [*] --> draft : importar o reutilizar
    draft --> submitted : validar y presentar
    submitted --> observed : observación
    submitted --> approved : conforme
    observed --> draft : nueva versión independiente
    approved --> draft : nueva versión independiente
```

La transición desde `observed`/`approved` genera **otro registro** en estado `draft`; nunca vuelve a abrir la versión histórica.

## Secuencia de presentación

```mermaid
sequenceDiagram
    actor Docente
    participant UI as Vista
    participant S as Servicio
    participant DB as SQLite
    participant P as Política
    Docente->>UI: Presentar versión
    UI->>S: submit_version(version)
    S->>DB: Bloquear y consultar borrador
    S->>P: Validar campos configurados
    alt Faltan campos
       P-->>S: Lista de errores
       S-->>UI: Rechazar sin cambiar estado
       UI-->>Docente: Errores específicos
    else Datos completos
       S->>DB: Guardar estado y copia de política
       S-->>UI: Presentación registrada
       UI-->>Docente: Confirmación
    end
```

## Reglas e invariantes

- Una asignatura pertenece a una institución y un docente responsable.
- El acceso a asignaturas y versiones se filtra por institución; docentes solo ven las propias; coordinación ve las de su institución.
- Solo el docente responsable puede importar o modificar sus borradores.
- Las versiones presentadas, observadas o conformes son inmutables desde la interfaz.
- Copiar una versión crea un nuevo registro con datos independientes (`deepcopy`).
- Presentar requiere los campos configurados como obligatorios; guarda una instantánea de la política.
- Coordinación solo puede revisar versiones presentadas; observaciones necesitan explicación.
- `ReviewEvent` conserva el resultado de revisión aunque el estado corriente esté materializado en la versión.
- El DOCX exportado es un resultado de prueba, no un certificado institucional ni una plantilla validada.

## Calidad y seguridad: defensa en profundidad

- Formularios con validación; `python-docx` procesa solo DOCX y no ejecuta macros.
- Archivo comprimido <= 2 MB, tamaño descomprimido total <= 12 MB, máximo 500 entradas de paquete.
- CSRF Django, sesiones autenticadas, autorizaciones por rol e institución, autoescapado HTML.
- No se guarda el binario de entrada; no se incluyen contraseñas ni secretos en Git.
- El entorno de producción necesitará límites de subida en proxy, malware scanning si aplica, TLS, backups, hardening, logs, política de privacidad y pruebas de penetración. No afirmar "seguro para producción".
- La selección transaccional `select_for_update` no ofrece el mismo bloqueo en SQLite que en PostgreSQL; la concurrencia y conflictos se reexaminarán al preparar un servidor real.

## Plan técnico de crecimiento sin sobreingeniería

1. Asegurar pruebas end-to-end y compatibilidad con formatos reales autorizados.
2. Versionar formalmente políticas y documentos institucionales, no solo sus campos.
3. Añadir clases y tablas de unidades, resultados de aprendizaje y relaciones cuando las consultas lo exijan.
4. Introducir un `TemplateRenderer` intercambiable cuando exista una segunda salida real.
5. Evaluar PostgreSQL, aislamiento multiinstitución y despliegue solo tras probar el valor de negocio.

## StarUML

Reconstruye el ERD en StarUML usando las tablas anteriores, con cardinalidades, FKs y restricciones. El diagrama de clases UML debe ser **distinto**: las operaciones `import_course`, `reuse_version`, `submit_version` y `review_version` pertenecen al servicio de aplicación, no a las columnas de la base de datos. Conserva el archivo `.mdj` que generes y súbelo a `docs/modelos/` con un commit identificable.
