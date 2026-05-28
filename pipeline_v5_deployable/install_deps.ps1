$ErrorActionPreference = "Stop"

Write-Host "Checking Python..."
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Host "Python was not found. Please install Python 3.10+ and tick 'Add python.exe to PATH'."
    exit 1
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$requirements = Join-Path $root "requirements.txt"

Write-Host "Python version:"
python --version

Write-Host "Upgrading pip..."
python -m pip install --upgrade pip

Write-Host "Installing pipeline dependencies..."
python -m pip install -r $requirements

Write-Host "Verifying requests..."
python -c "import requests; print('requests OK')"

Write-Host ""
Write-Host "Done. You can now run:"
Write-Host "python -m pipeline_v5_deployable.s0_brain.router run --batch-size 50 --start-page 1"
