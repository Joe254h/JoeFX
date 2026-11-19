param([switch]$Background, [switch]$NoBrowser, [string]$PythonPath)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not $PythonPath) { $PythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $PythonPath)) { throw 'Run .\setup.ps1 first (Python 3.11+ required).' }
$PythonPath = (Resolve-Path -LiteralPath $PythonPath).Path
try {
    $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/health' -TimeoutSec 2
    if ($health.app -eq 'JoeFX') {
        Write-Host 'JoeFX is already running at http://127.0.0.1:8765.'
        if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:8765' }
        exit 0
    }
    throw 'Port 8765 is occupied by another application.'
} catch {
    if ($_.Exception.Message -like '*occupied*') { throw }
}
New-Item -ItemType Directory -Force -Path '.runtime' | Out-Null
if ($Background) {
    $process = Start-Process -FilePath $PythonPath -ArgumentList '-m joefx' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot '.runtime\server.out.log') -RedirectStandardError (Join-Path $PSScriptRoot '.runtime\server.err.log')
    $process.Id | Set-Content -LiteralPath '.runtime\server.pid'
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/health' -TimeoutSec 1
            if ($health.app -eq 'JoeFX') { $ready = $true; break }
        } catch {}
        if ($process.HasExited) { break }
        Start-Sleep -Milliseconds 300
    }
    if (-not $ready) { throw 'JoeFX did not start. Inspect .runtime\server.err.log.' }
    Write-Host 'JoeFX is running at http://127.0.0.1:8765. Use .\stop.ps1 to stop it.'
    if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:8765' }
} else {
    Write-Host 'JoeFX: http://127.0.0.1:8765 (Ctrl+C stops the server).'
    & $PythonPath -m joefx
    if ($LASTEXITCODE -ne 0) { throw 'JoeFX stopped with an error.' }
}
