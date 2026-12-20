#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8005,
    [ValidatePattern('^[a-z0-9][a-z0-9_-]+$')]
    [string]$ProjectName = 'klinik',
    [string]$PublicIndex,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$repo = $PSScriptRoot
$deploy = Join-Path $repo 'deploy'
$state = Join-Path $repo '.local'
New-Item -ItemType Directory -Path $state -Force | Out-Null
$envFile = Join-Path $state 'compose.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    $password = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
    $secret = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
    $envLines = @("KLINIK_DB_PASSWORD=$password", "KLINIK_AUTH_SECRET=$secret")
    [IO.File]::WriteAllLines($envFile, $envLines)
}
$envText = [IO.File]::ReadAllText($envFile)
if ($envText -notmatch '(?m)^KLINIK_DB_PASSWORD=' -or $envText -notmatch '(?m)^KLINIK_AUTH_SECRET=') {
    throw 'Configure the existing local compose.env with the current KLINIK_* keys; preserve the existing secret values and database settings.'
}
if (-not $PublicIndex -and $env:KLINIK_PUBLIC_INDEX) { $PublicIndex = $env:KLINIK_PUBLIC_INDEX }
if (-not $PublicIndex) {
    $indexDir = Join-Path (Split-Path $repo -Parent) 'medical-sources/index-public'
    if (Test-Path -LiteralPath $indexDir) {
        $indexes = @(Get-ChildItem -LiteralPath $indexDir -Filter '*.sqlite3' -File)
        if ($indexes.Count -eq 1) {
            $PublicIndex = $indexes[0].FullName
        } elseif ($indexes.Count -gt 1) {
            Write-Host 'Multiple indexes are available. Use -PublicIndex to choose a version.'
        }
    }
}
if ($PublicIndex) {
    $file = Get-Item -LiteralPath $PublicIndex
    if ($file.PSIsContainer) { throw 'PublicIndex must identify a SQLite file.' }
}
$yaml = @('services:', '  api:', '    environment:', '      KLINIK_ENV: development',
          '      KLINIK_LOCAL_EPISODE_DEMO: "1"')
if ($PublicIndex) {
    $quotedPath = $file.FullName.Replace('$', '$$').Replace("'", "''")
    $yaml += @('      KLINIK_PUBLIC_INDEX: /app/public-index.sqlite3',
               '    volumes:', '      - type: bind', "        source: '$quotedPath'",
               '        target: /app/public-index.sqlite3', '        read_only: true',
               '        bind:', '          create_host_path: false')
}
$override = Join-Path $state 'local.compose.yml'
[IO.File]::WriteAllLines($override, $yaml)
$compose = @('compose', '--project-name', $ProjectName, '--env-file', $envFile,
             '-f', (Join-Path $deploy 'docker-compose.yml'), '-f', $override)
$previousPort = $env:KLINIK_PORT
try {
    $env:KLINIK_PORT = "$Port"
    & docker @compose up --detach --build --wait --wait-timeout 180
} finally {
    $env:KLINIK_PORT = $previousPort
}
$url = "http://127.0.0.1:$Port/pathology-demo"
Invoke-RestMethod -Uri "http://127.0.0.1:$Port/readyz" -TimeoutSec 15 | Out-Null
Write-Host "Klinik · $url"
if (-not $NoBrowser) { Start-Process $url }
