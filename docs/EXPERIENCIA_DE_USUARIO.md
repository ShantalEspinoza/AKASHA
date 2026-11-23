# Experiencia de usuario e identidad visual

**Concepto de diseño:** Archivo vivo. **Estado:** implementado parcialmente y sin evaluación formal de usabilidad.

## Objetivo de la interacción

AKASHA separa dos tareas: preparar una versión documental y revisar una presentación. La interfaz intenta hacer visible el estado del proceso sin añadir campos ni decisiones innecesarias.

| Perfil | Objetivo inmediato | Ruta principal | Restricción relevante |
|---|---|---|---|
| Docente | Recuperar y presentar un programa de asignatura | Importar → revisar → guardar → presentar | Solo puede editar borradores propios |
| Coordinación | Consultar entregas y emitir una decisión documental | Consultar presentado → revisar → registrar decisión | No accede a borradores privados |

La validación actual comprueba presencia de campos, **no** corrige ni califica contenidos pedagógicos. La interfaz debe dejar clara esta diferencia.

## Principios de interacción

| Principio | Aplicación en la interfaz | Estado de evaluación |
|---|---|---|
| Reconocimiento frente a recuerdo | Etiquetas académicas, navegación con acciones explícitas | Implementado; sin prueba con usuarios |
| Visibilidad del estado | Borrador, presentado, con observaciones, revisado conforme | Implementado |
| Prevención y recuperación de errores | Mensajes por campos faltantes y edición antes de presentar | Parcial: falta confirmación de presentación |
| Control del usuario | Revisión humana de campos recuperados | Parcial: una entrega presentada no puede retirarse |
| Revelación progresiva | Importar, editar, consultar y presentar en pantallas sucesivas | Implementado; sin análisis de carga cognitiva |
| Accesibilidad | Formularios etiquetados y estilos con atención a foco y movimiento | No auditado formalmente |

Los principios se apoyan en las heurísticas de usabilidad de Nielsen Norman Group, pero su aplicación concreta no implica que la interfaz haya superado pruebas con participantes.

## Recorrido funcional

```mermaid
flowchart LR
    A[Acceso] --> B[Espacio de trabajo]
    B --> C[Importar DOCX]
    C --> D[Revisar y editar]
    D --> E[Detalle de versión]
    E --> F[Presentar]
    F --> G[Revisión de coordinación]
    E --> H[Exportar DOCX]
    E --> I[Crear nueva versión]
    I --> D
```

Los borradores no se enumeran para coordinación. Las versiones presentadas no se reabren para edición: la reutilización crea una nueva instancia independiente.

## Identidad visual

La dirección artística combina precisión editorial y memoria documental. Predominan fondos claros de lectura y una navegación oscura, con acentos discretos.

| Variable de CSS | Valor en la versión inicial | Uso principal |
|---|---|---|
| `--ink` | `#171922` | Navegación y texto principal |
| `--paper` | `#f5f2eb` | Fondo general |
| `--surface` | `#fffefa` | Paneles y formularios |
| `--orchid` | `#ac9ed5` | Acentos y señales secundarias |
| `--copper` | `#bd866d` | Acento complementario |

La implementación está en [`static/css/site.css`](../static/css/site.css). Esta paleta describe la identidad actual; **no constituye una certificación WCAG**. Antes de un despliegue con usuarios reales deben evaluarse contrastes, navegación por teclado, tamaños de objetivo, etiquetas y mensajes de error.

## Riesgos UX identificados

- **Entrada demasiado restringida:** el reconocimiento requiere etiquetas DOCX conocidas; la pantalla de importación debe advertirlo antes de subir un documento.
- **Trabajo duplicado:** si se obliga a transcribir información ya existente, el producto contradice su propuesta de valor.
- **Presentación accidental:** no existe confirmación adicional ni un retiro controlado; es una mejora prioritaria.
- **Validación limitada:** una salida técnicamente correcta no garantiza que el programa cumpla normativa universitaria o calidad pedagógica.
- **Sobrecarga para coordinación:** no deben añadirse métricas de actividad sin una necesidad de gestión explícita.

## Evaluación futura

El siguiente estudio de usabilidad debe medir finalización de tareas, errores de interpretación de etiquetas, tiempo total de corrección y claridad de los estados, con docentes y coordinadores que conozcan el procedimiento objetivo. Hasta entonces, el diseño se presenta como **hipótesis razonada de interfaz**, no como experiencia optimizada.

## Recurso visual

![Vista conceptual del espacio de trabajo con datos ficticios](CONCEPTO_VISUAL_dashboard.png)

La imagen es un **render conceptual** basado en los estilos del proyecto; no es evidencia de una ejecución de Django ni de datos de producción.

Referencias de interacción y accesibilidad: [Referencias](REFERENCIAS.md).
