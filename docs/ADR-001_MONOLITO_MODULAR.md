# ADR-001 · Monolito modular con Django y persistencia local

**Estado:** decisión implementada en el MVP, documentada para AKASHA 0.6 · **Fecha de revisión:** 16-12-2026.

## Problema

Se requieren dos flujos relacionados —gestión documental y análisis de oferta— con autenticación, separación por institución, registro de cambios, validaciones y una instalación reproducible para demostraciones. El equipo necesita probar con datos sintéticos sin introducir dependencias externas innecesarias.

## Alternativas consideradas

| Opción | Ventajas | Costos y riesgos |
|---|---|---|
| **A. Monolito modular Django + SQLite local** | Una pila de desarrollo, servicios verificables, ORM, formularios, CSRF y pruebas incorporadas; despliegue local simple. | Escala/concurrencia limitadas en SQLite; interfaz ligada a templates del servidor; despliegue no productivo. |
| B. API Django + SPA separada | Interfaces desacopladas y reutilización de API. | Dos entornos, gestión adicional de sesión/CORS, mayor superficie de integración para un MVP. |
| C. Microservicios y DB gestionada | Escalamiento y despliegue independiente por servicio. | Más infraestructura, observabilidad, contratos de red y complejidad operativa sin necesidad acreditada. |

## Decisión

Elegir **A**. Separar las reglas de negocio en `academia` y `oferta`, concentrar acceso persistente en Django ORM, preferir servicios y funciones de validación probables, y conservar la SQLite local solo para desarrollo y demo. Exponer acciones mediante rutas Django autenticadas; no publicar el servidor `runserver` como servicio institucional.

## Consecuencias comprobables

- Los flujos de ambos módulos están respaldados por 146 pruebas Django en la ejecución local del 16-12-2026.
- La cobertura combinada de instrucciones y ramas de `academia`/`oferta` fue 84,3 % con Coverage.py 7.18.0; la medición automática está declarada en `.github/workflows/ci.yml`.
- La revisión documental se registra en `ReviewEvent` y las decisiones de oferta en `DecisionOferta`, sin aprobaciones automáticas de cambios oficiales.
- Los límites de concurrencia SQLite, contingencia operativa, backups y seguridad de producción se aceptan **como riesgos pendientes del MVP**, no como propiedades resueltas.

## Revisar esta decisión cuando

Existan requisitos observados de acceso remoto simultáneo, volúmenes reales, integración con LMS/ERP/RR. HH., recuperación con objetivos medibles de tiempo/pérdida, o exigencias institucionales de privacidad y disponibilidad.

[Arquitectura](ARQUITECTURA.md) · [Operación](OPERACION_Y_RECUPERACION.md)
