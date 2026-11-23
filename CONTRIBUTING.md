# Contribuir a AKASHA

AKASHA es un prototipo académico. Las contribuciones deben mantener un alcance verificable y evitar incorporar datos institucionales reales al repositorio.

## Preparar el entorno

Clona el repositorio y sigue los comandos del [README](README.md). Cada colaborador mantiene su propia base de datos SQLite y cuentas de demostración; Git comparte **código y migraciones**, no datos locales.

## Proponer cambios

1. Registra un **Issue** que describa el problema, alcance, resultado esperado y criterios de aceptación.
2. Crea una rama desde `main` actualizada, con un nombre como `fix/control-acceso` o `feat/validacion-documental`.
3. Implementa el cambio sin agregar dependencias innecesarias; actualiza pruebas y documentación afectadas.
4. Ejecuta las comprobaciones locales y abre un Pull Request hacia `main`.
5. Solicita revisión de un integrante distinto del autor cuando sea posible. Integra después de resolver observaciones y verificar CI.

```powershell
git switch main
git pull --ff-only origin main
git switch -c fix/nombre-del-problema
# Después de implementar y probar el cambio:
git status
git add ruta/del/archivo.py
git diff --cached --check
git commit -m "fix: describir la corrección"
git push -u origin fix/nombre-del-problema
```

No uses `git push --force` en `main`. Evita mezclar cambios de producto, refactorizaciones grandes y correcciones pequeñas en un mismo Pull Request.

## Comprobaciones antes de abrir un PR

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Documenta en el PR: motivo del cambio, archivos principales, criterios cubiertos, resultados reales de las pruebas y limitaciones. Si se modifica un permiso, incluye pruebas tanto del caso autorizado como del no autorizado.

## Seguridad y datos

- No subas `.env`, `db.sqlite3`, `.venv`, contraseñas, capturas de cuentas ni archivos privados.
- Conserva únicamente los DOCX ficticios de `examples/` y revisa cualquier nuevo archivo antes de añadirlo.
- No uses datos reales de personas o instituciones para demostrar una funcionalidad experimental.
- No describas como «seguro para producción» un prototipo sin validación de despliegue y seguridad.

## Evidencia y atribución

El historial de Issues, commits, PR y resultados CI constituye evidencia técnica. Describe aportes reales; el uso de asistencia de IA debe reconocerse de manera transparente y los resultados verificarse de forma independiente. Los commits indican cambios realizados en el repositorio, no certifican por sí mismos autoría intelectual exclusiva.

Documentación oficial: [GitHub — colaborar con Pull Requests](https://docs.github.com/en/pull-requests).
