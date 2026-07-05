# Vimarsh setup (Windows) - creates a virtualenv and installs dependencies.
# Requires Python 3.10+ (the Claude Agent SDK does not support 3.9 or older).
#
# Run from PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# --- Find a Python 3.10+ interpreter ---------------------------------------
function Find-Python {
    $candidates = @(
        @("py", "-3.13"), @("py", "-3.12"), @("py", "-3.11"), @("py", "-3.10"),
        @("python3"), @("python")
    )
    foreach ($c in $candidates) {
        $exe = $c[0]
        $prefix = @($c[1..($c.Length - 1)])
        if (Get-Command $exe -ErrorAction SilentlyContinue) {
            $args = $prefix + @("-c", "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)")
            & $exe @args 2>$null
            if ($LASTEXITCODE -eq 0) {
                return ,($exe, $prefix)
            }
        }
    }
    return $null
}

$py = Find-Python
if ($null -eq $py) {
    Write-Error "Python 3.10+ is required but was not found. Install it from https://www.python.org/downloads/ (check 'Add python.exe to PATH'), then re-run .\setup.ps1"
    exit 1
}
$pyExe = $py[0]
$pyPrefix = $py[1]
$verArgs = $pyPrefix + @("--version")
Write-Host ("Using " + (& $pyExe @verArgs))

# --- Virtualenv + deps ------------------------------------------------------
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment (.venv)..."
    $venvArgs = $pyPrefix + @("-m", "venv", ".venv")
    & $pyExe @venvArgs
}

$venvPy = Join-Path ".venv" "Scripts\python.exe"
& $venvPy -m pip install --upgrade pip | Out-Null
Write-Host "Installing dependencies..."
& $venvPy -m pip install -r requirements.txt

# --- claude.ai login check --------------------------------------------------
Write-Host ""
if (Get-Command claude -ErrorAction SilentlyContinue) {
    $status = (claude auth status --json 2>$null | Out-String)
    if ($status -match '"loggedIn"\s*:\s*true') {
        Write-Host "OK - Claude Code is installed and you are signed in."
    } else {
        Write-Host "!  Claude Code is installed but you are not signed in."
        Write-Host "   Run:  claude auth login"
    }
} else {
    Write-Host "!  Claude Code CLI not found on PATH."
    Write-Host "   Install it from https://claude.com/claude-code, then run: claude auth login"
}

Write-Host ""
Write-Host "Setup complete. Start the app with:  .\run.ps1"
Write-Host "(Tip: if you use 'uv', you can instead run 'uv run uvicorn app.main:app'.)"
