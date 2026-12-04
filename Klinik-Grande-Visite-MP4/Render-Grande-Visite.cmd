@echo off
setlocal
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0Render-Grande-Visite.ps1" %*
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo Rendering failed. See the error above.
pause
exit /b %RESULT%
