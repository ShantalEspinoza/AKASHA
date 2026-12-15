# AKASHA 0.4.0 — Planificación preliminar de aulas y horarios

## Objetivo y estado

Este incremento conecta los escenarios de Inteligencia de Oferta (0.3.0) con un **catálogo institucional de aulas** y un **borrador semanal de franjas**. Los recursos se registran por institución y los grupos provienen de una carga CSV previa. Es una simulación manual verificable, **no una reserva de aulas ni una integración con los calendarios oficiales, RR. HH. o el LMS**.

## Funciones incorporadas

1. Catálogo de aulas con identificador interno, capacidad, descripción y estado activo, separado por institución.
2. Alta controlada de recursos: código de 2 a 24 caracteres alfanuméricos (`.`, `-`, `_`), capacidad positiva y código único por institución.
3. Desactivación sin borrar las propuestas históricas.
4. Franjas semanales para cada grupo conservado en una evaluación: lunes a domingo, hora inicial/final y aula de la institución.
5. Prevención de cruce de aulas o grupos **dentro de la misma evaluación**, horarios inválidos, aulas insuficientes y recursos desactivados.
6. Control de cobertura: cada grupo retenido debe tener como mínimo una franja sin conflicto; esto **no confirma que se cubra toda la carga horaria académica**.
7. Retiro de franjas con autor y fecha, sin destruir registros anteriores.
8. Exportación CSV de franjas activas con marcador `BORRADOR NO RESERVA`.
9. Registro del estado del borrador al momento de decidir: se incorpora en `DecisionOferta.evaluation_snapshot` como `room_plan`.
10. La validación **preliminar** de escenarios nuevos con grupos identificados exige tanto evidencia revisada del flujo 0.3.0 como un borrador sin bloqueos. No crea reservas, grupos, horarios oficiales ni aprobación final.

## Flujo completo

1. Inicia sesión con rol de coordinación. En `/oferta/`, utiliza la plantilla CSV vacía para importar datos agregados autorizados; los ejemplos ficticios no están enlazados en la interfaz.
2. Abre una carga y selecciona una asignatura. En «Explorar escenarios», crea una hipótesis indicando qué grupos permanecerían abiertos, capacidad y declaraciones de restricciones.
3. En `/oferta/aulas/`, registra códigos de las aulas de tu institución con capacidades **verificadas externamente**.
4. Desde el escenario abre «Planificar aulas y horarios». Propón al menos una franja por grupo retenido. El sistema comprueba códigos, capacidad física declarada y cruces **en el propio borrador**.
5. Si aparecen condiciones pendientes, añade franjas o retira las incompatibles, dejando constancia de la cancelación.
6. Regresa a «Evaluación» y aporta las cuatro categorías de evidencias que ya existían: horarios, contratos, continuidad e infraestructura. Una persona autorizada registra qué referencias consultó.
7. El coordinador emite una decisión con fundamento. Solo se habilita «Validar preliminarmente para planificación» cuando las condiciones registradas en el sistema se satisfacen. Las opciones «Continuar revisión», «Solicitar ajustes» y «Descartar hipótesis» siguen disponibles aun con bloqueos.
8. Exporta las decisiones y las franjas del borrador si necesitas revisarlas en una reunión. Son documentos para revisión humana, nunca programación académica oficial.

## Alcance y límites de seguridad

- Los coordinadores solo pueden ver aulas y evaluaciones de su institución. Docentes sin el rol apropiado reciben acceso denegado. La validación de pertenencia se repite en el servidor.
- Las altas, desactivaciones y cancelaciones requieren POST + CSRF. Los intervalos terminan **antes** de la siguiente franja para no contar como solape (09:00–10:00 y 10:00–11:00 son compatibles).
- La compatibilidad de un grupo con un aula se compara con inscritos del CSV, no con necesidades de accesibilidad, equipos especializados, aforo regulatorio ni cupos oficiales.
- Las franjas de distintas hipótesis **no** se bloquean entre sí: son alternativas que se comparan, no solicitudes reservadas. Los conflictos del calendario real pueden existir y **deben verificarse externamente**.
- **No se ha implementado** validación de disponibilidad docente, horas semanales obligatorias, periodos con fechas específicas, feriados, restricciones por sede, reservas simultáneas multiusuario ni integración con SIS/LMS.
- Los registros de decisiones históricos no se reescriben cuando cambia el catálogo de aulas o se retira una franja. El snapshot de decisión conserva el estado evaluado en aquel momento.
- El historial de franjas retiradas conserva el autor, la fecha y los datos de la propuesta; el catálogo solo permite desactivar, no eliminar recursos.
- Las muestras de prueba de `static/examples/` se retiran del servidor local: no constituyen datos institucionales. La plantilla vacía continúa disponible para la importación profesional.
- Para producción se requiere gestión centralizada de identidades, política de backups, permisos auditados, despliegue seguro, revisión de normativa y pruebas de concurrencia en una base transaccional adecuada. SQLite se utiliza en el piloto local.

## Instalación segura

Paquete incremental desde AKASHA **0.3.0 + Hotfix 01**. Este ZIP contiene 8 reemplazos y 7 archivos nuevos, y retira con respaldo 3 CSV ficticios de `static/examples/` que todavía podían abrirse por URL directa. La plantilla CSV vacía se conserva. Los archivos de `examples/` fuera de `static` siguen disponibles para desarrollo y pruebas. El instalador comprueba hashes de versiones anteriores y del paquete, el estado de Git y la migración 0003. Si algún archivo no coincide, **aborta sin tocar nada**.

Desde la raíz del proyecto en PowerShell 5.1 o 7, con servidor detenido:

```powershell
$raiz = (git rev-parse --show-toplevel).Trim()
$zip = Join-Path $env:USERPROFILE 'Downloads\AKASHA_Oferta_0_4_0.zip'
$temporal = Join-Path $env:TEMP ('akasha_040_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
Expand-Archive -LiteralPath $zip -DestinationPath $temporal
& (Join-Path $temporal 'actualizar.ps1') -ProjectRoot $raiz -Preview
# Solo si no hay errores:
& (Join-Path $temporal 'actualizar.ps1') -ProjectRoot $raiz
```

Después, en el proyecto:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test -v 1
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Este incremento incorpora `oferta.0004_aulas_propuestas`; requiere `migrate` **solo después** de instalar los archivos. No se debe ejecutar `makemigrations` para generar una migración diferente.

## Recuperación

El instalador guarda archivos reemplazados y `db.sqlite3`, si existe, en `AKASHA_respaldo_antes_040_<fecha>` junto al repositorio. El script revierte **solo errores de copia**. Tras ejecutar migraciones o introducir datos, detener Django y restaurar el estado completo (código y base) requiere una intervención coordinada, nunca restaurar solo una parte. No sobrescribir una base productiva sin respaldo adicional verificado.

## Pruebas añadidas

`oferta/tests/test_room_planning.py` cubre creación y validación de aulas, aislamiento institucional, roles, solapes de aula/grupo, franjas contiguas, capacidad, referencias de grupos, desactivación, cancelación auditable, exportación, captura de decisión y bloqueo preliminar.

Para ejecutar solo estas pruebas:

```powershell
.\.venv\Scripts\python.exe manage.py test oferta.tests.test_room_planning -v 2
```

La compilación y verificaciones estáticas se realizaron al preparar el paquete; **las pruebas Django deben ejecutarse en la instalación local**. No se garantiza funcionamiento productivo ni integración oficial.
