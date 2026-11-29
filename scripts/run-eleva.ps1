param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot '.venv\Scripts\python.exe'
$manageFile = Join-Path $projectRoot 'manage.py'
if (-not (Test-Path -LiteralPath $pythonExe)) { throw 'Instale as dependencias no ambiente virtual antes de iniciar.' }
$cacheDir = Join-Path $projectRoot '.cache'
New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null
& $pythonExe $manageFile migrate --check
if ($LASTEXITCODE -ne 0) { throw 'Ha migracoes pendentes. Execute manage.py migrate antes de iniciar.' }
$workerProcess = Start-Process -FilePath $pythonExe -ArgumentList @('manage.py', 'agent_worker', '--autoreload') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $cacheDir 'agent-worker.log') -RedirectStandardError (Join-Path $cacheDir 'agent-worker-error.log')
try {
    Write-Host "ELEVA: http://127.0.0.1:$Port/assistente/"
    Write-Host 'Processamento de PDFs ativo. Ctrl+C encerra servidor e worker.'
    Push-Location $projectRoot
    & $pythonExe $manageFile runserver "127.0.0.1:$Port"
} finally {
    Pop-Location
    if (-not $workerProcess.HasExited) { try { $workerProcess.Kill(); [void]$workerProcess.WaitForExit(5000) } catch { } }
}
