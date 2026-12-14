@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (set "PY=py -3") else (set "PY=python")
%PY% -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ required'"
if errorlevel 1 goto fail
%PY% app.py
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Unable to start. Check the error above, run setup_windows.bat, or use the README.
pause
exit /b 1
