@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv" (
    echo Creating Python virtual environment...
    python -m venv .venv
)

call ".venv\Scripts\activate.bat"
echo Installing dependencies...
pip install -r requirements.txt

if not exist ".env" (
    echo First-time setup detected — launching Zodmate setup wizard...
    python setup_bot.py
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

echo Starting Zodmate Telegram Bot...
python bot.py
pause
