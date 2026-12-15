# AKASHA 0.5.0 — Cobertura docente declarada por periodo

## Objetivo

Conectar el borrador de aulas/horarios de 0.4.0 con recursos docentes codificados y franjas semanales declaradas para un periodo de las cargas CSV. **El resultado es una simulación**: no comprueba contratos, faltas, feriados, vacaciones, ni disponibilidad del sistema académico oficial.

## Flujo verificable

1. Entrar como coordinador. Abrir **Inteligencia de Oferta → Recursos docentes** (`/oferta/docentes/`).
2. Registrar un código interno de recurso (sin nombre, CI, correo ni dato personal), por ejemplo `DOC-015`.
3. Declarar la disponibilidad semanal de dicho código para el mismo periodo de la carga (`2027-1`, si ese es el del CSV). No se permiten intervalos invertidos ni solapados del mismo recurso en el mismo periodo y día.
4. Abrir una carga → evaluación → **Planificar aulas y horarios**. Registrar franjas de aula para los grupos conservados.
5. En **Cobertura docente**, asignar un recurso a cada franja. Se comprueba que esté activo y que la disponibilidad declarada incluya toda la sesión. Se rechazan sesiones solapadas del mismo recurso en **la misma hipótesis**.
6. Comprobar el informe de cobertura; exportar el CSV del borrador, que incluye `periodo` y `docente_recurso`.
7. Retirar una disponibilidad o desactivar un recurso y volver a la evaluación: el informe se recalcula y advierte de la nueva incompatibilidad. Las asignaciones y declaraciones retiradas conservan historial con autor y fecha.
8. Al registrar una decisión, se guarda una fotografía del estado docente en `evaluation_snapshot.staff_plan`, sin modificar decisiones históricas.

## Aislamiento y comportamiento

- Listados, acciones y endpoints exigen coordinador y filtran por institución de la membresía.
- `RecursoDocenteOferta.code` es único por institución; el mismo código puede existir en dos instituciones sin compartir datos.
- Se registra quién crea, retira o declara; el histórico se conserva. Las bajas son lógicas y no borran registros vinculados.
- Una misma franja solo admite una asignación docente activa. Para cambiarla, retirar la asignación anterior y asignar otra.
- Las hipótesis son independientes y no se reservan recursos a través de ellas. Por tanto, **un informe sin cruces no demuestra disponibilidad real en toda la institución**.
- El sistema conserva la regla vigente de 0.4.0 para validar preliminarmente: viabilidad + planificación de aulas sin bloqueos, más revisión humana de evidencias. La cobertura docente añadida es informativa y auditable; todavía NO se convierte en un bloqueo automático para preservar las decisiones y pruebas existentes.

## No implementado todavía

- Identificación oficial del docente, autorizaciones de RR. HH. o contratos.
- Número total de horas de una asignatura, programación de todo el semestre, feriados, turnos excepcionales.
- Conflictos *entre hipótesis* o con calendarios del campus; cada evaluación es un borrador independiente.
- Integración con LMS/SIS/ERP; sincronización y importación incremental de horarios oficiales.
- Gobernanza institucional completa: auditoría de seguridad, protección de datos, control de acceso exhaustivo, backups probados, despliegue y monitoreo de producción.

## Verificaciones de la actualización

Después del instalador (código solamente):

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test -v 1
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Si hay fallo, guardar la salida y no forzar cambios ni restaurar solamente algunos archivos. La base de datos se respaldó antes de copiar el código. El instalador no ejecuta migraciones por sí mismo.

## Sobre HTTP 200 al subir CSV

Un POST que devuelve 200 en `/oferta/` indica que la vista volvió a renderizar el formulario. Es compatible con un error de validación (por ejemplo UTF-8, encabezados, archivo vacío) o con una solicitud sin archivo; no demuestra una importación exitosa. Una carga exitosa redirige con 302 a `/oferta/cargas/<id>/`. Revisar los mensajes del formulario antes de concluir que algo falla.
