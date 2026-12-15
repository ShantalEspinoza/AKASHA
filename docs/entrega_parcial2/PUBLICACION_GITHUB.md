# Publicar AKASHA en GitHub con seguridad

Esta carpeta no contiene el repositorio actualizado, porque los cambios hasta 0.5.5 están en la computadora del equipo. Debes publicar **desde la carpeta local que ya ejecuta Django**.

## 1. Verificar la carpeta y el código

```powershell
Set-Location "C:\Users\Lenovo\Downloads\AKASHA_v0_1_codigo_y_documentacion\AKASHA_v0_1"
git status --short
git branch --show-current
git remote -v
```

El proyecto tiene una rama de trabajo `feat/quality-agent`. No borres la rama ni cambies a `main` si todavía existen cambios sin commit.

## 2. Revisión de confidencialidad ANTES del commit

```powershell
git status --short
git check-ignore .env db.sqlite3 .venv/ -v
git ls-files | Select-String -Pattern '(?i)(^|/)(\.env|\.venv|db\.sqlite3|media/|staticfiles/)|\.pem$|\.key$'
```

Si el último comando muestra archivos sensibles, **no hagas push** hasta corregirlo. Inspecciona también el contenido de `git diff --cached` antes del commit. No publiques credenciales, datos institucionales reales ni bases de datos.

## 3. Crear repositorio privado en GitHub

En https://github.com/new crea `akasha-academic-operations` y elige **Private**. No agregues README ni `.gitignore` remotos, porque ya existen localmente.

Agrega la URL real copiada de GitHub, solo si `git remote -v` NO muestra `origin`:

```powershell
git remote add origin https://github.com/TU_USUARIO/akasha-academic-operations.git
```

Si `origin` ya existe, usa esa URL legítima; no lo reemplacen sin consultar al equipo.

## 4. Commit y tag de la entrega

```powershell
git add -A
git diff --cached --name-only
git diff --cached --stat
# Inspecciona la lista; si hay secretos, detente.
git commit -m "release: AKASHA 0.5.5 - segundo parcial"
git tag -a v0.5.5-parcial2 -m "MVP y evidencia de segundo parcial"
git log -1 --oneline
git rev-parse HEAD
```

**Ojo:** si el tag ya existe, no lo sobrescribas ni fuerces; revisa antes con `git tag --list`.

## 5. Subir la rama actual y el tag

```powershell
git push -u origin HEAD
git push origin v0.5.5-parcial2
```

La autenticación se realiza por el navegador o Credential Manager; nunca copies un token en el comando.

## 6. Colaboración con André

GitHub → Settings → Collaborators → Add people. Invítalo a su usuario real. No adivines ni publiques el identificador de su cuenta.

## 7. Evidencia para el parcial

Guarda captura de la URL del repositorio, el último commit y el tag. Si GitHub Actions solo está configurado para `main`, crea un Pull Request desde la rama actual hacia `main` para activar CI. La publicación de la rama por sí sola no garantiza una comprobación de Actions.

Referencias: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
