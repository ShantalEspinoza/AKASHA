# AKASHA 0.2.2 — Preparación de conjuntos y comparación de cortes

El módulo de oferta es **un laboratorio local de análisis de datos agregados**. No se conecta todavía al sistema oficial de matrícula ni dispone de validación de horarios o contratos. No debe usarse para aprobar cierres de grupos o comprometer presupuestos reales.

## Cómo preparar información

1. Descarga `examples/oferta_plantilla_vacia.csv` desde la página `/oferta/`, o usa los dos CSV ficticios incluidos en `examples/`. La plantilla vacía **no se puede importar hasta llenarla**.
2. Completa una fila por grupo: `periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs`.
3. No incluyas nombres, documentos de identidad, matrículas personales, correos ni otros datos individuales. Solo importes agregados autorizados; costo estimado por grupo en bolivianos, sin separadores de miles.
4. Guarda como **CSV UTF-8**, con una sola etiqueta de periodo por archivo, hasta 300 grupos y 256 KiB. La capacidad debe ser positiva y >= inscritos en este piloto.
5. Inicia sesión con un usuario de coordinación. Accede a `/oferta/`, elige el archivo y selecciona «Validar e importar CSV».
6. Abre la carga para ver hallazgos y descargar el **resumen agregado CSV**. No se reescribe el CSV original ni las cargas anteriores.

## Comparación de dos fotografías (nueva)

1. Importa `oferta_piloto_corte_a.csv` y luego `oferta_piloto_corte_b.csv` **por separado**. Ambos usan el periodo ficticio `2027-1`.
2. Desde la carga del segundo corte, selecciona como referencia la del primero y pulsa «Comparar cortes».
3. El resultado lista asignaturas con variación, nuevas, no presentes o sin cambio; compara grupos, inscritos, plazas, ocupación y costos nominales.
4. La ausencia en un corte **no prueba** que una asignatura se haya cerrado. Las diferencias de costo no representan ahorros realizados ni estimaciones de retorno financiero. La comparación es descriptiva, no causal.
5. La vista es de solo lectura, limitada a una misma institución y a un mismo periodo.

## Datos ficticios incluidos

- `oferta_piloto_corte_a.csv`: seis grupos en tres asignaturas, base del análisis.
- `oferta_piloto_corte_b.csv`: seis grupos en tres asignaturas. PRO101 y BAS201 presentan cambios de inscritos; EST110 aparece y ADM101 no aparece en este corte.
- `oferta_plantilla_vacia.csv`: solo cabecera para completar con datos agregados autorizados.

Estos archivos **no son datos de la UPB ni de ninguna otra universidad**. Se distribuyen únicamente para practicar, comprobar la importación y preparar un piloto. No sirven como feedback de usuarios reales.

## Verificaciones

Ejecuta desde la raíz donde está `manage.py`:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test -v 1
```

El patch 0.2.2 no incluye migraciones. Conserva el agente RAG/MCP sin modificar.

## Próxima etapa

Validar los campos de la oferta con responsables de una carrera y añadir horario, aulas, compromisos docentes y gastos **realmente evitables** antes de sugerir opciones operativas. El feedback actual dentro de AKASHA exige cuenta autorizada de coordinación: para obtener respuestas de otros perfiles en un piloto debe acordarse un canal autorizado (p. ej., formulario externo voluntario) y su tratamiento de datos.
