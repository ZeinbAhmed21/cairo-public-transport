@echo off
setlocal

where powershell.exe >nul 2>nul
if errorlevel 1 (
    echo ERROR: Windows PowerShell was not found.
    exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" (
    echo.
    pause
)
exit /b %RESULT%
