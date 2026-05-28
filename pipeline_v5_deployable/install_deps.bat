@echo off
setlocal

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Please install Python 3.10+ and tick "Add python.exe to PATH".
  exit /b 1
)

set "ROOT=%~dp0"

echo Python version:
python --version

echo Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1

echo Installing pipeline dependencies...
python -m pip install -r "%ROOT%requirements.txt"
if errorlevel 1 exit /b 1

echo Verifying requests...
python -c "import requests; print('requests OK')"
if errorlevel 1 exit /b 1

echo.
echo Done. You can now run:
echo python -m pipeline_v5_deployable.s0_brain.router run --batch-size 50 --start-page 1
