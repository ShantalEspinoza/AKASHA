# AKASHA 0.3.0 — Flujo institucional de Inteligencia de Oferta

## Alcance entregado

1. Importación institucional mediante CSV agregado UTF-8; no se muestra la descarga de cortes ficticios en el sitio. Se conserva la plantilla vacía.
2. Visualización de cargas anteriores, hallazgos por capacidad y comparación de cortes del mismo período.
3. Simulación de escenarios, con registro de grupos retenidos y declaraciones sobre horarios, contratos, continuidad e infraestructura.
4. Nuevo flujo de revisión: accesible desde el detalle de una carga y desde cada evaluación.
5. Configuración de umbrales de ocupación propios de la institución, inicialmente 60 % como señal baja y 95 % como límite alto.
6. Registro de *referencias* de evidencia (no adjuntos): tipo, identificador interno, descripción, creador, revisor y fecha.
7. Dictamen reproducible que distingue capacidad, ocupación, declaraciones y referencias administrativas revisadas.
8. Decisiones humanas de continuar, solicitar ajustes, descartar o validar preliminarmente para planificación, con fundamento obligatorio y una copia del dictamen vigente.
9. Historial append-only y exportación CSV con neutralización de fórmulas de hojas de cálculo.
10. Pruebas nuevas de control de acceso, separación institucional, condiciones pendientes, trazabilidad, seguridad de exportación y rutas HTTP.

## Flujo de un responsable académico

1. Desde `oferta/`, descarga la **plantilla vacía**, completa **solo información agregada autorizada** e importa el CSV.
2. Abre la carga. Analiza cada asignatura y usa «Estudiar alternativas» para formular escenarios.
3. En «Simular» registra los grupos seleccionados y declara las condiciones de horarios, docentes/contratos, continuidad e infraestructura. La declaración «Revisado» **no constituye prueba**.
4. Desde «Revisión y decisiones», abre la evaluación y registra una referencia verificable para cada condición.
5. Una persona autorizada revisa fuera de AKASHA el documento/registro original y marca la referencia como revisada. La marca registra responsable y fecha, pero no verifica criptográficamente su autenticidad.
6. El sistema calcula si el escenario satisface capacidad agregada, límite de ocupación, cuatro declaraciones y cuatro referencias revisadas. Si no, indica los motivos que bloquean la validación preliminar.
7. El coordinador puede solicitar ajustes, continuar la revisión o descartar en cualquier estado. Solo cuando no hay bloqueos puede validar **preliminarmente para planificación**. Esto **no aprueba automáticamente una decisión oficial**.
8. Exporta el historial de decisiones de una carga desde «Revisión y decisiones».

## Modelo de datos agregado

- `PoliticaOferta`: umbrales de revisión por institución.
- `EvidenciaOferta`: referencia de respaldo de una evaluación y revisión administrativa.
- `DecisionOferta`: decisión humana inmutable y snapshot JSON de las restricciones observadas.
- Las cargas y grupos anteriores se conservan sin alteraciones.
- Migración `oferta.0003_oferta_workflow`, sin eliminación de columnas anteriores.

## Seguridad y límites

- Acceso limitado a coordinadores autenticados; cada carga debe pertenecer a su institución.
- Se exige CSRF en formularios y POST para las acciones de escritura.
- No introducir nombres, teléfonos, códigos personales ni datos individuales en campos CSV, referencias o justificaciones.
- Las verificaciones humanas son DECLARACIONES DE REVISIÓN, no integración con calendarios, sistemas de personal, inventario de aulas o gestores documentales. La capacidad agregada no prueba compatibilidad de horarios o distribución real de estudiantes.
- Umbrales configurables para revisión: no deben confundirse con normativa de matrícula o una política aprobada.
- El historial guarda la evaluación vigente cuando se registró cada decisión; cambios futuros de umbrales no alteran ese registro.
- Este paquete no configura infraestructura productiva, multitenancy a nivel físico ni integraciones oficiales, y no es un ERP académico finalizado.

## Instalación segura

El paquete tiene `actualizar.ps1` y la carpeta `files/`. El actualizador compara hashes de 8 archivos existentes contra AKASHA 0.2.2, exige que los nuevos no existan, respalda archivos y `db.sqlite3`, y copia únicamente los archivos listados. No toca `experiments/quality-assistant`, `.env`, `.git` ni datos académicos ya almacenados.

En PowerShell, dentro del proyecto y con el servidor detenido:

```powershell
$raiz = (git rev-parse --show-toplevel).Trim()
$zip = Join-Path $env:USERPROFILE 'Downloads\AKASHA_Oferta_0_3_0.zip'
$temporal = Join-Path $env:TEMP ('akasha_030_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
Expand-Archive -LiteralPath $zip -DestinationPath $temporal
& (Join-Path $temporal 'actualizar.ps1') -ProjectRoot $raiz -Preview
# Solo si la vista previa termina correctamente:
& (Join-Path $temporal 'actualizar.ps1') -ProjectRoot $raiz
Set-Location $raiz
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test -v 1
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

**Importante:** esta versión *sí* incorpora una migración; ejecútala una sola vez después de instalar los archivos. No ejecutes el instalador dos veces. Respaldo de la base de datos: directorio `AKASHA_respaldo_antes_030_...` junto al proyecto. Para restaurar, detén el servidor y restaura el respaldo completo de código y base de datos; no se garantiza revertir automáticamente una migración tras una prueba fallida.

## Lista de verificación manual

- Login de coordinación; navegación a `http://127.0.0.1:8000/oferta/`.
- Únicamente se ofrece plantilla vacía, sin descargar cortes A/B en la interfaz.
- Importar CSV institucional de prueba autorizada; el detalle muestra los datos.
- Simular y guardar un escenario; comprobar que aparece en «Revisión y decisiones».
- Registrar referencias para las cuatro condiciones, marcarlas revisadas y documentar decisión.
- Probar una decisión preliminar antes de documentar evidencia: debe rechazarla.
- Exportar el historial CSV; verificar que no se mezclan instituciones.
- Ejecutar pruebas automatizadas y confirmar que las cargas originales continúan.
