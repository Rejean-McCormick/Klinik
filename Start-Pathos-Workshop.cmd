@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Klinik - Pathos Workshop
pushd "%~dp0" || exit /b 1
set "REPO=%CD%"
for %%I in ("%REPO%\..") do set "ROOT=%%~fI"
set "BASEPY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set "VENV=%ROOT%\.venv-klinik"
set "RUNTIME=%VENV%\Scripts\python.exe"
set "LOCK=%REPO%\backend\requirements.lock"
set "LAUNCHER=%REPO%\Start-Pathos-Workshop.ps1"

if not exist "%LAUNCHER%" goto :missing_launcher
where pwsh.exe >nul 2>&1
if errorlevel 1 goto :missing_pwsh
if not exist "%ROOT%\Pathos-Medical-02\" goto :missing_pathos
if not exist "%ROOT%\Pathos-Staging-01\" goto :missing_pathos
if exist "%RUNTIME%" goto :check_deps
if not exist "%BASEPY%" goto :missing_python
echo Creating isolated Klinik Python environment...
"%BASEPY%" -m venv "%VENV%"
if errorlevel 1 goto :failed

:check_deps
"%RUNTIME%" -B -c "import sys; assert sys.version_info >= (3,12); import fastapi,pydantic,uvicorn,jsonschema,orjson,sqlalchemy,alembic,psycopg; from pydantic import ConfigDict; assert int(pydantic.__version__.split('.')[0]) >= 2" >nul 2>&1
if not errorlevel 1 goto :verify_deps
echo Installing missing dependencies in the isolated environment...
if exist "%LOCK%" goto :install_lock
rem Fallback versions from the Klinik snapshot SBOM.
"%RUNTIME%" -m pip install "fastapi==0.128.2" "pydantic==2.13.5" "sqlalchemy==2.0.50" "alembic==1.18.4" "uvicorn==0.48.0" "orjson==3.11.9" "jsonschema==4.26.0" "psycopg[binary]==3.3.6"
if errorlevel 1 goto :failed
goto :verify_deps

:install_lock
"%RUNTIME%" -m pip install -r "%LOCK%"
if errorlevel 1 goto :failed

:verify_deps
"%RUNTIME%" -m pip check
if errorlevel 1 goto :failed
echo.
echo Starting the local Pathos Workshop...
echo Open http://127.0.0.1:8016/pathos-workshop after startup.
echo Use the temporary token printed by the workshop. Ctrl+C stops it.
pwsh.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%LAUNCHER%" -Python "%RUNTIME%"
if errorlevel 1 goto :failed
popd
exit /b 0

:missing_launcher
echo ERROR: Start-Pathos-Workshop.ps1 not found. Install the Workshop overlay first.
goto :failed
:missing_pwsh
echo ERROR: PowerShell 7 ^(pwsh.exe^) not found on PATH.
goto :failed
:missing_pathos
echo ERROR: Pathos-Medical-02 or Pathos-Staging-01 is missing next to the repository.
goto :failed
:missing_python
echo ERROR: Python 3.12 not found at "%BASEPY%".
goto :failed
:failed
echo.
echo Workshop startup failed. Review the error above.
pause
popd
exit /b 1
