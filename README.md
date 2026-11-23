# AKASHA · Academic Operations

**Versión de trabajo:** 0.1.2 (prototipo académico) · **Fecha de referencia:** 22/11/2026  
**Materia:** Práctica Interna · **Estado:** desarrollo y verificación; no apto para producción.

AKASHA es una **aplicación web experimental** para preparar y revisar documentación académica. A partir de un archivo DOCX con **etiquetas reconocibles**, extrae campos, permite corregirlos, valida su presencia de acuerdo con una política demostrativa, conserva versiones independientes y genera otro DOCX. Incluye perfiles de **docente** y **coordinación** para ensayar un flujo documental. **No es un LMS, no tiene integración institucional real ni es todavía un SaaS comercial.**

El problema de negocio (coste de elaboración y revisión documental) es una **hipótesis pendiente de validación** con instituciones; no se ha demostrado ahorro económico o mejora pedagógica.

## Funcionalidad demostrable

1. Iniciar sesión como docente y cargar `examples/programa_demo.docx`.
2. Revisar los campos extraídos: código, asignatura, objetivo general, unidades y bibliografía.
3. Modificar el borrador y comprobar que la edición persiste al volver a abrirlo.
4. Exportar un DOCX de demostración y comprobar sus datos.
5. Presentar una versión que cumpla los campos obligatorios.
6. Iniciar sesión como coordinación y revisar una versión presentada.
7. Como docente, crear una **nueva versión independiente** sin sobrescribir la anterior.

Para probar un rechazo controlado, usar `examples/programa_incompleto.docx` y verificar que no se puede presentar sin completar el campo obligatorio pendiente. Los DOCX originales **no se almacenan**; se conservan datos estructurados en la base local SQLite.

## Requisitos

- Windows, **Python 3.13** y acceso a internet para instalar dependencias la primera vez.
- Git y Visual Studio Code recomendados para colaborar, pero no necesarios para ejecutar la aplicación.
- Dependencias declaradas en `requirements.txt`: `Django==6.1.3` y `python-docx==1.2.0`.
- SQLite viene integrado en Python; no hace falta instalar un servidor de base de datos.

## Instalación local (PowerShell)

Abre en VS Code la **carpeta del proyecto que contiene `manage.py`** y ejecuta en su terminal:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Abre http://127.0.0.1:8000/ en tu navegador. `seed_demo` crea, en una base de datos nueva, las cuentas `docente_demo` y `coordinacion_demo` y **muestra contraseñas aleatorias locales una única vez**. Guárdalas sin incluirlas en capturas ni commits; si las cuentas ya existían, el comando no cambia sus contraseñas.

Detén Django con `Ctrl+C`. Para iniciarlo de nuevo, desde la misma carpeta:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

**No ejecutes comandos desde `C:\WINDOWS\system32`.** No hace falta activar `.venv`: se invoca su intérprete directamente. Opcionalmente, en VS Code selecciona `.venv\Scripts\python.exe` mediante **Python: Select Interpreter**.

> El servidor `runserver` y HTTP en `127.0.0.1` se utilizan únicamente para desarrollo local. No son una configuración de despliegue público. El repositorio GitHub público contiene **código**, no una instancia web publicada.

## Verificación y criterios de aceptación

**CA-01 — Extracción y persistencia.** Dado un DOCX de ejemplo compatible, cuando un docente lo importa, revisa y modifica, entonces el sistema conserva los campos reconocidos y recupera las modificaciones al reabrir la versión.

**CA-02 — Validación y presentación.** Dado un borrador sin algún campo obligatorio, cuando se intenta presentarlo, entonces se informa el requisito pendiente y el documento permanece en estado `Borrador`. Con los campos completos, puede presentarse a coordinación.

**CA-03 — Visibilidad documental (corrección 0.1.2).** Un docente puede consultar sus borradores; coordinación solo debe acceder a versiones presentadas o revisadas. Los accesos directos de coordinación a un borrador deben devolver `404`. **Esta corrección debe comprobarse con las pruebas y en el navegador antes de declararla validada.**

Comandos de comprobación:

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Pruebas independientes del procesador:

```powershell
.\.venv\Scripts\python.exe -m unittest academia.tests.test_parser -v
.\.venv\Scripts\python.exe -m scripts.check_parser
```

**Evidencia existente:** durante la preparación inicial se ejecutaron ocho pruebas del procesador sin errores. En pruebas manuales de Windows se observaron importación, edición y persistencia de una cuarta unidad, exportación DOCX y cambio a estado `Presentado`. **Pendientes de registrar:** salida completa de `manage.py test`, comprobación de revisión por coordinación y comprobación de CA-03 después de aplicar 0.1.2. La documentación de pruebas está en [`docs/06_PRUEBAS_Y_ACEPTACION.md`](docs/06_PRUEBAS_Y_ACEPTACION.md).

## Organización del repositorio

```text
academia/                Modelos, formularios, vistas, reglas, extracción y pruebas
academia/migrations/     Migraciones de base de datos
config/                  Configuración de Django
examples/                DOCX ficticios para pruebas
static/ y templates/     Interfaz web y estilos
scripts/                 Comprobación del procesador
docs/                    Negocio, arquitectura, UX, informe, pruebas y fuentes
.github/workflows/ci.yml Integración continua en GitHub
manage.py                Comandos de Django
requirements*.txt        Dependencias de ejecución y desarrollo
.env.example             Ejemplo de variables sin valores secretos reales
```

## Alcance, incidencias y seguridad

- **Entrada compatible:** DOCX con etiquetas explícitas, párrafos y tablas sencillas. No interpreta cualquier documento ni admite OCR, PDF de entrada, archivos `.imscc` o `.mbz`.
- **Salida:** plantilla DOCX **ficticia**, no oficial ni certificada por una universidad. La validación comprueba **presencia de campos**, no calidad pedagógica.
- **Límites de entrada:** hasta 2 MB por archivo y 12 MB de contenido descomprimido (controles básicos de la aplicación, no una auditoría integral de seguridad).
- **Limitación funcional conocida:** presentar una versión no tiene todavía una pantalla de confirmación adicional ni retiro controlado de presentaciones accidentales.
- **Cambio 0.1.2:** se restringe la visibilidad de borradores en las consultas de servidor; es necesario verificar la corrección antes de publicar resultados de seguridad.
- **No implementado:** integraciones con LMS, multi-tenancy de producción, uso de datos reales, evaluación financiera validada o disponibilidad comercial.
- **Seguridad:** `DEBUG=True` y una clave local demostrativa son solo para desarrollo; para producción se necesitarían secretos reales de entorno, HTTPS, configuración del servidor, pruebas de seguridad, privacidad y copias de seguridad. `.env.example` es orientativo: Django toma la configuración de variables **del entorno del proceso** y no carga automáticamente el archivo `.env`.

**Nunca subir** `.venv/`, `db.sqlite3`, `.env`, credenciales, documentos privados, capturas con contraseñas ni archivos personales. Revisa `git diff --cached --name-only` antes del primer commit. Más detalles en [`docs/05_GITHUB_COLABORACION.md`](docs/05_GITHUB_COLABORACION.md).

## Documentación de apoyo

- [`01_PRODUCTO_Y_NEGOCIO.md`](docs/01_PRODUCTO_Y_NEGOCIO.md): problema, propuesta, competencia e hipótesis.
- [`02_ARQUITECTURA_Y_MODELO.md`](docs/02_ARQUITECTURA_Y_MODELO.md): decisiones, modelo de datos, estados y diagramas.
- [`03_UX_Y_DISENO.md`](docs/03_UX_Y_DISENO.md): experiencia de usuario e identidad visual.
- [`04_INFORME_SEGUNDO_PARCIAL.md`](docs/04_INFORME_SEGUNDO_PARCIAL.md): guía del informe académico.
- [`05_GITHUB_COLABORACION.md`](docs/05_GITHUB_COLABORACION.md): publicación y trabajo en equipo.
- [`06_PRUEBAS_Y_ACEPTACION.md`](docs/06_PRUEBAS_Y_ACEPTACION.md): criterios, evidencias y pruebas pendientes.
- [`07_FUENTES_Y_LIBROS.md`](docs/07_FUENTES_Y_LIBROS.md): referencias técnicas, académicas y de diseño.

## Colaboración, trazabilidad y uso de IA

Repositorio del equipo: https://github.com/ShantalEspinoza/AKASHA.

Este prototipo se generó inicialmente con **asistencia sustancial de ChatGPT y Gemini** para definición, diseño, código, documentación y pruebas. La revisión, ejecución, corrección corresponden al equipo.