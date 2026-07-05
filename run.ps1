# Vimarsh (Windows) - start the local web app on http://localhost:8000
#
# Run from PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\run.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$uvicorn = Join-Path ".venv" "Scripts\uvicorn.exe"
if (-not (Test-Path $uvicorn)) {
    Write-Error "No virtualenv found. Run .\setup.ps1 first."
    exit 1
}

Write-Host "Vimarsh is starting on http://localhost:8000  (Ctrl+C to stop)"
& $uvicorn app.main:app --host 127.0.0.1 --port 8000 @args
