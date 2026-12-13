@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    echo Virtual environment not found.
    echo Follow the setup instructions in README.md.
    pause
)
