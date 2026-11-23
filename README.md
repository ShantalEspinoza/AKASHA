# AKASHA · Academic Operations

**Prototipo académico · versión documental 0.1.3**  
**Estado:** desarrollo experimental; no apto para datos institucionales reales ni para producción.

AKASHA es una aplicación web que permite **recuperar información de programas de asignatura DOCX con etiquetas reconocibles**, revisarla, validar campos obligatorios, conservar versiones independientes y generar un documento DOCX de demostración. El flujo incorpora dos perfiles: **docente**, que prepara y presenta una versión, y **coordinación**, que revisa las versiones presentadas.

La propuesta explora si este tratamiento documental puede disminuir tareas repetitivas de elaboración y revisión académica. **El ahorro, la demanda institucional y la viabilidad SaaS aún no están validados.** AKASHA no sustituye un LMS ni se integra actualmente con sistemas universitarios.

## Funcionalidad disponible

| Capacidad | Alcance en el prototipo |
|---|---|
| Entrada documental | DOCX etiquetado; párrafos y tablas sencillas |
| Extracción | Código, asignatura, objetivo general, unidades y bibliografía |
| Edición | Corrección humana y guardado de borradores |
| Persistencia | SQLite mediante Django ORM |
| Versiones | Copias independientes con referencia a su origen |
| Validación | Presencia de campos configurados en una política de demostración |
| Presentación y revisión | Estados documentales y eventos de revisión |
| Exportación | DOCX generado en memoria con formato **no oficial** |
| Acceso | Docente ve sus asignaturas; coordinación ve versiones presentadas/revisadas de su institución |

El archivo original cargado **no se almacena como binario**: se conservan los datos estructurados reconocidos. No se deben cargar documentos privados ni datos reales en esta instancia experimental.

## Requisitos

- Python **3.13** en Windows (versión utilizada para desarrollar el prototipo).
- Acceso a internet durante la primera instalación de dependencias.
- SQLite, incluido con Python; no requiere instalar un servidor de base de datos.
- Git y Visual Studio Code son recomendables para desarrollo colaborativo, pero no son necesarios para ejecutar el servidor.

Las dependencias de ejecución están declaradas en [`requirements.txt`](requirements.txt): Django 6.1.3 y python-docx 1.2.0.

## Instalación y ejecución local

Clona el repositorio y abre una terminal PowerShell **en la carpeta que contiene `manage.py`**:

```powershell
git clone https://github.com/ShantalEspinoza/AKASHA.git
cd AKASHA
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Abre http://127.0.0.1:8000/ en el navegador. `seed_demo` crea una institución ficticia y dos cuentas locales (`docente_demo`, `coordinacion_demo`) e imprime contraseñas aleatorias cuando las crea. **No publiques esas contraseñas.** Si las cuentas ya existen, el comando no modifica sus contraseñas.

Para detener el servidor, utiliza `Ctrl+C`. Para volver a iniciarlo desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

No es necesario activar el entorno virtual: los comandos utilizan directamente su intérprete. La base de datos `db.sqlite3` se genera localmente y está excluida de Git.

## Recorrido demostrable

1. Iniciar sesión como docente e importar [`examples/programa_demo.docx`](examples/programa_demo.docx).
2. Revisar los campos reconocidos, añadir una unidad y guardar; reabrir el borrador para comprobar la persistencia.
3. Exportar el DOCX y verificar que contiene la unidad añadida.
4. Presentar la versión tras cumplir los campos obligatorios.
5. Iniciar sesión como coordinación y registrar una decisión de revisión sobre esa presentación.
6. Volver al perfil docente, reutilizar una versión y comprobar que el contenido de origen no se altera.

**Caso inválido:** importar [`examples/programa_incompleto.docx`](examples/programa_incompleto.docx) e intentar presentar sin completar el campo obligatorio. La versión debe conservar el estado `Borrador` y mostrar el requisito faltante.

## Pruebas y calidad

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

El proyecto incluye pruebas del extractor documental y del flujo Django. El equipo reportó una ejecución satisfactoria de **21 pruebas** en GitHub Actions después de ajustar una expectativa de autorización; cada entrega debe vincularse al **commit y ejecución de CI correspondientes**. Una ejecución anterior registró un fallo de expectativa HTTP (403 frente a 404), posteriormente corregido en el test. El estado vigente se consulta en [GitHub Actions](https://github.com/ShantalEspinoza/AKASHA/actions); no se presupone que futuros cambios mantengan ese resultado.

Los criterios de aceptación, escenarios y limitaciones de cobertura están en [`docs/PRUEBAS.md`](docs/PRUEBAS.md).

## Alcance y riesgos conocidos

- **Compatibilidad limitada:** únicamente DOCX con etiquetas reconocibles; no admite extracción universal, OCR, PDF de entrada ni importación directa a Moodle/Canvas.
- **Formato de salida:** plantilla de demostración programada en Python, no aprobada por ninguna universidad. Las políticas configurables validan **presencia de campos**, no formato oficial ni calidad pedagógica.
- **Flujo de presentación:** no existe todavía una confirmación adicional ni una retirada controlada de presentaciones accidentales.
- **Persistencia:** se guardan datos estructurados y estados; no se almacenan los DOCX originales ni se versiona el nombre/código de la asignatura.
- **Seguridad:** el proyecto está configurado para desarrollo local. `runserver`, `DEBUG=True` y la clave demostrativa **no sirven para producción**. Una operación institucional requeriría HTTPS, configuración segura, backups, políticas de privacidad, controles de infraestructura y revisión de seguridad.
- **Negocio:** no se han demostrado ahorros, disposición a pagar, mejoras educativas ni interoperabilidad con plataformas institucionales.

No subir a Git `.venv/`, `db.sqlite3`, `.env`, documentos privados ni credenciales. Los ejemplos incluidos son ficticios.

## Estructura y documentación

```text
academia/                Modelos, servicios, parser, permisos y pruebas
config/                  Configuración Django
examples/                DOCX ficticios de prueba
templates/ y static/     Interfaz y estilos
scripts/                 Comprobaciones del procesador
docs/                    Producto, arquitectura, UX, pruebas y referencias
.github/workflows/ci.yml Integración continua
manage.py                Comandos del proyecto
```

| Documento | Contenido |
|---|---|
| [Producto y negocio](docs/PRODUCTO.md) | Propuesta, mercado, competencia e hipótesis por validar |
| [Arquitectura y datos](docs/ARQUITECTURA.md) | Componentes, modelo persistente, permisos y decisiones técnicas |
| [Experiencia de usuario](docs/EXPERIENCIA_DE_USUARIO.md) | Interacciones, identidad visual y restricciones de usabilidad |
| [Pruebas y aceptación](docs/PRUEBAS.md) | Criterios, escenarios, cobertura y evidencias |
| [Referencias](docs/REFERENCIAS.md) | Documentación técnica y fuentes de contexto |
| [Contribuciones](CONTRIBUTING.md) | Instalación colaborativa, ramas, revisiones y calidad |

## Autoría, trazabilidad y uso de IA

El prototipo inicial se elaboró con **asistencia sustancial de ChatGPT** en definición, diseño, implementación y documentación. El equipo es responsable de revisar, probar, comprender y corregir el software. Las contribuciones se documentan mediante el historial de Git, Issues y Pull Requests. No se atribuyen como trabajo humano independiente tareas producidas con IA.

Este repositorio contiene código de un **proyecto académico experimental**, no una aplicación institucional certificada.
