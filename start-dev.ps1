$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Python DEV introuvable : backend\.venv\Scripts\python.exe' }
& $python -B (Join-Path $PSScriptRoot 'infra\development\dev_runtime.py') start
exit $LASTEXITCODE
