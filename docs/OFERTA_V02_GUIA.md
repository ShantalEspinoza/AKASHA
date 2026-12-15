# AKASHA · Inteligencia de oferta académica · Incremento inicial

**Estado:** módulo experimental del MVP, no sistema institucional ni optimizador automático.

## Por qué existe

Un director o coordinador de carrera necesita comparar grupos, demanda, capacidad y costos estimados antes de estudiar alternativas de oferta. AKASHA permite ver el conjunto, evaluar **hipótesis manuales** y registrar qué restricciones deben examinarse. Ninguna operación cierra grupos ni reasigna estudiantes.

El CSV de demostración contiene **datos ficticios** y el cálculo **no acredita un ahorro real**. La suma de costos evitables es nominal: una decisión podría no modificar efectivamente los contratos o las horas comprometidas.

## Modelo

- `OfertaCarga`: fotografía independiente de un periodo, institución, fecha, responsable y SHA-256 de los bytes importados.
- `GrupoOferta`: carrera, asignatura, grupo, alumnos agregados, capacidad y costo docente estimado. Opcionalmente enlaza con `academia.Course` cuando coincide el código en la misma institución.
- `EvaluacionEscenario`: grupos retenidos, capacidad teórica, costo nominal y explicación humana. **No** representa aprobación.
- `ComentarioPiloto`: valoración 1–5 y observación voluntaria, ligadas a una cuenta autorizada y una carga. No expone respuestas individuales al público del panel.

### Dependencias

Django ya instalado en la versión base de AKASHA. No se agregan paquetes ni APIs externos. Se usan `csv`, `hashlib` y `decimal` de Python.

### Instalación

En la carpeta raíz (donde está `manage.py`), aplicar el paquete con `instalar.ps1` tras revisar el estado Git. El instalador se niega a sobrescribir módulos ya presentes y respalda los archivos de configuración afectados.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test oferta -v 2
.\.venv\Scripts\python.exe manage.py test -v 1
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir `http://127.0.0.1:8000/oferta/` con **cuenta ficticia de coordinación**; los docentes no pueden cargar ni consultar estos datos de planificación. Puede aprovechar las cuentas de demostración de `python manage.py seed_demo` si ya están disponibles.

### Ejercicio de demostración

1. Importar `examples/oferta_demo_2027.csv` desde el módulo de oferta.
2. Abrir la carga de `2027-1` y observar 6 grupos ficticios.
3. Para `PRO101`, visualizar 30 inscritos / 54 plazas (55,6 %) y tres grupos de Bs 2.400 cada uno.
4. En «Explorar escenarios», conservar A y B y pulsar **Previsualizar alternativa** (no guarda nada). Después redactar las restricciones de horarios y contratos y pulsar **Registrar evaluación**.
5. La vista previa muestra capacidad teórica 36 para demanda 30; costo nominal Bs 4.800 frente a Bs 7.200. **Diferencia nominal Bs 2.400, no ahorro real acreditado.**
6. Volver a la carga: el escenario está documentado, pero los tres grupos originales siguen intactos.
7. Registrar feedback mediante el formulario de valoración, después de una prueba de usuario real.

### CSV

Cabeceras exactas y en orden:

```
periodo,carrera,codigo,asignatura,grupo,inscritos,capacidad,costo_docente_bs
```

- Codificación UTF-8, hasta 256 KiB y 300 filas; sin datos personales.
- `inscritos` debe ser entero entre 0 y `capacidad`; `capacidad >= 1`.
- `costo_docente_bs` es no negativo, con punto decimal y hasta dos decimales. El valor es un supuesto de costo por grupo en el periodo, no una nómina.
- Un solo periodo por archivo; sin duplicar carrera+código+grupo.
- Todas las filas se validan **antes** de escribir; una importación fallida no registra nada.
- Dos cargas del mismo periodo pueden coexistir para no sobrescribir evidencia.

### Riesgos conocidos y decisiones de diseño

1. **Restricciones ausentes:** faltan horarios, disponibilidad de aulas, necesidades pedagógicas, carga contractual, equidad y grupos de egreso. La suficiencia de plazas es necesaria, pero NO suficiente para decidir.
2. **No prueba de rentabilidad:** no se modelan costos marginales, ingresos, capacidad de reagrupación ni ahorros realizados. La comparación cuantifica solo costos suministrados por el usuario.
3. **Datos agregados:** no se usan listas de estudiantes; no hay minería de datos ni predicción de deserción.
4. **Roles:** el módulo es exclusivo de coordinación de su institución. La aplicación sigue siendo prototipo local; los permisos no sustituyen pruebas de penetración.
5. **Feedback:** el formulario permite recopilar información real, pero la evidencia de lanzamiento requiere invitar participantes, ejecutar tareas y conservar registros reales; no se generan respuestas ficticias.
6. **Sin IA generativa:** los cálculos y la validación son deterministas. El agente RAG/MCP anterior sigue aislado en `experiments/quality-assistant` y no interviene en decisiones académicas.
7. **Datos persistidos:** la importación y la evaluación son permanentes en SQLite local tras `migrate`; Django crea una base de test separada al ejecutar pruebas.

### Qué sigue

Definir métricas de uso, recoger entrevistas de coordinación/planificación, comparar con métodos actuales y comprobar si el valor del escenario justifica una compra. Solo después modelar restricciones de horario, contratos y simulación multicriterio; nunca convertir una estimación teórica en una orden automática.
