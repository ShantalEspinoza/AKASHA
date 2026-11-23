# Verificación y criterios de aceptación

**Versión funcional:** AKASHA 0.1 · **Registro documental:** 0.1.3. Los resultados de CI deben vincularse al commit exacto de cada entrega.

## Matriz de aceptación

| ID | Escenario | Resultado esperado | Prueba o evidencia |
|---|---|---|---|
| CA-01 | Importar DOCX etiquetado, editar una unidad, guardar y reabrir | Se conserva la edición | Flujo manual y `test_edit_form_prefills_imported_academic_data` |
| CA-02 | Presentar un borrador sin un campo obligatorio | Se informa el campo faltante y continúa en `draft` | `test_invalid_submission_preserves_draft` |
| CA-03 | Coordinación intenta consultar/editar un borrador | No puede acceder a su contenido; `404` para recurso privado | Tests de visibilidad y autorización |
| CA-04 | Reutilizar una versión histórica | Nueva versión independiente y origen sin cambios | `test_creation_and_independent_reuse` |
| CA-05 | Exportar una versión editada | DOCX descargable con datos actuales | `test_export_uses_document_in_memory` y revisión manual |
| CA-06 | Coordinación revisa una versión presentada | Se registra evento y cambia el estado | `test_review_records_audit_and_status` |

Los nombres de los tests son referencias al código. No todos los criterios cuentan todavía con una comprobación de usabilidad de extremo a extremo.

## Pruebas automatizadas

El repositorio ejecuta `manage.py test -v 2` mediante [GitHub Actions](https://github.com/ShantalEspinoza/AKASHA/actions) en cada push/PR a `main`.

En una ejecución inicial se registró **20/21** debido a que una prueba esperaba `403` para un borrador ya oculto por el selector, mientras el sistema respondió `404`. Se amplió la prueba para distinguir dos escenarios: borrador no visible (`404`) y versión presentada sin permiso de edición (`403`). El equipo informó que la siguiente ejecución completó **21/21 pruebas**. La evidencia vinculante es el resultado de la acción asociada al commit que se cite en la entrega; futuras ejecuciones pueden cambiar.

Para reproducir la suite:

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

La suite contiene pruebas del parser documental y del flujo de aplicación. Incluye casos de archivos inválidos, límites de paquete, autorización, persistencia, exportación, versiones y revisión.

## Registro de verificación manual

| Comprobación | Resultado observado | Alcance de la evidencia |
|---|---|---|
| Acceso de docente al panel | Pantalla cargada en `127.0.0.1:8000` | Navegador local |
| Importación de `programa_demo.docx` | Versión creada y apertura del editor | Documento ficticio con etiquetas |
| Precarga del formulario | Se detectó un fallo y se corrigió; campos visibles posteriormente | Regresión de inicialización de formulario |
| Persistencia de una nueva unidad | «Funciones y modularidad» permaneció al reabrir | Edición y recuperación SQLite |
| Exportación DOCX | El documento incluyó la cuarta unidad | Archivo de demostración |
| Presentación de una versión | Estado `Presentado` visible | Cambio de estado local |
| Revisión completa por coordinación | Sin captura de resultado final en la documentación | Pendiente de evidencia manual |
| Importación inválida desde navegador | Sin captura de rechazo en la documentación | Pendiente de evidencia manual |
| Control de borradores desde navegador | Cubierto por pruebas automatizadas; comprobación manual pendiente de adjuntar | No declarar auditoría de seguridad |

## Cobertura excluida

La suite no acredita resistencia a ataques, protección total de archivos, concurrencia de múltiples instituciones, interoperabilidad LMS, precisión en documentos arbitrarios ni reducción de costes operativos.

Las pruebas utilizan documentos ficticios; los resultados no demuestran cumplimiento normativo de ninguna universidad.

## Reproducibilidad de una entrega

La evidencia de una versión entregada debe indicar: commit completo, fecha, versión de Python/Django, sistema operativo, comando ejecutado, resultado de CI, documentación del caso válido y del caso inválido y limitaciones abiertas. Los aportes de cada integrante se reflejan mediante Issues y PR reales.

**Criterio de cierre:** una funcionalidad solo se considera terminada cuando sus condiciones de aceptación se cumplen, las pruebas relevantes pasan y no quedan defectos críticos sin documentar.
