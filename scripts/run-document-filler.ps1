# Launch SDA Document Filler from the repo root (offline USB / corporate Windows).
# Usage: .\scripts\run-document-filler.ps1
# Office PCs often have ExecutionPolicy Restricted (no admin to change it).
# In that case this .ps1 is blocked; use scripts\run-document-filler.cmd instead.
# Paths with spaces or & in the repo folder are supported via $PSScriptRoot.
# Drive/folder casing may differ (e.g. "Zeno Hard\Software" vs "Zeno HaRD\SOFTWARE");
# Test-Path on Windows is case-insensitive and we resolve from this script's directory.

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Error "Virtualenv Python not found: $Python`nCopy the full repo including .venv from a machine where 'poetry install' succeeded.`nNative wheels such as lxml *.pyd must be present under .venv\Lib\site-packages\lxml\"
}

Set-Location -LiteralPath $RepoRoot
& $Python -c "from document_filler.main import run; run()"
