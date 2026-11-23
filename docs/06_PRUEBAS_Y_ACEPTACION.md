# Requisitos, criterios de aceptación y evidencia

## Matriz funcional inicial

| RF | Capacidad implementada en el código | Criterio de aceptación verificable |
|---|---|---|
| RF01 | Autenticación | Usuario no autenticado es redirigido a acceso |
| RF02 | Importación DOCX | Archivo válido con etiquetas crea borrador y muestra datos reconocidos |
| RF03 | Rechazo de archivos inválidos | Archivo no DOCX o excesivo se rechaza con mensaje |
| RF04 | Edición humana | Docente modifica campos de un borrador y persisten en DB |
| RF05 | Validación configurable | Presentación incompleta deja el estado en borrador e informa campos faltantes |
| RF06 | Presentación | Datos completos cambian a Presentado con fecha y política aplicada |
| RF07 | Revisión de coordinación | Solo coordinación puede registrar Conforme / Con observaciones, con historial |
| RF08 | Reutilización | Nueva versión independiente conserva referencia a la anterior, sin sobrescribirla |
| RF09 | Exportación | Descarga un DOCX generado en memoria con datos de la versión |
| RF10 | Aislamiento | Docente no puede consultar registros de otra institución ni modificar los de otros |

## Escenario de demostración

1. `seed_demo`: se crean institución ficticia, política y dos cuentas con contraseñas aleatorias.
2. Docente importa `programa_incompleto.docx`.
3. En pantalla se observa falta de bibliografía; presentar es rechazado.
4. Docente agrega bibliografía en editor; presenta.
5. Coordinación revisa el documento y registra observación.
6. Docente reutiliza la versión para crear V2, actualiza una unidad y vuelve a presentar.
7. La V1 conserva su contenido y estado; se exporta V2 a DOCX.

## Evidencia que SÍ se verificó durante generación

- `python -m unittest academia.tests.test_parser -v`: **8 pruebas aprobadas** de extracción/validación. Incluyen casos válidos y límites.
- `python -m scripts.check_parser`: extracción del ejemplo, tres unidades y cero campos pendientes.
- `python -m compileall -q .`: sintaxis Python correcta para archivos compilables.

## Evidencia que todavía DEBE verificarse en tu computadora

- `python manage.py migrate`, `python manage.py test -v 2`, `python manage.py check` y `makemigrations --check`.
- Flujo de navegación real en navegador y revisión de interfaz a distintos tamaños.
- Exportación y visualización del DOCX producido desde la interfaz.
- Auditoría de accesibilidad/contraste y prueba con usuarios reales.

**Causa:** en el entorno de empaquetado no fue posible descargar Django por falta de acceso a PyPI; se preparó el código y las pruebas Django, pero no se ejecutaron sus integraciones. No atribuirles resultado sin ejecutarlas.

## Límites de los casos de prueba

- No prueban concurrencia real multiusuario ni alta disponibilidad.
- No prueban procesamiento de documentos institucionales reales.
- No prueban rentabilidad, ahorro de tiempo, mejora educativa o compatibilidad LMS.
- `ReviewEvent` registra controles documentales, **no** una acreditación oficial.

## Definición de terminado (DoD)

Una historia solo está terminada cuando tiene: criterio verificable; implementación revisada; pruebas exitosas; mensaje de error legible; permiso adecuado; actualización de documentación; commit y PR identificables. Si no pasa los tests en el entorno de destino, se considera pendiente.
