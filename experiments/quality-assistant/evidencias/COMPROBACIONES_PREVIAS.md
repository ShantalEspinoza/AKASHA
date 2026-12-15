# Comprobaciones en el entorno de preparación

**Alcance:** componentes de la prueba de concepto en Python 3.13.5/Linux, no el entorno Windows de los integrantes.

- Pruebas de contrato ejecutadas: `python -m unittest discover -s tests -v` → **15 pruebas, OK**.
- RAG: se ejecutaron dos consultas diferentes sobre CA-03; devolvieron fragmentos con rutas, intervalos de líneas y hash del archivo fuente.
- MCP: el cliente real inició un servidor local `stdio`, negoció el protocolo, descubrió `consultar_resultado_prueba` y la invocó. La respuesta fue **`no_evidence`**, porque en este entorno no existía un recibo generado por Django. No es un fallo que deba disfrazarse de éxito.
- No se ejecutaron las pruebas del MVP Django en este entorno de preparación: Django no estaba instalado. Las 21 pruebas históricas del MVP deben comprobarse por separado mediante el CI del repositorio.
- No se ejecutó un modelo Ollama con tool calling en este entorno. El **flujo agéntico real y los escenarios T-01 a T-04 deben ejecutarse y registrarse en el equipo del estudiante**. Las pruebas de modelos guionizados solo verifican contratos del orquestador, no son evidencia de un LLM real.

Para presentar evidencias, sustituir los registros de preparación por trazas y capturas de ejecuciones reales vinculadas a un commit.
