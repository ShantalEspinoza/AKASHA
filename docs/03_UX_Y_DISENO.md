# Experiencia e identidad · Archivo vivo

## Personalidad de AKASHA

La metáfora de la memoria académica inspira un sistema editorial sobrio: **tinta, papel, lavanda y cobre**. No hay gradientes genéricos de IA, efectos que distraigan ni iconografía escolar infantilizada. El estilo combina precisión operativa y carácter visual.

| Token | Color | Uso |
|---|---|---|
| `--ink` | `#171922` | Navegación, texto principal |
| `--paper` | `#f5f2eb` | Fondo cálido |
| `--surface` | `#fffefa` | Tarjetas y formularios |
| `--orchid` | `#ac9ed5` | Relación conceptual con archivo y memoria |
| `--copper` | `#bd866d` | Acento secundario |

Los valores del tema están en `static/css/site.css`. Contrastes de texto/foco deben verificarse con herramienta WCAG antes de producción; no se afirma certificación de accesibilidad.

## Dos tareas, dos perspectivas

**Docente:** "Tengo un Word que ya trabajé; quiero aprovecharlo para entregar un programa sin reescribir todo". La pantalla de importación explica qué formatos admite y muestra los campos extraídos para revisión, sin aparentar comprensión universal del documento.

**Coordinación:** "Necesito saber qué está presentado y qué requiere observaciones". La vista presenta estados documentales; no asigna puntuaciones al docente ni infiere calidad de enseñanza a partir de clics.

## Principios aplicados

| Principio | Decisión visible |
|---|---|
| Reconocimiento > recuerdo | Etiquetas familiares y ejemplos de entrada visibles |
| Prevención de errores | Validación explícita antes de presentar |
| Feedback del sistema | Estados `Borrador`, `Presentado`, `Con observaciones`, `Revisado conforme` |
| Control y reversibilidad | El usuario revisa extracción; presentación histórica no se sobreescribe |
| Jerarquía visual | Una acción principal por pantalla, navegación secundaria discreta |
| Revelación progresiva | Importar primero; editar después; revisión al final |
| Accesibilidad | HTML semántico, etiquetas, navegación con teclado, `prefers-reduced-motion` |

## Flujo de pantallas del MVP

```mermaid
flowchart LR
    L[Acceso] --> H[Vista general]
    H --> I[Importar DOCX]
    I --> E[Editar campos]
    E --> V[Detalle de versión]
    V --> P[Presentar]
    P --> R[Revisión en coordinación]
    R --> V
    V --> X[Exportar DOCX]
    V --> N[Crear nueva versión]
    N --> E
```

## Principios de interfaz para validar con usuarios

1. La página de carga debe indicar claramente que acepta DOCX etiquetado, no cualquier Word.
2. Mostrar errores concretos junto a los campos, no solo una alerta genérica.
3. Separar el estado documental de juicios sobre calidad educativa.
4. No pedir datos institucionales sensibles en una demostración no autorizada.
5. Mostrar de manera inequívoca que la exportación es una plantilla ficticia.
6. Antes de convertirlo en SaaS, probar los flujos con docentes y coordinadores reales, midiendo finalización y errores.

## Diseño aún no validado

Las fuentes de tipografía instaladas en el sistema se utilizan para evitar fuentes externas y simplificar ejecución. El diseño implementado es una hipótesis de interfaz: no se realizaron pruebas de usuarios ni auditoría formal WCAG. Es correcto defenderlo como propuesta coherente, no como "diseño óptimo".

## Vista previa conceptual

El archivo `CONCEPTO_VISUAL_dashboard.png` es un **render estático de referencia** realizado con la hoja de estilos real y datos inventados. No equivale a una captura de Django ejecutándose ni demuestra el funcionamiento de la base de datos.
