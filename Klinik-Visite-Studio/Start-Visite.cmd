@echo off
setlocal
set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PYTHON%" (
  echo Python 3.12 not found: %PYTHON%
  pause
  exit /b 1
)
"%PYTHON%" -B "%~dp0serve.py"
if errorlevel 1 pause
