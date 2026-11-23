# AKASHA · Definición de producto y negocio

**Decisión de producto: 22/11/2026.** Alcance para una prueba académica. No equivale a validación comercial.

## Definición

AKASHA es un prototipo de operaciones documentales académicas que aprovecha información existente para elaborar y revisar programas de asignatura con requisitos configurables, preservar versiones independientes y facilitar una revisión institucional verificable. La visión es que se convierta en una capa adaptable al ecosistema académico, no en otro LMS.

## ¿Por qué el nombre?

AKASHA conserva como metáfora la noción de archivo, memoria y continuidad asociada a los registros akáshicos de la tradición teosófica. Se emplea **metafóricamente**; no se afirma existencia científica de estos registros. La narrativa de producto es "memoria académica que se transforma en trabajo útil".

## Actores y beneficio comprobable

| Actor | Trabajo a realizar (job to be done) | Entrega del MVP | Beneficio que mediremos |
|---|---|---|---|
| Docente | Preparar documentación sin volver a transcribir todo | Importación asistida, revisión y DOCX generado | Minutos de preparación, correcciones |
| Coordinación | Saber qué programas se han presentado y qué requieren revisión | Vista de estados y registro de decisiones | Tiempo de revisión, número de devoluciones |
| Decanato / Dirección académica | Administrar recursos, documentación y controles | **No hay vista ejecutiva propia en 0.1** | Potencial ahorro operativo aún no demostrado |
| TI | Mantener seguridad, permisos, continuidad e integración | Prototipo aislado sin API LMS | Riesgo de despliegue por evaluar |

La universidad no paga necesariamente porque el docente organice mejor sus clases. La hipótesis B2B es que **la reducción de reprocesos y la trazabilidad documental** puedan justificar inversión institucional.

## Hipótesis críticas y método para refutarlas

| Hipótesis | Evidencia disponible | Qué debemos observar | Criterio para continuar |
|---|---|---|---|
| Se repite la introducción de datos entre documentos | Documentación institucional y testimonios exploratorios del dossier anterior | Proceso actual real, pantallas y documentos | Repetición significativa y no resuelta por el sistema actual |
| Los formatos institucionales generan correcciones | Guías/formularios de algunas universidades | Motivos concretos de devoluciones | Correcciones de formato recurrentes, no pedagógicas |
| Un documento etiquetado puede ahorrar trabajo | Factibilidad técnica de 0.1 | Experimento cronometrado: método actual vs AKASHA | Menor tiempo total, **incluida la revisión humana** |
| La universidad pagaría por el servicio | **No validada** | Entrevista con presupuesto y proceso de compra | Evidencia de una necesidad priorizada con presupuesto |
| La configuración de nuevas plantillas es escalable | **No validada** | Tiempo y trabajo necesario para adaptar segunda institución | Adaptación principalmente configurativa, no reescritura |

## Panorama competitivo: no crear otro Moodle

- **Moodle** ya reutiliza contenidos de cursos: competir en copia de unidades no constituye una diferenciación.
- **Canvas Blueprint** proporciona cursos modelo y sincronización de ciertos contenidos.
- **Simple Syllabus** ya gestiona plantillas y sílabos en educación superior; debemos diferenciar el producto por el trabajo real que pueda reducir, no por nombrar la característica "plantillas".
- Herramientas locales o sistemas institucionales pueden ya cumplir parte del proceso. El piloto comenzará con revisión de soluciones existentes.

La primera ventaja que merece investigarse es la **transformación verificable de datos académicos ya producidos, mediante formatos adaptables y sin obligar a adoptar otro LMS**. No está validado que esto sea un segmento comercial desatendido.

## No confundamos arquitectura con negocio

- **Aplicación web:** interfaz y servicio a través del navegador.
- **SaaS:** modelo de distribución, operación y contrato; exige hosting, soporte, control de accesos, seguridad y modelo de cobro.
- **MVP 0.1:** aplicación web local; no se anuncia como SaaS comercial.
- **Modelo B2B:** hipótesis de licenciamiento por facultad/universidad, pendiente de contrastar con opciones por sede, docente o volumen documental.

## Demostración sugerida para Incubatec

1. Mostrar el Word previo del docente (ejemplo ficticio etiquetado).
2. Subirlo a AKASHA; visualizar los campos reconocidos, con revisión humana.
3. Intentar presentar un archivo incompleto; demostrar la validación.
4. Corregir los campos y presentar el documento.
5. Ingresar como coordinación y registrar observaciones.
6. Regresar al docente, crear nueva versión sin modificar el histórico.
7. Exportar nuevo Word; explicar qué se probó y qué falta medir.

**Mensaje comercial:** "No queremos que una universidad cambie sus plataformas para usar AKASHA. Queremos comprobar si podemos reducir las tareas documentales que se repiten entre ellas".

## Métricas y cálculo económico

Durante un piloto real, medir para `n` programas:

- `T_actual`: tiempo medio de preparar y presentar el programa con el procedimiento actual.
- `T_akasha`: tiempo medio total con AKASHA, incluyendo corregir extracción.
- `R_actual` y `R_akasha`: minutos de revisión y devolución por coordinación.
- `C_operativo`: coste institucional real de la hora, cuando sea apropiado estimarlo.

Ahorro potencial de horas = `n * ((T_actual + R_actual) - (T_akasha + R_akasha)) / 60`.

**No convertir automáticamente esas horas en dinero:** para hablar de ahorro financiero real debe existir capacidad operativa liberada, coste evitable o mejor utilización de recursos. Beneficio neto = ahorros monetizables validados − costes de licencias, implantación, soporte, capacitación e integración.

No se han inventado precios, tasas de errores, horas ahorradas ni intención de compra.

## Futuro si se demuestra valor

- Adaptadores de plantillas configurables por institución y facultad.
- Modelos de datos por disciplina y competencias.
- Comparación semántica de versiones con trazabilidad de cambios.
- Entrada Word/PDF con validación humana y comprobación de confianza.
- Exportadores de interoperabilidad LMS con pruebas reales (`.imscc` no está implementado).
- Despliegue institucional seguro, operación SaaS y analítica basada en métricas legítimas.

**Riesgo mayor:** convertirse en desarrollo de plantillas a medida para cada cliente. Condición de escalabilidad: mantener un motor común y adaptar reglas sin reescribir el software central.
