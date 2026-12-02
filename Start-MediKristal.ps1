#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)][int]$Port = 8005,
    [ValidatePattern('^[a-z0-9][a-z0-9_-]+$')][string]$ProjectName = 'medikristal-24',
    [string]$PublicIndex,
    [switch]$NoBrowser
)
& (Join-Path $PSScriptRoot 'Start-Klinik.ps1') -Port $Port -ProjectName $ProjectName -PublicIndex $PublicIndex -NoBrowser:$NoBrowser
