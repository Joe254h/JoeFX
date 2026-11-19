$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.runtime\server.pid')) { Write-Host 'No JoeFX background process is recorded.'; exit 0 }
$recordedId = [int](Get-Content -LiteralPath '.runtime\server.pid' -Raw).Trim()
$process = Get-CimInstance Win32_Process -Filter "ProcessId=$recordedId" -ErrorAction SilentlyContinue
if ($process) {
    if ($process.CommandLine -notmatch '(?i)python(?:\.exe)?"?\s+-m\s+joefx(?:\s|$)') { throw 'Recorded PID belongs to a different command. Nothing was stopped.' }
    Stop-Process -Id $recordedId
}
Remove-Item -LiteralPath '.runtime\server.pid'
Write-Host 'JoeFX stopped.'
