# AKASHA 0.5.1 — Navegación funcional y calidad del módulo de oferta

## Alcance

Este incremento es compatible con la base 0.5.0 y **no modifica el esquema de base de datos**.

### Separación de dominios

- **Vista general**: sigue siendo el tablero documental (asignaturas, versiones, observaciones y revisiones). Su plantilla, vistas, CSS general y rutas quedan intactas.
- **Inteligencia de oferta**: tiene navegación propia en cuatro secciones: Análisis, Aulas, Docentes y Política.
- Las **evaluaciones**, la **planificación de aulas** y las **decisiones** continúan vinculadas a cada carga. No se han trasladado ni fusionado datos.

### Mejoras de interacción

1. Política institucional integrada en la navegación local sin alterar sus umbrales ni decisiones.
2. Portada de Oferta con encabezado compacto, mapa de proceso en cuatro etapas y acceso a recursos.
2. Catálogo de aulas con inventario, cifras de estado y formulario claramente separado.
3. Catálogo docente con una única zona de franjas por recurso seleccionado, evitando formularios repetidos en pantalla.
4. Estados vacíos con instrucciones y señales de que los recursos y horarios son **declaraciones**, no reservas o disponibilidad oficial.
5. Diseño adaptable a pantallas reducidas, navegación por teclado y etiquetas accesibles.

### Corrección de la prueba previa

El error anterior en `test_cross_tenant_cannot_see_or_cancel_availability` surgía de comparar el prefijo `DOC-01` en todo el HTML, incluido un `placeholder` como `DOC-015`. La prueba ahora comprueba el catálogo del contexto del coordinador externo y las restricciones POST. Además, se incorpora una verificación de `?resource=id` para impedir consultar recursos ajenos.

### Flujo funcional de validación manual

1. Acceder como coordinación a `http://127.0.0.1:8000/` y constatar que **Vista general** conserva el tablero documental.
2. Acceder a `/oferta/` y comprobar la barra Análisis / Aulas / Docentes / Política.
3. Comprobar que solo existe descarga de CSV vacío y que las cargas anteriores siguen accesibles.
4. Registrar un aula en `/oferta/aulas/`; verificar el inventario y la cifra de aulas activas.
5. Registrar un código docente en `/oferta/docentes/`. Seleccionarlo desde el catálogo y declarar una franja para un periodo existente.
6. Crear una evaluación en una carga real o autorizada, abrir su propuesta de aulas y asignar una franja y un docente. Verificar cobertura de horario antes de registrar una decisión preliminar.
7. Ingresar con un coordinador de otra institución y comprobar que no puede consultar `?resource=<id>` de un recurso ajeno.

### Seguridad y límites

- Los permisos y filtros de institución del backend siguen vigentes y se agregan pruebas de consulta del recurso seleccionado.
- Las franjas se almacenan para análisis preliminar: no hay integración con calendario, contratos o reservas oficiales.
- No se introducen registros ficticios automáticamente, migraciones nuevas ni cambios a `db.sqlite3`.
- El instalador respalda los archivos sustituidos, comprueba hashes de origen/destino y detiene la instalación si existen cambios locales inesperados.

### Pruebas

Desde la raíz del proyecto y dentro de su entorno virtual:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test -v 1
```

Resultado esperado: 109 pruebas si la versión anterior contiene las 102 pruebas de 0.5.0.

No ejecutar `migrate`: el incremento no contiene migraciones.
