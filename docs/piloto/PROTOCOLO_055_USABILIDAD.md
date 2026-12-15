# AKASHA 0.5.5 — Prueba breve de usabilidad (participantes reales)

## Propósito
Evaluar si una persona puede entender los indicadores, interpretar restricciones y localizar la acción siguiente **sin ayuda del desarrollador**. No evaluar la exactitud académica de una decisión real usando datos ficticios.

**Tipo de prueba:** moderada, exploratoria, con tareas sobre datos agregados sintéticos. **Participantes sugeridos:** 5 personas voluntarias, priorizando perfiles cercanos a coordinación o administración académica; registrar el perfil sin nombre. La autoevaluación realizada por quien desarrolla AKASHA se guarda por separado y no cuenta como participante externo.

## Antes de cada sesión (2 minutos)
- Utilizar una cuenta de demostración sin información personal ni derechos sobre datos reales.
- Preparar el caso PRO101 con 3 grupos, 30 estudiantes y 54 plazas. No cargar documentos institucionales auténticos.
- Explicar: «Estamos evaluando la interfaz, no tus conocimientos. Puedes abandonar la prueba en cualquier momento. ¿Aceptas participar y que anotemos respuestas anónimas?» Registrar `si` o `no`; si no acepta, no continuar.
- No grabar pantalla, voz ni nombres sin consentimiento separado. No solicitar contraseñas ni usar datos académicos identificables.
- Para una prueba presencial basta un navegador abierto en el **mismo equipo**. `127.0.0.1` no es una dirección pública: no enviar a otras personas ese enlace como si funcionara desde sus equipos.

## Tareas observadas (máximo 10–15 minutos)
1. **Encontrar un dato**. Abrir una carga y decir cuántas plazas hay y qué porcentaje de ocupación aparece.
2. **Interpretar una alternativa**. Abrir un escenario de PRO101 de dos grupos; explicar si 36 plazas implican que se puede cerrar automáticamente el tercer grupo. Resultado esperado: **no**, porque faltan restricciones académicas verificadas.
3. **Ubicar la decisión**. Encontrar la sección de decisión y describir qué información necesitaría antes de aprobar una modificación. **No guardar nuevas decisiones** en una sesión de observación; no es necesario alterar el historial.

**Regla de moderación:** dar solo la consigna, observar, permitir que el usuario explore y contabilizar cada ayuda verbal. No dictar botones durante la prueba. Si se bloquea, ofrecer una ayuda breve y anotarla.

## Preguntas finales (2 minutos)
- ¿Completaste las tareas? (sí/parcial/no); el observador también registra el resultado objetivo.
- Del 1 al 5, ¿qué tan fácil resultó navegar?
- Del 1 al 5, ¿qué tan claros fueron los resultados y restricciones?
- ¿Qué fue confuso? (comentario breve, sin datos personales).

## Registro y análisis
Completar `REGISTRO_055_PRUEBAS.csv`, **una fila por tarea y participante**. No rellenar campos con valores imaginados. Los tiempos y ayudas se registran observacionalmente, no se deducen de respuestas.

Resumen final: número de participantes únicos, tareas logradas/intentadas, ayudas por tarea, mediana del tiempo de resolución y distribución de facilidad/claridad. En una muestra pequeña los valores son descriptivos, no una prueba estadística ni una afirmación de impacto causal.

**Criterios orientativos definidos antes de probar:** al menos 4/5 participantes logran localizar la decisión; mediana de claridad ≥4/5; documentar todos los bloqueos que requieran ayuda. Si no se alcanzan, priorizar la dificultad observada en el siguiente incremento.

## Estado de evidencia
- **Verificado:** 131 pruebas de software aprobadas en la máquina de desarrollo para AKASHA 0.5.4, según salida compartida. El incremento 0.5.5 requiere ejecutar nuevamente la suite.
- **Autoevaluación previa:** tarea completada; facilidad 4/5; comprensión parcial; 0.5.4 mejoró parcialmente y aún tenía exceso de texto.
- **Pendiente:** pruebas con personas distintas a la desarrolladora, métricas reales, decisión de producto basada en esos resultados.
