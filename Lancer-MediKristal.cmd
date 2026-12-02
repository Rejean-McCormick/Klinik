@echo off
setlocal
if not exist "%~dp0Start-MediKristal.ps1" (
    echo Place ce fichier a cote de Start-MediKristal.ps1.
    pause
    exit /b 1
)
set "pwsh=pwsh.exe"
where.exe pwsh.exe >nul 2>&1
if errorlevel 1 (
    if not exist "%ProgramFiles%\PowerShell\7\pwsh.exe" (
        echo PowerShell 7 est introuvable.
        pause
        exit /b 1
    )
    set "pwsh=%ProgramFiles%\PowerShell\7\pwsh.exe"
)
"%pwsh%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-MediKristal.ps1" -Port 8005 -ProjectName medikristal-24
set "status=%ERRORLEVEL%"
if not "%status%"=="0" pause
exit /b %status%
