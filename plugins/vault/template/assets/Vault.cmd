@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if exist "%~dp0.understory\runtime\venv\Scripts\python.exe" goto ready
echo Önce Setup.cmd dosyasını çalıştırın.
exit /b 1
:ready
"%~dp0.understory\runtime\venv\Scripts\python.exe" "%~dp0.understory\scripts\operator_cli.py" %*
exit /b %errorlevel%
