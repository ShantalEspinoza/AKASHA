# Plan del informe de Práctica Interna — Segundo Parcial

**Este archivo es una guía de redacción basada en el índice compartido.** No incluye resultados que no se hayan comprobado. El texto debe adaptarse a la rúbrica vigente del docente Marcelo Bernardo Lopez De La Rosa; confirmar si «Cuerpo del Trabajo de Grado» forma parte de su formato o es un residuo de plantilla.

## Título de proyecto propuesto

**AKASHA: Prototipo de preparación y trazabilidad documental académica mediante extracción estructurada y validación configurable**.

## Resumen ejecutivo (redactar al final)

Debe indicar el problema elegido, objetivo técnico, público usuario, metodología, flujo funcional realmente ejecutado, criterios superados y límites. No usar «impacto demostrado» sin comparación de procesos y métricas.

## I. INTRODUCCIÓN

### Antecedentes — borrador inicial

Las universidades utilizan aplicaciones para la docencia, la administración académica y la conservación de documentación institucional. Esos sistemas pueden cumplir funciones distintas y contar con niveles diferentes de integración. La memoria académica de la Universidad Católica Boliviana correspondiente a 2024 describe el uso de un sistema institucional integrado, mientras que diagnósticos de otras universidades han documentado dificultades históricas de interoperabilidad y gestión de información. Estos antecedentes no permiten afirmar que todas las instituciones presenten un mismo problema tecnológico.

AKASHA surge como una propuesta de software orientada a estudiar la reutilización y la trazabilidad de información académica a lo largo de procesos documentales. Para el segundo parcial se delimita un flujo verificable: interpretar documentos Word con etiquetas conocidas, revisar sus campos, validar su presencia conforme a una política de prueba, registrar una versión y generar un nuevo documento.

**Citas a insertar según versión del informe:** Memoria UCB 2024; diagnóstico UMSS disponible en repositorio institucional; documentación de planes globales de UMSS. Ver `07_FUENTES_Y_LIBROS.md`.

### Descripción del problema u oportunidad — redacción honesta

La preparación de programas de asignatura puede implicar trasladar información entre documentos, formatos y sistemas de apoyo. No obstante, la magnitud, frecuencia y coste de ese trabajo no se han medido en la institución objeto de estudio. En consecuencia, este proyecto investiga **como hipótesis** la viabilidad de estructurar y verificar información documental sin exigir la sustitución del sistema académico existente.

### Justificación

**Justificación técnica:** se comprueba factibilidad de un pipeline determinista DOCX → datos → reglas → salida DOCX con persistencia y roles. **Justificación operativa (por validar):** posible reducción de duplicación y errores de formato. **Justificación institucional:** la propuesta no busca reemplazar LMS o SIS, sino ofrecer una capacidad complementaria adaptable.

### Delimitación

Entrada `.docx` con etiquetas explícitas; estructura delimitada a objetivo general, unidades y bibliografía; dos roles de demostración; SQLite local; validación de presencia de campos configurados; exportación DOCX ficticia; ninguna integración LMS, OCR ni clasificación por IA.

**Tabla recomendada 1:** Alcance incluido/excluido. **Figura recomendada 1:** Diagrama de contexto, no un diagrama decorativo.

## II. ESTUDIO DE DIAGNÓSTICO

Separar hechos, inferencias e hipótesis:

| Hallazgo | Fuente | Categoría | Lo que NO demuestra |
|---|---|---|---|
| Existen sistemas académicos y LMS integrados en ciertas instituciones | Memoria UCB 2024 | Documento institucional | No confirma que su operación carezca de fricciones |
| La elaboración de planes globales puede responder a guías universitarias | Documentación de UMSS | Norma/proceso | No confirma errores o tiempos de docentes |
| Algunas instituciones han documentado problemas históricos de interoperabilidad | Diagnósticos de casos universitarios | Estudio de caso | No describe a todas las universidades bolivianas |
| AKASHA reduce tiempo administrativo | **Pendiente de medir** | Hipótesis | No presentarlo como resultado |

**Figura útil:** AS-IS de un procedimiento **con evidencia real**; si solo se estudió un proceso ficticio, denominar «escenario de demostración», no «proceso actual de la UPB».

## III. BASES TEÓRICAS

Explicar únicamente lo que se usa: sistemas de información institucionales; reutilización de contenido; representación estructurada; procesamiento OOXML/DOCX; validación de datos; persistencia; versiones; transacciones; arquitectura monolítica modular; autenticación/autorización; usabilidad; diferencia entre aplicación web y SaaS. No introducir microservicios o IA como «base teórica implementada» si no se emplean.

**Tabla útil:** Concepto → aplicación concreta → fuente técnica. Evitar teoría copiada sin conexión con el sistema.

## IV. ESTUDIO DE ALTERNATIVAS

**Alternativas funcionales:** continuación manual con Word/plantillas; funciones LMS para reutilizar contenido; software de gestión de sílabos; AKASHA (prototipo). Comparar costes de adopción, compatibilidad, carga al docente, trazabilidad y capacidad de adaptación. No atribuir ausencia de características sin verificación.

**Alternativas técnicas:** Django + SQLite + templates; FastAPI + frontend separado + PostgreSQL; desarrollo sin backend con scripts DOCX. Comparar complejidad, velocidad de iteración, persistencia, roles y esfuerzo de mantenimiento. Justificar por qué Django resulta suficiente para este incremento.

**Tabla recomendada 2:** Matriz ponderada con criterios y pesos **definidos antes** de asignar puntuaciones. Si no hay evaluación cuantitativa legítima, usar comparación cualitativa.

## V. DISEÑO DE ARTEFACTO O SISTEMA

1. Alcance del incremento y escenario de prueba.
2. Actores y permisos (docente, coordinación).
3. Requisitos funcionales RF01–RF08 y no funcionales.
4. Historias de usuario, criterios de aceptación y límites.
5. Arquitectura lógica y decisiones ADR.
6. Modelo entidad-relación con restricciones (StarUML).
7. Diagrama de estados y secuencia de presentación/revisión.
8. Wireframes e identidad visual; justificación de heurísticas UX.
9. Estructura del repositorio, módulos implementados.
10. Ejecución, casos de prueba, pruebas fallidas y resultados.

**Figuras sugeridas:** arquitectura, ERD, secuencia y capturas del flujo end-to-end. No repetir el mismo diagrama bajo varios nombres.

**Tabla recomendada 3:** Requisito → criterio → prueba → evidencia → responsable. Cada elemento tiene vínculo a código o captura real.

## VI. EVALUACIÓN FINANCIERA COMPARADA

Confirmar si corresponde efectivamente al segundo parcial; no inventar ingresos. Comparar coste de implementar y operar el prototipo frente a alternativas, usando importes con fuente o supuestos explícitos. Para posible retorno institucional, incluir un modelo parametrizado con tiempo de docente/coordinación **medido en piloto**, no tarifas inventadas.

## VII. CONCLUSIONES

Responder a los objetivos con resultados de pruebas verificables. Declarar límites: DOCX etiquetado, plantilla ficticia, sin usuarios institucionales, sin evidencia de retorno financiero.

## VIII. RECOMENDACIONES

Priorizar: prueba con formato oficial autorizado; medición comparativa; mejora del parser; modelo de versiones y seguridad; evaluación de SaaS solo cuando se valide la necesidad.

## Bibliografía y anexos

Referencias APA 7: bibliografía académica, documentación oficial de Django, fuentes institucionales y libros de ingeniería usados como guías de diseño. Anexos: evidencia de pruebas, ejemplo DOCX, diccionario de datos, diagramas StarUML `.mdj`, historial Git, contribuciones por integrante y declaración de uso de IA conforme a la rúbrica.

**Nota importante:** solo después de ejecutar Django podemos agregar capturas reales y un número definitivo de pruebas aprobadas. No usar capturas simuladas como evidencia de ejecución.
