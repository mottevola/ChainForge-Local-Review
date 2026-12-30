param(
    [ValidateRange(1, 65535)]
    [int] $Port = 8000
)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Run install.ps1 first.'
}
$dataDir = Join-Path $PSScriptRoot '.chainforge-data'
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
& $python -X utf8 (Join-Path $PSScriptRoot 'run_local.py') serve --host 127.0.0.1 --port $Port --dir $dataDir
exit $LASTEXITCODE

