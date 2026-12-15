# AKASHA — Academic Operations

**MVP académico · versión 0.5.5**  
Shantal Espinoza · André Zubieta  
Práctica Interna · Universidad Privada Boliviana · 2026

AKASHA es una aplicación Django de apoyo a operaciones académicas. Permite preparar y revisar programas de asignatura, preservar sus versiones y analizar alternativas de oferta académica con restricciones y decisiones humanas documentadas.

## Qué contiene

- **Gestión documental:** importación de Word estructurado, revisión humana, validación de campos y control de versiones.
- **Inteligencia de Oferta:** importación de oferta académica desde CSV, indicadores de capacidad y ocupación, escenarios, restricciones, referencias de evidencia, planificación preliminar de recursos y decisión humana.
- **Validación:** pruebas automatizadas Django, comprobaciones de esquema y registro interno de valoraciones.

El producto es un **MVP local**, no un LMS, un SaaS publicado ni un sistema de decisión académica automática.

## Ejecutar en Windows

Abrir PowerShell en la carpeta que contiene `manage.py`:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir http://127.0.0.1:8000/. `seed_demo` genera credenciales **aleatorias** para `docente_demo` y `coordinacion_demo`: conservarlas de manera privada. No se incluyen contraseñas en GitHub.

## Demo reproducible

- Documentos de prueba: `examples/programa_demo.docx` y `examples/programa_incompleto.docx`.
- Oferta sintética: `examples/oferta_demo_2027_1.csv`.
- Ficha, guion, informe y pasos: `docs/entrega_parcial2/`.

El caso PRO101 contiene 30 estudiantes y 54 plazas en tres grupos. Una reorganización a dos grupos con 36 plazas no es automáticamente viable: faltan comprobaciones de horarios, docentes, aulas y continuidad.

## Verificación

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test -v 1
```

No publicar `.env`, `db.sqlite3`, `.venv/`, archivos institucionales ni información personal. El servidor `runserver` es exclusivamente de desarrollo.

## Estado de validación

Se completó una revisión interna con escenarios y decisiones académicas. La experiencia de uso de 0.5.4 se valoró como parcialmente mejorada; 0.5.5 reduce la carga visual. Se reportaron usos informales por terceros, todavía sin datos individuales verificados. No se presentan como validación comercial.

## Documentación

Revisar el informe `docs/entrega_parcial2/AKASHA_Parcial2_GTM_Feedback.pdf` y la ficha técnica para la demo local. El formulario de gestión de sílabos está en [Google Forms](https://docs.google.com/forms/d/1YkyU9gdIR4aO3-thHYO4Q8EVRLB-TCdYNIh_2WdJq9M/viewform).
