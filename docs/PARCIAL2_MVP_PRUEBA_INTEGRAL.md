# AKASHA - Prueba integral de MVP para Parcial 2

**Versión objetivo:** 0.5.3 (incremento de pruebas sobre 0.5.2).  
**Base de la rúbrica:** documento «2 Parcial(1).pdf», encabezado con fecha 12/12/2025. Confirmar si el docente aplica esta misma rúbrica este semestre.

## 1. Qué es el MVP

Segmento *hipotético inicial*: coordinación académica universitaria con responsabilidad sobre revisión de programas y oferta. Debe corroborarse mediante entrevistas.  
Hipótesis a validar: «Con información agregada, coordinación puede justificar mejor una alternativa de oferta utilizando AKASHA que con su proceso previo».  
No equivale a prometer optimización automática ni implementación oficial de horarios.

## 2. Preparación de la demostración (no sustituye pruebas con personas)

- Mantener **Vista general** como panel documental, distinto de Inteligencia de oferta.
- Usar un usuario coordinador de demostración autorizado, sin credenciales personales en capturas/documentos públicos.
- Crear o usar una institución de demostración. No utilizar bases reales ni datos identificables.
- Cargar el CSV **sintético** almacenado en `docs/piloto/DATOS_SINTETICOS_SOLO_DEMO.csv` manualmente, **solo en entorno de demo**. Los ejemplos NO se publican en la página.
- En sesión limpia, activar grabación de pantalla opcional y guardar una captura por hito de la tarea.

## 3. Recorrido real que el evaluador puede repetir

| Paso | Acción | Evidencia | Criterio de aprobación |
|---|---|---|---|
| 1 | Abrir `/acceso/` e ingresar como coordinación | Captura acceso | Redirección a `/` |
| 2 | Acceder a `/oferta/` e importar CSV sintético | Captura de carga | Aparece carga nueva sin modificar otras |
| 3 | Abrir detalle de la carga | Captura de agregados | Inscritos, capacidad y costos calculados |
| 4 | Abrir escenario de PRO101 y conservar grupos A y B | Captura de comparación | Diferencias coherentes y no muta original |
| 5 | Registrar explicación de restricciones | Captura escenario guardado | Queda registro, no aprobación automática |
| 6 | Revisar `/oferta/cargas/<id>/flujo/` | Captura flujo | Hipótesis accesible |
| 7 | Registrar decisión «Continuar revisión» con justificación | Captura de decisión | Se registra decisión humana auditable |
| 8 | Descargar CSV de decisiones | Captura/archivo | Archivo contiene decisión y fecha |
| 9 | Valorar utilidad desde la carga; revisar `/oferta/validacion/` | Captura del registro y tablero | Se registra valoración interna, no «usuario real» |
| 10 | Mostrar commit/tag e instrucciones | Ficha técnica | Reproducción demostrable |

No incluir información sensible ni afirmar que un CSV sintético constituye un piloto de mercado. La aprobación preliminar exige comprobaciones de evidencias y planificación; el recorrido mínimo termina en **Continuar revisión**, una decisión humana válida.

## 4. Tests de regresión

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test oferta.tests.test_mvp_journey -v 2
.\.venv\Scripts\python.exe manage.py test -v 1
```

Las pruebas de Django crean una **base temporal de pruebas**. No son métricas de usuarios reales. El script `scripts/recolectar_evidencias_mvp.ps1` guarda salidas técnicas y no altera la base institucional.

## 5. Recoger feedback **real**

Aplicar la tarea a **5–10 participantes** como rango recomendado por la rúbrica (no inventar). Registrar voluntariamente respuestas anonimizadas en `docs/piloto/PRUEBAS_REALES_VACIO.csv`. No se requiere que conozcan el código. Las métricas se obtienen observando la tarea y conversando con el participante.

Variables: código anónimo, fecha, completó sí/no/parcial, duración, dificultad, utilidad, restricciones faltantes, cambio solicitado y consentimiento. Evitar nombres, correos, registros académicos y detalles identificables.

**No presentar el tablero de valoración interna como evidencia de usuarios externos.** Conservar separados los resultados de entrevistas y la telemetría administrativa del software.

## 6. Evidencias para el PDF de parcial (30 %)

La entrega GTM (6–10 páginas recomendadas) requiere: (1) resumen ejecutivo; (2) segmento, propuesta, posicionamiento, dos canales, oferta, embudo, KPIs; (3) lanzamiento ejecutado y capturas; (4) feedback con hallazgos **reales**; (5) decisión perseverar/ajustar/pivotar y backlog; (6) anexo de uso de IA. Ver `docs/piloto/ESQUELETO_GTM_Y_FEEDBACK.md`.

## 7. Recomendación de seguridad

`runserver 127.0.0.1:8000` sirve para demo local, no para producción. No se debe publicar `db.sqlite3` ni un servidor de desarrollo en Internet. La ficha técnica puede usar instrucciones reproducibles de ejecución local, como permite la rúbrica.
