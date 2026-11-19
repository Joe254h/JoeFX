param([ValidateSet('MT4','MT5')][string]$Platform='MT5', [string]$Compiler)
$ErrorActionPreference='Stop'
if (-not $Compiler) {
    if ($Platform -eq 'MT5') { $Compiler='C:\Program Files\MetaTrader 5\MetaEditor64.exe' }
    else { throw 'Pass -Compiler with the MetaEditor executable installed by your MT4 terminal. MT5 MetaEditor cannot compile MQ4.' }
}
if (-not (Test-Path -LiteralPath $Compiler)) { throw 'Compiler was not found.' }
$folder=$Platform.ToLowerInvariant()
$extension=if ($Platform -eq 'MT5') {'mq5'} else {'mq4'}
$source=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "$folder\JoeFXBridge.$extension")).Path
$log=Join-Path $PSScriptRoot "$folder\compile.log"
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log }
$startedAt=Get-Date
Start-Process -FilePath $Compiler -ArgumentList ('/compile:"'+$source+'" /log:"'+$log+'"') -WindowStyle Hidden -Wait
if (-not (Test-Path -LiteralPath $log)) { throw 'Compiler did not create a log. Check permissions and the compiler path.' }
$result=Get-Content -LiteralPath $log -Raw
Write-Host $result
if ($result -notmatch 'Result:\s*0 errors,\s*0 warnings') { throw 'Compilation was not verified cleanly; inspect the log. Process exit code alone is not proof.' }
$binaryExtension=if ($Platform -eq 'MT5') {'.ex5'} else {'.ex4'}
$binary=[IO.Path]::ChangeExtension($source,$binaryExtension)
if (-not (Test-Path -LiteralPath $binary) -or (Get-Item -LiteralPath $binary).LastWriteTime -lt $startedAt.AddSeconds(-2)) { throw 'A fresh compiled binary was not verified.' }
Write-Host 'Compilation verified: 0 errors, 0 warnings. Broker execution is not validated by compilation.'
