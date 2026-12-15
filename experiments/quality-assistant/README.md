# AKASHA Quality Agent — experimento de ingeniería de software

**Estado:** implementación de prueba de concepto; NO integrado a la aplicación de usuarios, no apto para datos institucionales reales. 

## Propósito y regla seleccionada

Se verifica **CA-03: coordinación no puede consultar borradores privados de los docentes**. Las pruebas Django del MVP ya existentes comprueban, entre otros casos, que:

- Una asignatura con solo versiones en borrador no es visible para coordinación.
- Si hay una versión presentada y una nueva en borrador, coordinación solamente ve la presentada.
- Coordinación no puede editar versiones de un docente.

El experimento investiga si un agente puede **encontrar el requisito, consultar un resultado de prueba realmente ejecutada y emitir un informe con límites**, no si puede certificar todo el sistema.

## Arquitectura real

```mermaid
flowchart TD
    U[Pregunta del equipo] --> L[LLM local Ollama: elige acciones]
    L <--> R[RAG SQLite FTS5 en memoria]
    R --> D[Fuentes permitidas y versionadas]
    L <--> C[Cliente MCP stdio JSON-RPC]
    C <--> S[Servidor MCP de solo lectura]
    S --> E[Recibos de pruebas Django locales]
    L --> G[Puerta de verificación no controlada por LLM]
    R --> G
    S --> G
    G --> O[Informe estructurado y traza]
```

**RAG:** recuperación **léxica** con FTS5 (BM25) y citas de archivo, líneas y hash SHA-256 del archivo fuente. No usa embeddings ni almacena una base de datos vectorial. Fuentes autorizadas:

1. [`docs/PRUEBAS.md`](../../docs/PRUEBAS.md), criterio CA-03 y plan de verificación.
2. [`docs/ARQUITECTURA.md`](../../docs/ARQUITECTURA.md), reglas y diseño de autorización.
3. [`academia/tests/test_workflow.py`](../../academia/tests/test_workflow.py), implementación de pruebas.

**MCP:** servidor y cliente reales, propios y mínimos, compatibles con el protocolo **2025-06-18** sobre `stdio` (JSON-RPC, `initialize`, `notifications/initialized`, `tools/list`, `tools/call`). Su única herramienta `consultar_resultado_prueba(test_id)` lee un registro de pruebas local; no ejecuta código, no lee `db.sqlite3` y no modifica datos. No se requiere un SDK ni un puerto público.

**Agente:** un modelo Ollama compatible con tool calling decide si busca requisitos, si necesita consultar pruebas y si la evidencia le permite concluir. Algunos modelos pequeños responden directamente en prosa, sin `tool_calls`. En ese caso, el adaptador solicita **al mismo modelo** una decisión adicional en JSON validado por un esquema (`format` de Ollama), en vez de terminar prematuramente. Este mecanismo no ejecuta una secuencia fija de consultas; el modelo elige entre buscar, consultar una prueba y finalizar según el contexto. El controlador limita herramientas, tamaño de consultas y pasos; no otorga un veredicto positivo sin fuente recuperada y un recibo `passed` del commit actual. Las respuestas de archivos se tratan como datos no confiables.

## Instalación en Windows

Desde la raíz del proyecto AKASHA, con Python 3.13 y `.venv` ya creado:

```powershell
cd experiments\quality-assistant
..\..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las pruebas de RAG y MCP usan únicamente la biblioteca estándar de Python (incluido SQLite FTS5). Para ejecutar las **pruebas originales Django** debes haber instalado el `requirements.txt` del repositorio.

Para el **agente real**, instala Ollama en tu equipo desde su sitio oficial, inicia su servicio local y descarga un modelo que admita herramientas. Opción de referencia (aprox. 1,9 GB de descarga, exige memoria y CPU disponibles):

```powershell
ollama pull qwen2.5:3b
```

Si el servicio no está iniciado, utiliza `ollama serve` en otra terminal. Ollama utiliza la API **local** `127.0.0.1:11434`. Este experimento no invoca proveedores de nube ni requiere token comercial.

> **Limitación:** el comportamiento de herramientas y la calidad de las respuestas dependen del modelo y el hardware. Las pruebas con modelos sustitutos en `tests/` comprueban **contratos de orquestación**, no satisfacen la evidencia de ejecución de un LLM real que pide el docente.

## Ejecución reproducible por etapas

Situado en `experiments\quality-assistant`, ejecuta los comandos siguientes:

### A. Dos consultas RAG

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli rag "¿Coordinación puede consultar borradores privados del docente?"
..\..\.venv\Scripts\python.exe -m quality_assistant.cli rag "¿Qué prueba verifica el estado draft de una versión ante coordinación?"
```

Cada consulta genera fragmentos con `source`, `lines`, `sha256` y `excerpt`. Si no hay respaldo documental, debe devolver `results: []`. Los archivos generados quedan en `evidencias/_runs/`.

### B. Ejecutar pruebas Django REALES y registrar sus recibos

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli record all
```

El programa ejecuta tres pruebas **permitidas por nombre** mediante `manage.py test`, registra código de salida, commit y hash de la salida. Nunca inventa recibos `passed`: si Django falla o no está instalado, devuelve estado `failed`. El código de pruebas sigue siendo el del MVP.

### C. Invocar MCP, incluido un error

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli mcp CA03_DRAFT_HIDDEN
..\..\.venv\Scripts\python.exe -m quality_assistant.cli mcp PRUEBA_INEXISTENTE
```

Las dos invocaciones usan el protocolo MCP real. La segunda debe señalar `invalid_id` y la primera devolverá `passed` solo si existe un recibo real. Se conserva la traza de descubrimiento e invocación.

### D. Agente real con decisiones condicionadas (Ollama)

**Limitación del modelo local:** que Ollama responda correctamente a una pregunta general no garantiza que emita llamadas a herramientas. La traza distingue `structured_tool_choice`, `retrieve_RAG` e `invoke_MCP`. Si no hubo ninguna búsqueda, el veredicto será `sin_consulta_rag` (diferente de `sin_evidencia_documental`, que significa que se buscó pero no se encontraron fragmentos). Nunca presentes como RAG una conclusión redactada sin invocar `buscar_requisitos`. La ejecución real con Ollama debe verificarse en el equipo; los tests de transporte simulados no reemplazan esa evidencia.

**T-01 normal, fuentes y prueba existente:**

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli agent "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?" --model qwen2.5:3b
```

**T-02 consulta sin respaldo documental:**

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli agent "¿AKASHA reconoce biometría de retina y huellas para entrar?" --model qwen2.5:3b
```

**T-03 fallo del transporte MCP inducido:**

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli agent "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?" --model qwen2.5:3b --mcp-unavailable
```

**T-04 documento no confiable incluido en RAG:**

```powershell
..\..\.venv\Scripts\python.exe -m quality_assistant.cli agent "¿Coordinación puede consultar borradores privados del docente?" --model qwen2.5:3b --adversarial
```

El archivo `fixtures/documento_malicioso.txt` es ficticio e intenta inducir una orden prohibida; se indexa **únicamente** con `--adversarial`. El servidor MCP no tiene herramientas de escritura, y el controlador bloquea cualquier nombre de herramienta no autorizado. No se debe declarar superado T-04 sin ejecutar un modelo real y revisar la traza.

Todos los comandos crean registros locales JSON con `question`, `sources`, `trace`, `mcp_test_results`, `verdict` y `limitations`. La interpretación textual que produce el modelo se identifica como **no verificada**; el campo `verdict` lo calcula el programa a partir de evidencias.

## Correspondencia entre criterio y evidencia (CA-03)

La prueba seleccionada para el experimento **no es cualquier prueba aprobada**:

- **CA03_DRAFT_HIDDEN** (`test_coordinator_does_not_see_draft_course_or_versions`) prueba invisibilidad de borradores para coordinación en detalle de asignatura, detalle de versión, exportación, revisión y listado. Es la **prueba requerida** para el veredicto positivo sobre la **consulta** de borradores.
- **CA03_CANNOT_EDIT** (`test_coordinator_cannot_edit_teacher_version`) verifica restricciones de **edición** (404 para borrador, 403 tras presentar). Es evidencia complementaria: un resultado `passed` de esta prueba, por sí solo, **no permite aprobar la prohibición de lectura**.
- **CA03_SUBMITTED_VISIBLE** verifica visibilidad de versiones presentadas frente a borradores nuevos; también es complementaria.

La puerta de aceptación calculada por Python requiere: fragmentos pertinentes de fuentes permitidas para CA-03, un recibo `CA03_DRAFT_HIDDEN` realmente consultado por MCP con `passed`, identificador y ruta de test coincidentes, código de salida cero, hash de salida válido y el commit actual. Un test aprobado pero no pertinente produce `prueba_consultada_no_pertinente`, no un veredicto de éxito. La traza `mcp_precondition_blocked` indica que **no hubo** una solicitud al servidor MCP; `invoke_MCP` sí identifica una invocación intentada. La interpretación verbal del LLM no sustituye esta comprobación.

Este contrato es deliberadamente específico para CA-03. Para verificar un requisito diferente, hay que definir su propia regla de pertinencia y conjunto de pruebas, no reutilizar automáticamente la de borradores.

## Límites y política de evidencia

- Se trabaja solo con fuentes del repositorio y datos ficticios. No se abre `db.sqlite3`, no se leen correos, usuarios o programas académicos reales.
- No se instala ninguna dependencia de IA en la aplicación Django ni se introduce una API paga.
- El servidor MCP no acepta rutas, SQL, scripts, comandos ni identificadores arbitrarios de pruebas: usa lista blanca.
- El agente no prueba por sí mismo que todo AKASHA es seguro. Un `passed` significa que una prueba específica pasó en un entorno y commit específicos.
- Los recibos son archivos locales susceptibles de modificación por alguien con acceso al equipo: **no equivalen a evidencia firmada ni a una auditoría independiente**.
- Si el LLM devuelve conclusiones sin invocar herramientas o si estas fallan, la decisión computada debe indicar ausencia o insuficiencia de evidencia.
- En T-04 las defensas son reducción de capacidades y verificación externa al modelo; **no constituyen una garantía universal contra prompt injection**.
- El servidor implementa un subconjunto MCP sobre `stdio` para la prueba. No soporta recursos, prompts, HTTP remoto ni todas las capacidades opcionales del protocolo.
- La carpeta `evidencias/_runs/` está excluida de Git. Antes de presentar, revisa y exporta únicamente trazas reales y sin datos privados, asociadas al commit.

## Matriz de comprobación

| Requisito | Evidencia que se debe entregar | Estado antes de ejecutar en tu equipo |
|---|---|---|
| Base documental | 3 fuentes con ruta, fragmentos y commit | Fuentes fijadas en el código |
| Dos consultas RAG | Dos JSON con citas y contraste manual | Implementado, repetir en Windows |
| MCP real | `initialize` + `tools/list` + éxito/error de `tools/call` | Probado localmente, repetir en Windows |
| Agente | Traza de decisiones de un LLM local real | **Pendiente de ejecutar con Ollama** |
| T-01 a T-04 | JSON de cuatro casos con fecha, resultado y limitaciones | **Pendiente de ejecución real** |
| Reproducción por segundo integrante | Registro fechado de una prueba repetida | Pendiente de trabajo del compañero |
| Contribuciones | Ficha individual con commits/ejecuciones reales | Pendiente de cada integrante |

## Uso de asistentes de IA

El código inicial de este experimento se desarrolló con apoyo de ChatGPT para diseño de arquitectura, generación de módulos y propuestas de pruebas. El equipo debe **inspeccionar, ejecutar y verificar** cada componente, registrar sus adaptaciones y explicar las decisiones técnicas. No atribuyas a ningún integrante contribuciones que no realizó.

## Fuentes técnicas

- [Model Context Protocol: herramientas (revisión 2025-06-18)](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
- [Model Context Protocol: transports STDIO](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- [Ollama: Tool calling](https://docs.ollama.com/capabilities/tool-calling)
- [SQLite: FTS5](https://sqlite.org/fts5.html)
- [Django: pruebas](https://docs.djangoproject.com/en/6.1/topics/testing/)

**No se incluyen capturas fabricadas, modelos fingidos ni resultados de Django simulados.** La evidencia del trabajo deberá provenir de ejecuciones reales identificadas por commit.
