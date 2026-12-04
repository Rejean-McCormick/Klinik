@echo off
setlocal
cd /d "%~dp0"
set "PY=C:\mycode\Klinik\.venv-klinik\Scripts\python.exe"
if not exist "%PY%" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" (
  echo Python 3.12 not found.
  pause
  exit /b 1
)
"%PY%" -B "%~dp0serve.py"
if errorlevel 1 pause
