# Launch SDA Document Filler from the repo root (offline USB / corporate Windows).
# Usage: .\scripts\run-document-filler.ps1
# Paths with spaces or & in the repo folder are supported via $PSScriptRoot.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Error "Virtualenv Python not found: $Python`nCopy the full repo including .venv from a machine where 'poetry install' succeeded."
}

Set-Location -LiteralPath $RepoRoot
& $Python -c "from document_filler.main import run; run()"