# Publicar AKASHA en GitHub y trabajar en equipo (Windows)

## A. Prepara el proyecto local

1. Descomprime `AKASHA_v0_1.zip` en una carpeta de trabajo, por ejemplo `Documentos\Proyectos\AKASHA_v0_1`.
2. Abre la carpeta en **VS Code**: Archivo → Abrir carpeta. Asegúrate de ver `manage.py` y `README.md` en el explorador.
3. Abre Terminal → Nuevo terminal (`PowerShell`). No ejecutes estos comandos desde `C:\WINDOWS\system32`.
4. Comprueba `git --version` y ejecuta las pruebas según `README.md`.

## B. Configura Git por primera vez

```powershell
git config --global user.name "TU_NOMBRE_DE_GITHUB"
git config --global user.email "TU_EMAIL_DE_COMMITS"
```

Utiliza, si lo prefieres, el correo `noreply` disponible en tu configuración de GitHub para no exponer un correo personal. No escribas contraseñas en estos comandos.

## C. Crea tu repositorio local

```powershell
git init -b main
git status
git add .
git status
git commit -m "feat: iniciar prototipo documental AKASHA"
```

Comprueba que **NO** se han agregado `.venv/`, `db.sqlite3`, `.env` ni documentos privados. El repositorio contiene código, documentación y datos **ficticios**. Si alguna de esas rutas aparece en `git status`, detente y revisa `.gitignore` antes de hacer push.

## D. Crea el repositorio remoto

1. Inicia sesión en https://github.com/.
2. Pulsa `+` → **New repository**.
3. Nombre sugerido: `akasha-academic-operations`.
4. Selecciona **Private** durante esta etapa.
5. No marques las opciones de crear README, licencia o `.gitignore`: el repositorio local ya tiene archivos.
6. Pulsa **Create repository**. Copia su URL HTTPS real.

Desde la terminal del proyecto:

```powershell
git remote add origin https://github.com/TU_USUARIO/akasha-academic-operations.git
git push -u origin main
```

**Sustituye `TU_USUARIO` por tu cuenta y usa la URL real de tu repositorio.** Git Credential Manager puede abrir el navegador para autorizar el acceso. GitHub no utiliza la contraseña de tu cuenta como contraseña de Git sobre HTTPS; sigue el diálogo de autenticación. No coloques tokens en la URL.

Comprueba `git remote -v` y refresca la página del repositorio en GitHub.

## E. Invita a tu compañero

En GitHub abre el repositorio → Settings → Collaborators / Manage access → Add people → introduce el **nombre exacto de su cuenta** → envía invitación. Tu compañero debe aceptarla.

Él podrá clonar:

```powershell
git clone https://github.com/TU_USUARIO/akasha-academic-operations.git
cd akasha-academic-operations
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Las bases de datos y usuarios locales se crean individualmente; no se comparten a través de Git.

## F. Desarrollo con ramas y Pull Requests

No trabajen los dos directamente sobre `main` para tareas distintas.

```powershell
git switch main
git pull --ff-only origin main
git switch -c feat/validacion-documental
```

Después de editar y probar:

```powershell
git status
git add .
git commit -m "test: cubrir validaciones documentales"
git push -u origin feat/validacion-documental
```

En GitHub, crea **Pull request** de esa rama hacia `main`. El otro integrante revisa los cambios, comenta posibles problemas y aprueba/integra. Después:

```powershell
git switch main
git pull --ff-only origin main
```

## G. Organización del equipo y evidencia académica

Usen **GitHub Issues** con criterios de aceptación y responsables definidos. Ejemplos:

- `#1`: documentar y revisar el modelo ERD en StarUML.
- `#2`: ampliar pruebas de seguridad de la importación DOCX.
- `#3`: adaptar una plantilla institucional con autorización.
- `#4`: probar el flujo de coordinación y documentar resultados.

Cada Pull Request debe enlazar el Issue relevante, incluir pruebas ejecutadas y capturas si cambia la interfaz. Añadan contribuciones reales en `docs/04_INFORME_SEGUNDO_PARCIAL.md` o un archivo de matriz para la defensa individual. No atribuyan trabajo no realizado.

**Política mínima de equipo:** nunca commit de credenciales o datos privados, no hacer `git push --force` sobre `main`, revisar cambios antes de fusionarlos, y no declarar una función terminada sin criterios de aceptación y pruebas.

**Documentación oficial:** https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
