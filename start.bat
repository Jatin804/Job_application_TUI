@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

set "PYTHON_BIN="
where py >nul 2>nul
if not errorlevel 1 set "PYTHON_BIN=py -3"

if not defined PYTHON_BIN (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_BIN=python"
)

if not defined PYTHON_BIN (
  echo Python 3.12+ was not found. Install Python 3.12 or newer and try again.
  pause
  exit /b 1
)

%PYTHON_BIN% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 (
  echo Python 3.12 or newer is required.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  %PYTHON_BIN% -m venv .venv
  
  if errorlevel 1 (
    echo Failed to create virtual environment.
    pause
    exit /b 1
  )
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip >nul

if exist requirements.txt (
  echo Installing dependencies from requirements.txt...
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
  )
)

echo Starting Job Tracker...
python main.py
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
  echo.
  echo Application exited with code %EXIT_CODE%.
  pause
)

exit /b %EXIT_CODE%