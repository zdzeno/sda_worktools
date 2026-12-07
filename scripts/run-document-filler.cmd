@echo off
REM Launch SDA Document Filler (offline USB). Double-click or run from cmd.
setlocal
set "REPO_ROOT=%~dp0.."
set "PYTHON=%REPO_ROOT%.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Virtualenv Python not found: %PYTHON%
    echo Copy the full repo including .venv from a machine where poetry install succeeded.
    exit /b 1
)

cd /d "%REPO_ROOT%"
"%PYTHON%" -c "from document_filler.main import run; run()"