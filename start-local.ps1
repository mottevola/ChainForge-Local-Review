param([int] $Port = 8004)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $PSScriptRoot '.chainforge-data/provider_scripts'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'local_model_provider.py') -Destination (Join-Path $dir '1797402396806.py') -Force
& (Join-Path $PSScriptRoot 'start.ps1') -Port $Port
