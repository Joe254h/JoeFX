param([switch]$Development)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Get-Command python -ErrorAction Stop
& $python.Source -c "import sys; assert sys.version_info >= (3,11), 'Python 3.11 or newer is required'"
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11+ from python.org, then run setup again.' }
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    & $python.Source -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
$requirements = if ($Development) { 'requirements-dev.txt' } else { 'requirements.txt' }
& '.\.venv\Scripts\python.exe' -m pip install -r $requirements -c constraints.txt
if ($LASTEXITCODE -ne 0) { throw 'Package installation failed. Check internet access and retry setup.ps1.' }
Write-Host 'JoeFX is ready. Run .\start.ps1 and open http://127.0.0.1:8765.'
