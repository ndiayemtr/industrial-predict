[CmdletBinding()]
param([switch]$Json)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Python DEV introuvable : backend\.venv\Scripts\python.exe' }
$devArguments = @('-B', (Join-Path $PSScriptRoot 'infra\development\dev_runtime.py'), 'status')
if ($Json) { $devArguments += '--json' }
& $python @devArguments
exit $LASTEXITCODE
