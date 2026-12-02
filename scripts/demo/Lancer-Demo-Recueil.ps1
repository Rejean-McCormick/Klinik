#Requires -Version 7.0
param([switch]$OuvrirRapport)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$repo = Join-Path $PSScriptRoot '../..'
$venv = Join-Path $repo '.local/recueil-playwright'
$python = Join-Path $venv 'Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    if (Get-Command py.exe -ErrorAction SilentlyContinue) { & py.exe -3 -m venv $venv }
    else { & python.exe -m venv $venv }
}
& $python -m pip install --disable-pip-version-check --quiet -r (Join-Path $PSScriptRoot 'requirements.txt')
if (-not $env:MEDIKRISTAL_CHROMIUM_EXECUTABLE) {
    & $python -m playwright install chromium
}
& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'Start-MediKristal.ps1') -NoBrowser
$reports = Join-Path $env:USERPROFILE 'Downloads/MediKristal-Demo-Rapports'
$output = Join-Path $reports ('recueil-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,6))
$env:PYTHONUTF8 = '1'
$PSNativeCommandUseErrorActionPreference = $false
& $python (Join-Path $PSScriptRoot 'recueil.py') --output $output
$code = $LASTEXITCODE
$report = Join-Path $output 'index.html'
if ($OuvrirRapport -and (Test-Path -LiteralPath $report -PathType Leaf)) { Start-Process $report }
exit $code
