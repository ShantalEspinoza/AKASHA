# AKASHA 0.5.2 — Preparación del segundo parcial de Práctica Interna

Referencia: «2 Parcial(1).pdf», documento de evaluación con fecha impresa **12/12/2025**. Es una rúbrica de referencia, no prueba de la fecha del parcial actual.

## 1. Alcance demostrado del MVP

Segmento inicial sugerido: **coordinación académica** de una institución universitaria que revisa información agregada de oferta y necesita justificar alternativas. No afirmar que el segmento está validado hasta entrevistar a usuarios reales.

Hipótesis de valor (para comprobar, no hecho probado): «AKASHA permite a coordinación construir y justificar una propuesta de revisión de oferta a partir de un CSV agregado con mayor claridad que su procedimiento habitual».

Flujo funcional representativo:
1. Acceso con credenciales de prueba autorizadas.
2. Importar un CSV agregado autorizado o un archivo sintético preparado exclusivamente para la demo (etiquetado explícitamente).
3. Consultar grupos, capacidad, ocupación y costos estimados.
4. Registrar un escenario con explicación de restricciones.
5. Registrar aulas y recursos docentes; proponer franjas semanales cuando corresponda.
6. Consultar viabilidad y adjuntar referencias de evidencia **sin datos personales**.
7. Registrar una **decisión humana preliminar** y exportar el registro.
8. Recoger valoración desde el detalle de la carga y revisar los indicadores internos en `/oferta/validacion/`.

ATENCIÓN: Registrar una decisión no equivale a asignar aula real, validar contratos ni aprobar la oferta oficial.

## 2. Guion de demo sugerido (10–12 min)

| Minutos | Demostración | Evidencia |
|---|---|---|
| 0–1 | Problema y segmento | Hipótesis elegida |
| 1–2 | Historia de usuario | Caso de uso y resultado esperado |
| 2–4 | Acceso, importación y análisis | Registro de carga y datos de origen |
| 4–7 | Escenario, restricciones y recursos | Escenario guardado y revisión de viabilidad |
| 7–9 | Evidencia y decisión | Historial de decisiones + CSV |
| 9–10 | Feedback interno + métricas | Formulario y tablero de validación |
| 10–12 | Operación, versión y siguientes pruebas | URL/reproducibilidad, git commit/tag, métricas |

Evita presentar una demo sintética como validación de usuarios reales.

## 3. Instrumento de prueba con usuarios

Recomendación del PDF: 5–10 usuarios o 10–20 respuestas, según el método; esto no equivale a un requisito universal de tamaño muestral.

Selecciona participantes que se parezcan al segmento objetivo. Solicita permiso para registrar respuestas y no recolectes información identificable o institucional sensible. La entrevista puede realizarse con un formulario externo; no des acceso administrativo de producción.

Tarea: «Con estos datos agregados, identifica una asignatura que merece revisión, construye una alternativa y documenta una decisión justificable».

Preguntas recomendadas:
1. ¿Pudiste terminar la tarea sin ayuda? (sí/no/parcialmente)
2. ¿Cuántos minutos necesitaste desde el inicio hasta registrar la decisión?
3. ¿En qué paso apareció tu primera dificultad?
4. Del 1 al 5, ¿qué tan clara fue la información de ocupación y costos?
5. Del 1 al 5, ¿qué tan útil te resultó el flujo para justificar una decisión?
6. ¿Qué restricción académica real no estaba representada?
7. ¿Confiarías en la conclusión sin revisar otras fuentes? ¿Por qué?
8. ¿Qué cambio priorizarías antes de usarlo en tu institución?

Usa la plantilla `docs/PLANTILLA_REGISTRO_PRUEBAS.csv` solo como hoja de captura: está vacía y no contiene resultados ficticios.

## 4. KPIs propuestos y criterios previos

Los umbrales siguientes son **objetivos propuestos**, no resultados obtenidos:

| Métrica | Cálculo | Objetivo propuesto |
|---|---|---|
| Éxito en tarea | Participantes que completan / participantes que intentan | ≥ 80 % |
| Tiempo mediano | Mediana de minutos a tarea completada | ≤ 8 min |
| Utilidad percibida | Promedio de notas 1–5 entre usuarios de prueba | ≥ 4/5 |
| Problemas críticos | Errores que impiden terminar el flujo | 0 |
| Intención de repetición | Participantes que dicen que lo usarían / participantes | ≥ 60 % |

No confundir el panel `/oferta/validacion/` con una herramienta de analítica de tráfico: **no registra visitas ni mide automáticamente los tiempos de tarea**. Los totales internos pueden incluir datos sintéticos. Mantener separado el estudio de usuarios reales.

## 5. Documento GTM + Feedback: estructura para 6–10 páginas

1. **Resumen ejecutivo (máx. media página):** MVP, segmento, hipótesis y aprendizaje real [PENDIENTE].
2. **Go-to-Market:** segmento justificado, propuesta de valor, posicionamiento, al menos dos canales y su razón; oferta inicial y precio tentativo; embudo visita → registro → uso → continuidad; 3–5 KPIs con éxito/fracaso.
3. **Ejecución de lanzamiento:** fecha real, canal, invitaciones o mensajes emitidos, capturas y resultados (no inventar).
4. **Feedback inicial:** método, muestra, 5 hallazgos, objeciones, fricciones y señales positivas; evidencias anonimizadas.
5. **Decisiones:** perseverar/ajustar/pivotar, cinco prioridades de backlog y próximo experimento (hipótesis, prueba, métrica).
6. **Anexo:** evidencia versión, ficha de demo, prompts de IA utilizados y decisiones de revisión humana.

Canales posibles (hipótesis): acercamiento dirigido a coordinadores de carrera, demostración con responsables de gestión académica. **No afirmar ejecución sin comprobantes.**

## 6. Evidencias que hay que reunir antes de la evaluación

- [ ] Cuenta de demostración funcional, sin credenciales personales ni accesos permanentes a producción.
- [ ] Demo grabada opcional solo como contingencia; demostración en vivo obligatoria.
- [ ] URL pública estable **o** instrucciones locales reproducibles (PowerShell + dependencias + datos de demo autorizados).
- [ ] Commit, tag/release, fecha y captura de versión (`git status`, `git log -1`, `git tag --list`).
- [ ] Capturas de flujo completo (importación, escenario, evidencia, decisión, exportación, feedback).
- [ ] Evidencia de dos canales GTM utilizados, fechas y resultados.
- [ ] Pruebas reales con consentimiento, instrumento, tiempos, hallazgos y registro de respuestas.
- [ ] PDF GTM de 6–10 páginas sin anexos + ficha técnica de una página.
- [ ] Anexo de uso de IA (prompts principales, qué se aceptó/modificó y por qué).

No escribir feedback inventado ni confundir las 117 pruebas de software esperadas con respuestas de participantes reales.
