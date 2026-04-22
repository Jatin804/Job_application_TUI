@echo off
cd /d "%~dp0"

IF NOT EXIST ".venv" (
    echo [*] First run detected. Building the virtual environment...
    python -m venv .venv
    
    echo [*] Installing dependencies...
    .venv\Scripts\python.exe -m pip install --quiet --upgrade pip
    .venv\Scripts\python.exe -m pip install --quiet rich
    
    echo [*] Setup complete!
    timeout /t 2 >nul
)

.venv\Scripts\python.exe main.py