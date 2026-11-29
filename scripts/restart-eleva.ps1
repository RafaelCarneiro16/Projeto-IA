param([ValidateRange(1024,65535)][int]$Port=8000)
$ErrorActionPreference='Stop'
$elevaRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$elevaBoundary=$elevaRoot+[IO.Path]::DirectorySeparatorChar
$elevaProcesses=@(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'python.exe' -and $_.ExecutablePath -and
    $_.ExecutablePath.StartsWith($elevaBoundary,[StringComparison]::OrdinalIgnoreCase) -and
    $_.CommandLine -match 'manage\.py[\x22\x27]?\s+(runserver|agent_worker)\b'
})
foreach($elevaProcess in $elevaProcesses) {
    try {
        $elevaNative=[Diagnostics.Process]::GetProcessById([int]$elevaProcess.ProcessId)
        $elevaNative.Kill();[void]$elevaNative.WaitForExit(2000)
    } catch { Write-Verbose "Project process $($elevaProcess.ProcessId) already exited." }
}
$elevaCache=Join-Path $elevaRoot '.cache'
New-Item -ItemType Directory -Path $elevaCache -Force | Out-Null
$env:PYTHONUTF8='1'
$elevaLauncher=Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'run-eleva.ps1'),'-Port',$Port) -WorkingDirectory $elevaRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $elevaCache 'hybrid-server.log') -RedirectStandardError (Join-Path $elevaCache 'hybrid-server-error.log')
$elevaLauncher.Id | Set-Content -LiteralPath (Join-Path $elevaCache 'hybrid-launcher.pid')
Write-Output "ELEVA iniciada em http://127.0.0.1:$Port/assistente/; launcher $($elevaLauncher.Id)."
