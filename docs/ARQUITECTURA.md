# Arquitectura y modelo de datos

**Estado:** arquitectura implementada en AKASHA 0.1, con restricciones conocidas para desarrollo local.

## Criterios de diseño

El proyecto utiliza un **monolito modular con Django**. Las interfaces HTML, la lógica de aplicación y la persistencia se distribuyen en módulos del mismo proceso. Esta elección reduce dependencias y permite verificar los flujos sin desplegar múltiples servicios.

| Decisión | Motivo técnico | Límite |
|---|---|---|
| Django + templates | ORM, formularios, autenticación, administración y pruebas en una pila | Frontend acoplado al servidor por diseño |
| SQLite local | Reproducibilidad sin servidor de base de datos | Concurrencia y despliegue institucional no evaluados |
| Servicios de aplicación | Aislar reglas del ciclo documental | Evitar clases/capas vacías sin casos de uso |
| Parser DOCX determinista | Errores explícitos y pruebas sobre etiquetas conocidas | No interpreta documentos arbitrarios |
| `JSONField` en versiones | Estructura pequeña y delimitada de contenido | Consultas curriculares finas requerirían otro modelo |
| Descartar el DOCX original | Minimizar retención de archivos | Se pierde el documento de entrada exacto |
| DOCX generado en memoria | No acumular archivos derivados | Salida de demostración, no plantilla oficial |
| Una membresía por usuario | Modelo de autorización acotado | Sin usuarios que pertenezcan a varias instituciones |

## Componentes

```mermaid
flowchart LR
    U[Docente / Coordinación] --> W[Plantillas y formularios]
    W --> V[Vistas y autorización]
    V --> S[Servicios de aplicación]
    V --> Q[Selectores de acceso]
    Q --> ORM[Django ORM]
    S --> ORM
    S --> P[Extractor DOCX]
    S --> R[Validación documental]
    V --> E[Generador DOCX]
    ORM --> DB[(SQLite)]
    E --> O[Documento de salida]
```

Las **vistas** controlan solicitudes y permisos; `services.py` ejecuta operaciones de negocio; `selectors.py` limita la visibilidad; `parser.py` y `validation.py` aplican reglas de procesamiento; `exporter.py` genera DOCX. El ORM representa entidades y administra la persistencia.

## Esquema persistente

El siguiente diagrama representa las entidades de `academia/models.py`. `USER` es una entidad de referencia provista por el sistema de autenticación de Django y no una tabla propia de `academia`. Se muestran relaciones principales; los campos auxiliares y las claves foráneas hacia el usuario están descritos en el código.

```mermaid
erDiagram
    INSTITUTION ||--o{ MEMBERSHIP : tiene
    USER ||--o| MEMBERSHIP : pertenece
    INSTITUTION ||--|| INSTITUTION_POLICY : configura
    INSTITUTION ||--o{ COURSE : registra
    USER ||--o{ COURSE : responsable
    COURSE ||--o{ COURSE_VERSION : contiene
    COURSE_VERSION ||--o{ REVIEW_EVENT : recibe
    USER ||--o{ REVIEW_EVENT : registra
    COURSE_VERSION o|--o{ COURSE_VERSION : origen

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
        bigint user_id FK
        bigint institution_id FK
        string role
    }
    INSTITUTION_POLICY {
        bigint id PK
        bigint institution_id FK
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
        datetime submitted_at
    }
    REVIEW_EVENT {
        bigint id PK
        bigint version_id FK
        bigint reviewer_id FK
        string decision
        string note
    }
```

**Restricciones de base de datos:** código único por institución (`course_code_per_institution`), número único por asignatura (`version_number_per_course`) y número de versión positivo (`positive_version_number`). `Membership.user` e `InstitutionPolicy.institution` tienen relación uno a uno. La referencia `based_on` es opcional y su pertenencia a la misma asignatura se comprueba con validación de modelo/servicio, no mediante una restricción SQL intertabla.

El contenido de `CourseVersion.data` tiene esta forma en 0.1:

```json
{
  "general_objective": "Diseñar algoritmos elementales",
  "units": ["Algoritmos", "Variables", "Estructuras de control"],
  "bibliography": "Material de demostración"
}
```

No hay entidades persistidas independientes para unidades y bibliografía. El nombre y código de una asignatura pertenecen a `Course`; su edición histórica **no está versionada** en 0.1.

## Ciclo de vida documental

```mermaid
stateDiagram-v2
    [*] --> Borrador : importar / reutilizar
    Borrador --> Borrador : editar y guardar
    Borrador --> Presentado : validación satisfactoria
    Presentado --> Observado : revisión con observaciones
    Presentado --> Conforme : revisión conforme
    Observado --> NuevoBorrador : reutilizar
    Conforme --> NuevoBorrador : reutilizar
    NuevoBorrador --> Borrador : crear otra instancia
```

Una versión presentada deja de ser editable desde el flujo web. Reutilizar una versión crea **otro registro** con copia independiente de `data`, incluso cuando la versión de origen está observada o conforme. La inmutabilidad se aplica mediante los servicios y permisos; no es una restricción física universal de SQLite.

## Presentación de una versión

```mermaid
sequenceDiagram
    actor Docente
    participant V as Vista
    participant S as Servicio
    participant DB as ORM / SQLite
    participant R as Validador
    Docente->>V: Solicita presentar borrador
    V->>S: submit_version(version, user)
    S->>DB: Recupera versión y política
    S->>R: Valida campos obligatorios
    alt Campos ausentes
        R-->>S: Incidencias
        S-->>V: Sin cambio de estado
        V-->>Docente: Campos pendientes
    else Datos válidos
        S->>DB: Guarda estado, fecha y copia de la política
        S-->>V: Presentación registrada
        V-->>Docente: Estado presentado
    end
```

Los servicios de importación, reutilización, edición, presentación y revisión utilizan transacciones. En SQLite, `select_for_update()` no ofrece el mismo bloqueo por filas que PostgreSQL; la concurrencia debe revisarse antes de un despliegue multiusuario real.

## Autorización

| Recurso / operación | Docente responsable | Coordinación de la institución |
|---|---|---|
| Borrador | Consultar y editar | Sin acceso, incluida URL directa |
| Versión presentada/revisada | Consultar y exportar | Consultar y exportar |
| Presentación de borrador | Sí | No |
| Revisión de versión presentada | No | Sí |
| Crear versión derivada | Sí | No |

Las consultas limitan la institución; los docentes solo consultan asignaturas propias y coordinación solo asignaturas con versiones presentadas o revisadas. La denegación de acceso a un borrador se manifiesta como `404`, evitando exponer su existencia en esa vista. No hay confirmación adicional ni retirada controlada para una presentación accidental.

## Seguridad y límites operativos

- Protección CSRF, sesiones Django, comprobación de pertenencia y control de acceso por rol/estado.
- Validación de DOCX a nivel de paquete: 2 MiB de entrada, 12 MiB de tamaño descomprimido, máximo 500 partes; rechazo de paquetes inválidos y de componentes macro conocidos.
- `python-docx` no ejecuta macros, pero estas medidas **no equivalen** a análisis antivirus o sanitización completa.
- No se persisten DOCX originales ni archivos exportados; se almacena contenido estructurado y eventos de revisión.
- `DEBUG=True` y `runserver` son exclusivamente para desarrollo local. El despliegue real requiere gestión de secretos, HTTPS, backups, monitoreo, privacidad y revisión de la seguridad.

## Evolución técnica condicionada

La normalización de datos curriculares, las plantillas configurables, la compatibilidad LMS, el despliegue remoto y la migración a otro motor de base de datos se evaluarán a partir de requisitos reales y pruebas de carga/uso. No forman parte de AKASHA 0.1.
