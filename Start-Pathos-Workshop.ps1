#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateRange(1024,65535)][int]$Port = 8016,
    [string]$Python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
    [string]$MedicalRoot = (Join-Path (Split-Path $PSScriptRoot -Parent) 'Pathos-Medical-02'),
    [string]$StagingRoot = (Join-Path (Split-Path $PSScriptRoot -Parent) 'Pathos-Staging-01')
)
$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python executable not found: $Python. Use -Python with your Klinik environment." }
foreach ($p in @($MedicalRoot,$StagingRoot)) { if (-not (Test-Path -LiteralPath $p -PathType Container)) { throw "Pathos release missing: $p" } }
# No dependency installation; choose an existing compatible Python environment.
& $Python -B -c "import sys; assert sys.version_info >= (3,12), 'Python 3.12+ required'; import fastapi,pydantic,uvicorn,jsonschema,orjson; from pydantic import ConfigDict; assert int(pydantic.__version__.split('.')[0]) >= 2, 'Pydantic v2 required'"
if ($LASTEXITCODE -ne 0) { throw 'Select an existing Klinik Python environment with FastAPI, Pydantic v2, Uvicorn, jsonschema and orjson using -Python. No packages were installed.' }
$settings = @{
    MEDIKRISTAL_ENV='development'
    MEDIKRISTAL_LOCAL_EPISODE_DEMO='1'
    MEDIKRISTAL_ALLOW_TEST_TOKEN='0'
    MEDIKRISTAL_AUTH_SECRET=[Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
    MEDIKRISTAL_FRONTEND_DIR=(Join-Path $repo 'frontend')
    MEDIKRISTAL_CONTRACT_DIR=(Join-Path $repo 'contracts')
    KLINIK_PATHOS_WORKSHOP='1'
    PATHOS_MEDICAL_ROOT=(Resolve-Path -LiteralPath $MedicalRoot).Path
    PATHOS_STAGING_ROOT=(Resolve-Path -LiteralPath $StagingRoot).Path
    PYTHONPATH=(Join-Path $repo 'backend')
}
$previous=@{}
try {
    foreach ($name in $settings.Keys) { $previous[$name]=[Environment]::GetEnvironmentVariable($name,'Process'); [Environment]::SetEnvironmentVariable($name,$settings[$name],'Process') }
    # Verify the release before opening the listener. The host verifies it again on first use.
    & $Python -B -c "from medikristal.pathos_workshop import get_port; get_port(); print('Pinned Pathos inputs verified')"
    if ($LASTEXITCODE -ne 0) { throw 'Pathos workshop preflight failed.' }
    $token = & $Python -B -m medikristal.token_cli --tenant '00000000-0000-4000-8000-000000000001' --principal 'pathos-local-review' --permission 'pathos:review' --ttl 3600
    if ($LASTEXITCODE -ne 0 -or -not $token) { throw 'Workshop token generation failed.' }
    Write-Host "Local workshop: http://127.0.0.1:$Port/pathos-workshop" -ForegroundColor Green
    Write-Host 'Paste this temporary review token into the workshop. Do not share it in logs; it expires in one hour.'
    Write-Host $token
    Write-Host 'Ctrl+C stops the isolated host. No clinical API or patient database is loaded.'
    & $Python -B -m uvicorn medikristal.pathos_workshop_host:app --app-dir (Join-Path $repo 'backend') --host 127.0.0.1 --port $Port --no-access-log
    if ($LASTEXITCODE -ne 0) { throw 'Local workshop exited with a nonzero status.' }
} finally {
    foreach ($name in $previous.Keys) { [Environment]::SetEnvironmentVariable($name,$previous[$name],'Process') }
}
