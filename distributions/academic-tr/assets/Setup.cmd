@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if not errorlevel 1 goto use_py
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if not errorlevel 1 goto use_python
echo Python 3.10 veya üzeri bulunamadı.
echo https://www.python.org/downloads/windows/ adresinden Python kurup tekrar deneyin.
set "result=1"
goto finish
:use_py
py -3 -B "%~dp0Field-Kit\setup_bundle.py" %*
set "result=%errorlevel%"
goto finish
:use_python
python -B "%~dp0Field-Kit\setup_bundle.py" %*
set "result=%errorlevel%"
:finish
if "%~1"=="--json" goto done
if "%~2"=="--json" goto done
echo.
echo Kapatmak için bir tuşa basın.
pause >nul
:done
exit /b %result%
