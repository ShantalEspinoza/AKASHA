# Operación local y recuperación — AKASHA 0.6

**Alcance:** instalación y comprobación de desarrollo; no procedimientos de producción.

## Requisitos y ejecución reproducible (Windows / PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`seed_demo` debe ejecutarse solo en un entorno nuevo/sintético, **no sobre una base de datos con información que deba preservarse**. Los ejemplos están en `examples/`. Abrir `http://127.0.0.1:8000/`. `runserver` no es servidor de producción.

Para regresión y cobertura se emplea `requirements-dev.txt` y `.coveragerc`; véase [Pruebas](PRUEBAS.md). Para integridad y trazabilidad del código usar `git status -sb`, `git rev-parse HEAD` y [GitHub Actions](https://github.com/ShantalEspinoza/AKASHA/actions). Los artefactos CI se vinculan al commit que los generó.

## Incidente controlado de configuración: resultado observado

**Fecha:** 16-12-2026 ~01:08 (hora America/La_Paz). **Ambiente:** Windows, Python 3.13, Django 6.1.3; procesos independientes de comprobación. **Versión fuente:** commit `0efffce`.

| Etapa | Estímulo | Señal observable | Recuperación / conclusión |
|---|---|---|---|
| 1 · Fallo | `DJANGO_DEBUG=False` con `DJANGO_SECRET_KEY=akasha-local-only-not-for-production` | `django.core.exceptions.ImproperlyConfigured: Define DJANGO_SECRET_KEY para producción` | Rechazo **esperado** por configuración insegura. |
| 2 · Recuperación | Nuevo proceso `DJANGO_DEBUG=True` en entorno **solo local de desarrollo** | `System check identified no issues (0 silenced).` | Comprobación terminada, sin errores. |

**Rastro local:** `AKASHA_recuperacion_20261216_010821.txt`, almacenado en carpeta hermana del proyecto. El fichero no está publicado en GitHub. No se cambió `settings.py`, ni se ejecutaron migraciones, ni se escribió en la base de datos mediante estas comprobaciones.

### Procedimiento de reproducción sin alterar archivos

Ejecutar desde la carpeta con `manage.py` (no hacerlo en producción):

```powershell
$env:DJANGO_DEBUG = 'False'
$env:DJANGO_SECRET_KEY = 'akasha-local-only-not-for-production'
.\.venv\Scripts\python.exe manage.py check
# Resultado esperado: error de configuración (exit code no cero)

$env:DJANGO_DEBUG = 'True'
.\.venv\Scripts\python.exe manage.py check
# Resultado esperado: 'System check identified no issues'

Remove-Item Env:\DJANGO_DEBUG -ErrorAction SilentlyContinue
Remove-Item Env:\DJANGO_SECRET_KEY -ErrorAction SilentlyContinue
```

La segunda etapa **no demuestra recuperación en producción**, ya que activar DEBUG allí sería inseguro. En un entorno real, la recuperación correcta sería suministrar una clave robusta por un gestor de secretos y aplicar una configuración de seguridad validada antes de reiniciar.

## Alcance y pendientes

- **Acreditado:** el fallo controlado de configuración fue detectado y el sistema volvió a pasar la comprobación en un contexto local válido.
- **No acreditado:** restauración de `db.sqlite3`, RPO/RTO, continuidad ante caída de almacenamiento, integridad de backups y operación en infraestructura pública.
- **Próxima práctica aconsejable:** probar backup/restore **solo de una copia sintética aislada**, con comprobación de integridad y recuento, sin intervenir la base usada en las demostraciones.

[Seguridad y riesgos](SEGURIDAD_Y_RIESGOS.md) · [Arquitectura](ARQUITECTURA.md)
