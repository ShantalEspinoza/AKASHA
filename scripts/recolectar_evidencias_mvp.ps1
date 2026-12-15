# AKASHA 0.5.3 HOTFIX 01: recolector de evidencia robusto.
# Compatible con Windows PowerShell 5.1 y PowerShell 7.
# No escribe en db.sqlite3 ni modifica Git ni los archivos de la aplicacion.
param(
    [Parameter(Mandatory=$true)][string]$ProjectRoot
)
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$manage = Join-Path $ProjectRoot 'manage.py'
$python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $manage -PathType Leaf)) {
    throw 'La ruta debe ser la raiz de AKASHA (contiene manage.py).'
}
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'No se encontro el Python del entorno virtual.'
}
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$dest = Join-Path (Split-Path -Parent $ProjectRoot) ('AKASHA_evidencia_tecnica_' + $stamp)
New-Item -ItemType Directory -Force -Path $dest | Out-Null

# Django informa la ejecucion de pruebas por STDERR incluso al terminar en OK.
# Start-Process redirige ambos canales directamente a archivos; asi PowerShell 5.1
# no convierte el STDERR de un proceso nativo en una excepcion prematura.
function Invoke-DjangoEvidence {
    param(
        [Parameter(Mandatory=$true)][string]$Slug,
        [Parameter(Mandatory=$true)][string[]]$Arguments,
        [Parameter(Mandatory=$true)][string]$Report
    )
    $stdOutPath = Join-Path $dest ('_stdout_' + $Slug + '.tmp')
    $stdErrPath = Join-Path $dest ('_stderr_' + $Slug + '.tmp')
    $reportPath = Join-Path $dest $Report
    $argumentLine = '"' + $manage + '" ' + ($Arguments -join ' ')
    $process = Start-Process -FilePath $python -ArgumentList $argumentLine `
        -WorkingDirectory $ProjectRoot -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput $stdOutPath -RedirectStandardError $stdErrPath
    $exitCode = $process.ExitCode
    $reportLines = @(
        ('Comando: python manage.py ' + ($Arguments -join ' ')),
        ('Codigo de salida: ' + $exitCode),
        '',
        '=== STDOUT ==='
    )
    if (Test-Path -LiteralPath $stdOutPath) {
        $reportLines += @(Get-Content -LiteralPath $stdOutPath -Encoding UTF8)
    }
    $reportLines += @('', '=== STDERR (Django tambien imprime aqui mensajes normales) ===')
    if (Test-Path -LiteralPath $stdErrPath) {
        $reportLines += @(Get-Content -LiteralPath $stdErrPath -Encoding UTF8)
    }
    $reportLines | Out-File -LiteralPath $reportPath -Encoding UTF8
    Remove-Item -LiteralPath $stdOutPath,$stdErrPath -Force -ErrorAction SilentlyContinue
    if ($exitCode -ne 0) {
        throw ('Fallo un comando de Django: python manage.py ' + ($Arguments -join ' ') +
            '. Codigo ' + $exitCode + '. Conserva y revisa: ' + $reportPath)
    }
    Write-Host ('OK: ' + $Report) -ForegroundColor Green
}

$gitBranch = & git -C $ProjectRoot branch --show-current
if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer la rama Git.' }
$gitCommit = & git -C $ProjectRoot rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer el commit Git.' }
$gitTags = & git -C $ProjectRoot tag --points-at HEAD
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron leer los tags Git.' }
$gitStatus = & git -C $ProjectRoot status --short
if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer el estado Git.' }
$info = @(
    ('Fecha local: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')),
    ('Ruta verificada: ' + $ProjectRoot),
    ('Rama: ' + ($gitBranch -join '')),
    ('Commit: ' + ($gitCommit -join '')),
    ('Tag(s) aplicables: ' + ($gitTags -join ', ')),
    'Cambios Git (para detectar codigo no versionado):'
)
$info += @($gitStatus)
$info | Out-File -LiteralPath (Join-Path $dest '01_version_git.txt') -Encoding UTF8

Invoke-DjangoEvidence -Slug 'check' -Arguments @('check') -Report '02_django_check.txt'
Invoke-DjangoEvidence -Slug 'migrations' -Arguments @('makemigrations','--check','--dry-run') -Report '03_migrations_check.txt'
Invoke-DjangoEvidence -Slug 'tests' -Arguments @('test','oferta.tests.test_mvp_journey','-v','1') -Report '04_integracion_mvp.txt'
Write-Host ('Evidencia tecnica creada: ' + $dest) -ForegroundColor Green
Write-Host 'Estos registros NO son evidencia de entrevistas, usuarios externos, conversiones o tareas observadas.'
