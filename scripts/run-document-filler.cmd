@echo off
REM Launch SDA Document Filler (offline USB). Double-click or run from cmd.
REM Office PCs often block .ps1 (ExecutionPolicy Restricted); prefer this .cmd.
setlocal
REM %~dp0 is scripts\ (trailing backslash). Parent ".." must not be concatenated
REM onto ".venv" or cmd.exe produces scripts\...venv instead of repo-root .venv.
set "REPO_ROOT=%~dp0.."
REM Canonicalize so cd/error messages use the real folder (and filesystem casing).
for %%I in ("%REPO_ROOT%") do set "REPO_ROOT=%%~fI"
set "PYTHON=%REPO_ROOT%\.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Virtualenv Python not found: %PYTHON%
    echo Copy the full repo including .venv from a machine where poetry install succeeded.
    echo Native wheels such as lxml *.pyd must be present under .venv\Lib\site-packages\lxml\
    exit /b 1
)

cd /d "%REPO_ROOT%"
"%PYTHON%" -c "from document_filler.main import run; run()"
