param(
    [string]$Studio = 'C:\mycode\VISITE_STUDIO',
    [string]$Output = "$HOME\Downloads"
)
$ErrorActionPreference = 'Stop'
$Runtime = Join-Path $Studio '.venv\Scripts\python.exe'
$Requirements = Join-Path $Studio 'requirements.txt'
foreach ($Name in @('engine.py', 'library.py', 'packs.py', 'requirements.txt')) {
    $File = Join-Path $Studio $Name
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "Visite Studio file not found: $File" }
}
if (-not (Test-Path -LiteralPath $Runtime -PathType Leaf)) {
    $Python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python 3.12 not found: $Python" }
    & $Python -m venv (Join-Path $Studio '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Visite Studio environment creation failed.' }
}
# Probe missing dependencies without treating a nonzero native exit as a PowerShell exception.
$PSNativeCommandUseErrorActionPreference = $false
& $Runtime -B -c 'import playwright, edge_tts, imageio_ffmpeg, mutagen, requests, PIL' 2>$null
if ($LASTEXITCODE -ne 0) {
    & $Runtime -m pip install -r $Requirements
    if ($LASTEXITCODE -ne 0) { throw 'Visite Studio dependency installation failed.' }
}
# Reuse the Studio browser; install it only if its standard environment check fails.
Push-Location -LiteralPath $Studio
try {
    & $Runtime -B -c 'from engine import check_environment; check_environment()' 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $Runtime -m playwright install chromium
        if ($LASTEXITCODE -ne 0) { throw 'Chromium installation failed.' }
        & $Runtime -B -c 'from engine import check_environment; check_environment()'
        if ($LASTEXITCODE -ne 0) { throw 'Visite Studio environment check failed.' }
    }
}
finally { Pop-Location }
& $Runtime -B (Join-Path $PSScriptRoot 'Render-Grande-Visite.py') --studio $Studio --output $Output
if ($LASTEXITCODE -ne 0) { throw 'MP4 rendering failed. See the error above.' }
