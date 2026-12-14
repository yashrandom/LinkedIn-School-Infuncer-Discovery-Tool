@echo off
setlocal
cd /d "%~dp0"
echo EDXSO setup - Python 3.10+ and Ollama
where py >nul 2>&1
if not errorlevel 1 (set "PY=py -3") else (set "PY=python")
%PY% -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ required'; print(sys.version)"
if errorlevel 1 goto fail
where ollama >nul 2>&1
if errorlevel 1 (
 echo Ollama not found. Install from https://ollama.com/download/windows and reopen this window.
 goto fail
)
if not defined OLLAMA_MODEL set "OLLAMA_MODEL=embeddinggemma"
echo Pulling local embedding model: %OLLAMA_MODEL%
ollama pull "%OLLAMA_MODEL%"
if errorlevel 1 goto fail
echo Setup complete. Double-click run_windows.bat.
pause
exit /b 0
:fail
echo Setup did not complete. Read the error above and README.md.
pause
exit /b 1
