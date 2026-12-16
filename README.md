# AKASHA

Plataforma de apoyo a la gestión académica, desarrollada con Django.

AKASHA organiza la revisión documental de asignaturas y permite explorar alternativas de oferta académica. Los resultados son insumos para una decisión humana: no modifican automáticamente la oferta oficial.

## Funcionalidades

- **Gestión documental:** carga de programas de asignatura en Word, revisión por roles y seguimiento de versiones.
- **Inteligencia de Oferta:** importación de archivos CSV, indicadores de demanda, capacidad, ocupación y costo docente estimado.
- **Análisis de escenarios:** comparación de grupos, registro de restricciones, referencias de evidencia y decisiones justificadas.
- **Planificación preliminar:** aulas, horarios, recursos docentes y condiciones institucionales por verificar.
- **Control de calidad:** pruebas automatizadas y auditoría descriptiva del flujo.

## Inicio rápido (Windows / PowerShell)

Desde la carpeta que contiene `manage.py`:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir <http://127.0.0.1:8000/> en el navegador. El comando `seed_demo` prepara cuentas de demostración y entrega sus contraseñas por la terminal. No se deben subir credenciales al repositorio.

Si ya existe un entorno `.venv` configurado, se puede iniciar directamente con:

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

## Datos para explorar el sistema

- Programas de muestra: `examples/programa_demo.docx` y `examples/programa_incompleto.docx`, si están presentes en la copia de trabajo.
- Oferta académica sintética: `examples/oferta_demo_2027_1.csv`.

Los archivos de demostración no representan información oficial de una universidad.

## Comprobaciones

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test -v 1
```

El proyecto incluye también un comando de auditoría interna:

```powershell
.\.venv\Scripts\python.exe manage.py auditar_mvp --institution institucion-demo
```

Este comando resume registros internos, pero no sustituye una validación de usabilidad con participantes externos.

## Organización del proyecto

| Ruta | Contenido |
| --- | --- |
| `oferta/` | Modelos, lógica y vistas de Inteligencia de Oferta |
| `templates/` y `static/` | Interfaces y recursos visuales |
| `config/` | Configuración y rutas de Django |
| `examples/` | Archivos para pruebas y demostraciones |
| `docs/` | Documentación técnica y de desarrollo |

## Documentacion tecnica

- [Arquitectura y modelo de datos](docs/ARQUITECTURA.md)
- [Pruebas, aceptacion y cobertura](docs/PRUEBAS.md)
- [Trazabilidad de requisitos](docs/TRAZABILIDAD.md)
- [Decision de arquitectura ADR-001](docs/ADR-001_MONOLITO_MODULAR.md)
- [Seguridad y riesgos](docs/SEGURIDAD_Y_RIESGOS.md)
- [Operacion y recuperacion](docs/OPERACION_Y_RECUPERACION.md)

## Seguridad y alcance

AKASHA es un **MVP en desarrollo**. `runserver` se utiliza solo para pruebas locales; no es una configuración de producción. Evitar subir `.env`, `db.sqlite3`, `.venv/`, contraseñas y datos académicos personales o institucionales sin autorización.

---

**Desarrollo:** Shantal Espinoza y André Zubieta.
