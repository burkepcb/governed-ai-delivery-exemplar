$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "VENV_MISSING: create .venv and install the project with python -m pip install -e `".[dev]`""
}

& $pythonExe -I -m governed_ai_exemplar.verify
exit $LASTEXITCODE
