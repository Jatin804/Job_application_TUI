#!/bin/bash

# Navigate to the directory where this script is located
cd "$(dirname "$0")"

# Check if the virtual environment folder exists
if [ ! -d ".venv" ]; then
    echo "[*] First run detected. Building the virtual environment..."
    python3 -m venv .venv
    
    echo "[*] Installing required dependencies (this will just take a moment)..."
    # Upgrade pip and install rich using the isolated environment
    ./.venv/bin/python -m pip install --quiet --upgrade pip
    ./.venv/bin/python -m pip install --quiet rich
    
    echo "[*] Setup complete!"
    sleep 1
fi

# 3. Launch the Job Application Tracker
./.venv/bin/python main.py